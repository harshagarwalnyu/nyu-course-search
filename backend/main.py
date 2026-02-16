import logging
import os
import re
import json
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from app.auth import (
    create_access_token,
    generate_otp,
    get_current_user,
    get_otp_hash,
    is_nyu_email,
    send_otp_email,
    verify_otp_hash,
)
from app.config import settings
from app.database import (
    DBCourse,
    DBCourseInstructor,
    DBInstructor,
    DBSection,
    DBUser,
    DBUserFavorite,
    DBUserOTP,
    get_db,
    init_db,
)
from app.models import (
    Course as CourseSchema,
)
from app.models import (
    FavoriteResponse,
    InstructorResponse,
    OTPRequest,
    OTPVerify,
    Token,
)
from app.models import (
    User as UserSchema,
)
from app.scraper.albert import NYU_Albert_Scraper
from app.worker import (
    celery_app,
    full_sync_task,
    pulse_update_task,
    scrape_courses_task,
    sync_all_semesters_task,
)
from celery.result import AsyncResult
from fastapi import Depends, FastAPI, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import or_
from sqlalchemy.orm import Session

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


model = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown logic.

    Cloud-Native API Mode:
    - No local models to load.
    - Database initialization only.
    """
    import asyncio
    import json
    
    from sqlalchemy.exc import OperationalError

    logger.info("Initializing in Cloud-Native API Mode...")

    # Check API Key presence
    if not settings.HF_INFERENCE_API_KEY:
        logger.warning("⚠️ HF_INFERENCE_API_KEY is missing! Embeddings will be mocked.")
    if not settings.JINA_API_KEY:
        logger.warning("⚠️ JINA_API_KEY is missing! Reranking will be skipped.")

    retries = 5
    db_initialized = False
    for i in range(retries):
        try:
            init_db()
            logger.info("Database initialized successfully.")
            db_initialized = True
            break
        except OperationalError as e:
            if i == retries - 1:
                logger.error(f"Failed to initialize database after {retries} attempts: {e}")
                raise e
            logger.warning(
                f"Database connection failed (attempt {i + 1}/{retries}). Retrying in 2 seconds..."
            )
            await asyncio.sleep(2)

    if db_initialized:
        # Initial Seed Logic: Check if database is empty
        from app.database import DBCourse, SessionLocal
        from app.worker import full_sync_task
        from app.seed_data import seed_database

        db = SessionLocal()
        try:
            count = db.query(DBCourse).count()
            if count == 0:
                logger.info("Database is empty. Seeding and triggering background sync...")
                seed_database()
                full_sync_task.delay()
        finally:
            db.close()
    yield


app = FastAPI(
    title="NYU Course Search API",
    version="1.1.0",
    lifespan=lifespan,
)

# CORS Configuration
origins = [
    "http://localhost:3000",
    "http://localhost:3005",
    "http://localhost:8080",  # Temporal UI
    "http://localhost:5173",
    "http://localhost:5174",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/model/status")
def model_status():
    """Get current embedding model status."""
    return {
        "provider": "Hugging Face Inference API",
        "model": "BAAI/bge-m3",
        "status": "Online" if settings.HF_INFERENCE_API_KEY else "Mock Mode",
        "reranker": "Jina AI" if settings.JINA_API_KEY else "Disabled",
    }


@app.get("/")
def read_root():
    """Return service health/info."""
    return {"service": "NYU Course Search Backend", "version": "1.1.0"}


@app.get("/health")
def health_check():
    """Health check endpoint for Docker."""
    return {"status": "ok"}


# --- Auth Endpoints ---


@app.post("/auth/request-otp")
def request_otp(payload: OTPRequest, db: Session = Depends(get_db)):
    """Request a One-Time Password (OTP) for an NYU email address."""
    if not is_nyu_email(payload.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only @nyu.edu emails are allowed",
        )

    otp = generate_otp()
    otp_hash = get_otp_hash(otp)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

    # Store or update OTP
    db_otp = db.query(DBUserOTP).filter(DBUserOTP.email == payload.email).first()
    if db_otp:
        db_otp.otp_hash = otp_hash
        db_otp.expires_at = expires_at
    else:
        db_otp = DBUserOTP(email=payload.email, otp_hash=otp_hash, expires_at=expires_at)
        db.add(db_otp)

    db.commit()
    send_otp_email(payload.email, otp)

    return {"message": "OTP sent to your NYU email"}


@app.post("/auth/verify-otp", response_model=Token)
def verify_otp(payload: OTPVerify, db: Session = Depends(get_db)):
    """Verify the OTP and return an access token."""
    db_otp = db.query(DBUserOTP).filter(DBUserOTP.email == payload.email).first()

    if not db_otp:
        raise HTTPException(status_code=404, detail="OTP request not found")

    if datetime.now(timezone.utc).replace(tzinfo=None) > db_otp.expires_at.replace(tzinfo=None):
        raise HTTPException(status_code=400, detail="OTP expired")

    if not verify_otp_hash(payload.otp, db_otp.otp_hash):
        raise HTTPException(status_code=400, detail="Invalid OTP")

    # Create user if not exists
    user = db.query(DBUser).filter(DBUser.email == payload.email).first()
    if not user:
        user = DBUser(email=payload.email)
        db.add(user)
        db.commit()
        db.refresh(user)

    # Clear OTP
    db.delete(db_otp)
    db.commit()

    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/users/me", response_model=UserSchema)
def read_users_me(current_user: DBUser = Depends(get_current_user)):
    """Return the current authenticated user."""
    return current_user


# --- Favorites Endpoints ---


@app.post("/courses/{course_id}/favorite", response_model=FavoriteResponse)
def toggle_favorite(
    course_id: str,
    db: Session = Depends(get_db),
    current_user: DBUser = Depends(get_current_user),
):
    """Toggle a course as favorite for the current user."""
    course = db.query(DBCourse).filter(DBCourse.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    fav = (
        db.query(DBUserFavorite)
        .filter(
            DBUserFavorite.user_id == current_user.id,
            DBUserFavorite.course_id == course_id,
        )
        .first()
    )

    if fav:
        db.delete(fav)
        db.commit()
        return {"course_id": course_id, "status": "removed"}
    else:
        fav = DBUserFavorite(user_id=current_user.id, course_id=course_id)
        db.add(fav)
        db.commit()
        return {"course_id": course_id, "status": "added"}


@app.get("/users/me/favorites", response_model=list[CourseSchema])
def get_user_favorites(
    db: Session = Depends(get_db),
    current_user: DBUser = Depends(get_current_user),
):
    """Get all favorite courses for the current user."""
    favorites = (
        db.query(DBCourse)
        .join(DBUserFavorite)
        .filter(DBUserFavorite.user_id == current_user.id)
        .all()
    )
    return favorites


@app.post("/sync-pulse")
def trigger_pulse_sync():
    """Trigger a pulse sync to update section statuses."""
    task = pulse_update_task.delay()
    return {"task_id": task.id, "status": "Pending"}


@app.get("/semesters")
def get_semesters(
    db: Session = Depends(get_db), current_user: DBUser = Depends(get_current_user)
):
    """Get a list of available semesters."""
    # Calculate last 5 semesters from DB or Scraper
    # For speed, we look at what we have in DB first
    semesters = db.query(DBSection.semester).distinct().all()
    sem_list = sorted([s[0] for s in semesters if s[0]], reverse=True)

    if not sem_list:
        # Fallback to scraper if DB is empty
        from app.scraper.class_search import NYU_ClassSearch_Scraper

        scraper = NYU_ClassSearch_Scraper()
        sems = scraper.get_semesters()
        all_sems = sorted(sems, key=lambda x: x.get("code", ""), reverse=True)
        sem_list = [
            s["name"] for s in all_sems if s.get("status") in ["clss-publish", "historical"]
        ][:5]

    return sem_list[:5]


@app.post("/sync-all")
def trigger_full_sync():
    """Trigger a full exhaustive sync of all courses."""
    task = full_sync_task.delay()
    return {"task_id": task.id, "status": "Pending"}


@app.post("/sync-semesters")
def trigger_semester_sync():
    """Trigger a sync for all active semesters."""
    task = sync_all_semesters_task.delay()
    return {"task_id": task.id, "status": "Pending"}


@app.post("/scrape")
def trigger_scrape(url: str | None = None):
    """Trigger a scrape for a specific bulletin URL."""
    scrape_url = url or settings.DEFAULT_SCRAPE_URL
    task = scrape_courses_task.delay(scrape_url)
    return {"task_id": task.id, "status": "Pending"}


@app.post("/sync/graph/{course_id}")
def trigger_graph_sync(course_id: str):
    """Trigger a specialized DeepSeek-R1 task to extract concepts
    from a specific course and sync to Neo4j.
    """
    from app.worker import sync_syllabus_to_graph_task

    task = sync_syllabus_to_graph_task.delay(course_id)
    return {"task_id": task.id, "status": "Graph Sync Started"}


@app.get("/scrape/status/{task_id}")
def get_scrape_status(task_id: str):
    """Get the status of a background scrape task."""
    task_result = AsyncResult(task_id, app=celery_app)
    response = {
        "task_id": task_id,
        "status": task_result.status,
        "result": None,
        "progress": None,
    }

    if task_result.status == "PROGRESS":
        response["progress"] = task_result.info
    elif task_result.ready():
        response["result"] = task_result.result
    elif task_result.status == "PENDING":
        response["progress"] = {"message": "Waiting for worker..."}

    return response


# --- Reasoning Endpoints ---

from app.reasoning import stream_reasoning
from fastapi.responses import StreamingResponse


@app.post("/reasoning/chat")
async def chat_reasoning(prompt: str, provider: str = "groq"):
    """Stream a reasoning trace fro Llama 4 (Groq) or DeepSeek (OpenRouter).

    This powers the 'Thinking UI' on the frontend.
    """
    return StreamingResponse(stream_reasoning(prompt, provider), media_type="text/event-stream")


@app.post("/planner/simulate")
async def simulate_degree(completed_courses: list[str], career_goal: str, semesters_left: int = 4):
    """Run a Monte Carlo Tree Search (MCTS) simulation for degree pathing.
    Powered by Llama 4 (Groq).
    """
    from app.planner import simulate_degree_path

    plan = await simulate_degree_path(completed_courses, career_goal, semesters_left)
    return plan


@app.post("/agents/monitor/{course_id}")
async def monitor_course_agent(
    course_id: str, email: str = "student@nyu.edu", db: Session = Depends(get_db)
):
    """Spawn a 'Registrar Bot' Agent (Temporal Workflow) to monitor course seats.

    This agent persists forever (Durable Execution) until the course opens.
    """
    # Initialize Temporal Client
    # In production, this client should be a global singleton
    from temporalio.client import Client

    try:
        # Connect to self-hosted temporal
        client = await Client.connect("temporal:7233")
    except Exception:
        # Fallback for dev environment without temporal running
        logger.warning("Temporal not connected. Mocking workflow ID.")
        return {"workflow_id": f"mock-workflow-{course_id}", "status": "Mock Agent Started"}

    handle = await client.start_workflow(
        "MonitorCourseWorkflow",
        args=[course_id, email],
        id=f"monitor-{course_id}-{email}",  # Prevent duplicate monitors
        task_queue="registrar-task-queue",
    )

    return {"workflow_id": handle.id, "run_id": handle.run_id, "status": "Agent Deployed"}


@app.post("/syllabus/upload")
async def upload_syllabus(course_id: str, file: UploadFile = None, db: Session = Depends(get_db)):
    """Ingest a new Syllabus (PDF).
    1. Parse PDF.
    2. Extract Grading/Topics with DeepSeek-R1.
    3. Update Course Node in Graph (Mocked).
    """
    if not file:
        raise HTTPException(status_code=400, detail="No file uploaded")

    from app.ingestion import process_syllabus

    result = await process_syllabus(file, course_id)

    if "error" in result:
        return {"status": "Partial Failure", "details": result}

    # Mock: Update Graph/DB with extracted info
    # ...

    return {"status": "Syllabus Ingested", "course_id": course_id, "extracted_data": result}


@app.post("/gap-analysis")
def get_gap_analysis(target_course_id: str, completed_courses: list[str]):
    """Identify conceptual gaps for a target course based on student history.

    Uses Neo4j Knowledge Graph.
    """
    from app.graph_models import analyze_gaps

    return analyze_gaps(completed_courses, target_course_id)


@app.post("/graphrag/build-communities")
async def build_communities_endpoint(n_clusters: int = 10):
    """Step 1: Cluster courses into semantic communities (Spectral Clustering).

    Step 2: Generate summaries for each cluster using Groq (Llama 4).
    """
    from app.graphrag import build_communities

    summaries = await build_communities(n_clusters)
    return {"status": "Communities Built", "summaries": summaries}


@app.post("/graphrag/global-search")
async def global_search_endpoint(query: str):
    """GraphRAG Step 3: Answer high-level questions using community summaries.

    Example: "What is the math pathway for AI Research?"
    """
    # Placeholder: In a real startup, we'd query the persisted summaries.
    # For now, we simulate the 'Global Search' via direct LLM call on a known context.
    from app.reasoning import stream_reasoning

    # We pretend we retrieved the "AI" and "Math" community summaries
    context = """
    Community A (Math Foundations): Linear Algebra, Probability, Calculus (Summary: Core mathematical tools for engineering).
    Community B (Machine Learning): Intro to ML, Deep Learning, CV (Summary: Advanced algorithms for pattern recognition).
    Community C (AI Theory): AI Ethics, Minds & Machines (Summary: Philosophical and societal impact of AI).
    """

    prompt = f"""
    Answer the following high-level question using the provided Community Summaries (GraphRAG):
    
    Question: {query}
    
    Context:
    {context}
    
    Synthesize an answer that spans across these communities.
    """

    from fastapi.responses import StreamingResponse

    return StreamingResponse(
        stream_reasoning(prompt, provider="groq"), media_type="text/event-stream"
    )


# --- Mappings and Utility Functions ---


# Semester sorting order
SEMESTER_ORDER = {"Winter": 0, "Spring": 1, "Summer": 2, "Fall": 3}


def sort_semesters_chronologically(semesters: list[str]) -> list[str]:
    """Sort semesters chronologically (Year Season)."""

    def get_sort_key(semester_str: str):
        match = re.match(r"(\w+) (\d{4})", semester_str)
        if match:
            season, year = match.groups()
            return int(year), SEMESTER_ORDER.get(season, -1)
        return 0, 0  # Fallback for unknown formats

    return sorted(semesters, key=get_sort_key, reverse=True)


# School mappings and subject maps are now imported
from app.mappings import (
    DETAILED_SUBJECT_MAP,
    SCHOOL_ABBREVIATIONS,
    SCHOOL_MAP_CONSOLIDATED,
)


@app.get("/options")
def get_filter_options(
    semester: str | None = None,
    level: str | None = None,
    school: list[str] | None = Query(None),  # Accepts full school names
    subject: list[str] | None = Query(None),  # Accepts subject prefixes
    db: Session = Depends(get_db),
    current_user: DBUser = Depends(get_current_user),
):
    """Return dynamic filter options based on current selections."""
    logger.info("Getting filter options...")
    query = db.query(DBCourse.id, DBSection.semester)
    query = query.join(DBCourse.sections, isouter=True)

    # Apply filters to find available sub-options
    if semester:
        query = query.filter(DBSection.semester == semester)

    # Convert full school names to abbreviations for filtering if provided
    actual_schools = []
    if school:
        for s_name in school:
            if s_name in SCHOOL_ABBREVIATIONS:
                actual_schools.extend(SCHOOL_ABBREVIATIONS[s_name])
            else:  # If an abbreviation was sent directly
                actual_schools.append(s_name)

        from sqlalchemy import or_

        school_filters = [DBCourse.id.like(f"%-{s} %") for s in actual_schools]
        query = query.filter(or_(*school_filters))

    if subject:
        from sqlalchemy import or_

        subject_filters = [DBCourse.id.like(f"{s}%") for s in subject]
        query = query.filter(or_(*subject_filters))

    if level:
        from sqlalchemy import or_, and_
        
        # Ensure level is a list for consistent logic
        levels = [level] if isinstance(level, str) else level
        
        level_conditions = []
        for level_str in levels:
            if level_str.lower() == "undergraduate":
                level_conditions.append(DBCourse.id.like("%-U%"))
            elif level_str.lower() == "graduate":
                level_conditions.append(
                    (DBCourse.id.like("%-G%"))
                    | (DBCourse.id.like("%-LW %"))
                    | (DBCourse.id.like("%-MD %"))
                    | (DBCourse.id.like("%-DN %"))
                )
            elif level_str.lower() == "phd_doctoral":
                level_conditions.append(
                    (DBCourse.id.like("%-G% %8%")) | (DBCourse.id.like("%-G% %9%"))
                )
            elif level_str.lower() == "other_graduate_professional":
                level_conditions.append(
                    ~DBCourse.id.like("%-U%")
                    & ~DBCourse.id.like("%-G%")
                    & ~DBCourse.id.like("%-LW %")
                    & ~DBCourse.id.like("%-MD %")
                    & ~DBCourse.id.like("%-DN %")
                    & ~(DBCourse.id.like("%-G% %8%"))
                    & ~(DBCourse.id.like("%-G% %9%"))
                )
        
        if level_conditions:
            query = query.filter(or_(*level_conditions))

    # Materialize IDs for parsing
    course_data = query.all()

    available_semesters = set()
    available_levels = set()
    available_schools_abbr = set()
    available_prefixes = set()

    for course_id, sem in course_data:
        if sem:
            available_semesters.add(sem)

        parts = course_id.split("-")
        if len(parts) > 1:
            prefix = parts[0]
            # Handle cases where school code might be attached differently or complex IDs
            # Standard NYU format is PREFIX-SCHOOL ####
            school_suffix_part = parts[1].split(" ")
            if school_suffix_part:
                school_suffix = school_suffix_part[0]
                # available_prefixes.add(prefix)  <-- REMOVED to avoid duplicate "MA" vs "MA-UY"
                available_prefixes.add(f"{prefix}-{school_suffix}")  # Add full prefix like CS-UY
                available_schools_abbr.add(school_suffix)

                # Level detection
                if "U" in school_suffix:
                    available_levels.add("undergraduate")
                elif ("G" in school_suffix) or (school_suffix in ["LW", "MD", "DN"]):
                    available_levels.add("graduate")
                else:
                    available_levels.add("other_graduate_professional")

    # Group subjects
    grouped_subjects = {}
    
    # 1. Reverse map all known prefixes to their group
    prefix_to_group = {}
    for group_name, prefixes_in_group in DETAILED_SUBJECT_MAP.items():
        for p in prefixes_in_group:
            prefix_to_group[p] = group_name

    # 2. Assign each available prefix to a group
    assigned_prefixes = set()

    for avail_p in available_prefixes:
        # Check exact match first
        if avail_p in prefix_to_group:
            group = prefix_to_group[avail_p]
            if group not in grouped_subjects:
                grouped_subjects[group] = []
            grouped_subjects[group].append(avail_p)
            assigned_prefixes.add(avail_p)
            continue
        
        # Check if it starts with any known prefix
        base_prefix = avail_p.split("-")[0]
        if base_prefix in prefix_to_group:
            group = prefix_to_group[base_prefix]
            if group not in grouped_subjects:
                grouped_subjects[group] = []
            grouped_subjects[group].append(avail_p)
            assigned_prefixes.add(avail_p)

    # 3. Handle Others
    others = available_prefixes - assigned_prefixes
    clean_others = {p for p in others if not any(p + "-" in op for op in available_prefixes)}
    if clean_others:
        # Try to clean up "Other" by removing redundant base prefixes if specific ones exist
        # But for now, just list them
        grouped_subjects["Other"] = sorted(list(clean_others))

    # Sort the lists within groups
    for group in grouped_subjects:
        grouped_subjects[group] = sorted(list(set(grouped_subjects[group])))

    display_schools = [SCHOOL_MAP_CONSOLIDATED.get(abbr, abbr) for abbr in available_schools_abbr]
    all_semesters_query = db.query(DBSection.semester).distinct().all()
    all_semesters_list = [s[0] for s in all_semesters_query if s[0]]

    # Prepare list of all subject groups for UI "grey out" logic
    all_subject_groups = sorted(list(set(list(DETAILED_SUBJECT_MAP.keys()) + ["Other"])))

    return {
        "semesters": sort_semesters_chronologically(all_semesters_list),
        "levels": sorted(
            list(available_levels),
            key=lambda x: {
                "undergraduate": 0,
                "graduate": 1,
                "phd_doctoral": 2,
                "other_graduate_professional": 3,
            }.get(x, 99),
        ),
        "schools": sorted(list(set(display_schools))),
        "subjects": grouped_subjects,
        "all_subject_groups": all_subject_groups,
    }


@app.get("/courses", response_model=list[CourseSchema])
def get_courses(
    q: str | None = Query(None, alias="query"),
    credits: float | None = None,
    semester: str | None = None,
    level: list[str] | None = Query(None),
    school: list[str] | None = Query(None),
    subject: list[str] | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: DBUser = Depends(get_current_user),
):
    """Search and filter courses.

    Supports filtering by query (title/desc), credits, semester, level, school, and subject.
    """
    query = db.query(DBCourse)

    # EXACT ID SEARCH OVERRIDE
    # If the query looks like a course ID (e.g. CSCI-UA 101), we ignore other filters
    # If the query looks like a course ID (e.g. CSCI-UA 101), we ignore other filters

    if q and re.match(r"^[a-zA-Z]+-?[a-zA-Z]*\s?\d+$", q.strip()):
        search_norm = q.replace(" ", "").replace("-", "").lower()
        exact_match = db.query(DBCourse).filter(DBCourse.search_id == search_norm).first()
        if exact_match:
            return [exact_match]

    if q:
        search_norm = q.replace(" ", "").replace("-", "").lower()
        
        # Database-side scoring for relevance
        from sqlalchemy import case, desc, func
        
        # We assign scores based on where the match is found:
        # 1. Title EXACT match (or starts with) -> Highest Priority
        # 2. Title contains -> High Priority
        # 3. ID match -> Medium Priority
        # 4. Description match -> Low Priority
        
        # Use explicit lower() for consistent behavior across DB drivers
        title_lower = func.lower(DBCourse.title)
        q_lower = q.lower()
        
        relevance_score = case(
            (title_lower == q_lower, 1000),                   # Exact title match
            (title_lower.like(f"{q_lower}%"), 100),           # Starts with query
            (title_lower.like(f"%{q_lower}%"), 80),           # Contains in title
            (DBCourse.search_id.ilike(f"%{search_norm}%"), 60), # ID match
            (func.lower(DBCourse.description).like(f"%{q_lower}%"), 20), # Description match
            else_=0
        )

        query = query.filter(
            (DBCourse.title.ilike(f"%{q}%"))
            | (DBCourse.description.ilike(f"%{q}%"))
            | (DBCourse.search_id.ilike(f"%{search_norm}%"))
        )
        
        # Apply sorting
        query = query.order_by(desc(relevance_score))

    if credits is not None:
        query = query.filter(DBCourse.credits == credits)

    if semester:
        from app.database import DBSection
        query = query.filter(DBCourse.sections.any(DBSection.semester == semester))

    if school:
        actual_schools_abbr = []
        for s_name in school:
            if s_name in SCHOOL_ABBREVIATIONS:
                actual_schools_abbr.extend(SCHOOL_ABBREVIATIONS[s_name])
            else:
                actual_schools_abbr.append(s_name)

        school_filters = [DBCourse.id.like(f"%-{s} %") for s in actual_schools_abbr]
        query = query.filter(or_(*school_filters))

    if subject:
        subject_filters = [DBCourse.id.like(f"{s}%") for s in subject]
        query = query.filter(or_(*subject_filters))

    if level:
        from typing import Any

        level_conditions: list[Any] = []
        for level_str in level:
            if level_str.lower() == "undergraduate":
                level_conditions.append(DBCourse.id.like("%-U%"))
            elif level_str.lower() == "graduate":
                level_conditions.append(
                    (DBCourse.id.like("%-G%"))
                    | (DBCourse.id.like("%-LW %"))
                    | (DBCourse.id.like("%-MD %"))
                    | (DBCourse.id.like("%-DN %"))
                )
            elif level_str.lower() == "phd_doctoral":
                # Assuming PhD/Doctoral are high-numbered graduate courses (e.g., 8000+)
                level_conditions.append(
                    (DBCourse.id.like("%-G% %8%")) | (DBCourse.id.like("%-G% %9%"))
                )
            elif level_str.lower() == "other_graduate_professional":
                # Catch-all for professional degrees not easily classified by U/G prefix
                # Excludes already handled U, G, LW, MD, DN, and also the identified PhD/Doctoral
                level_conditions.append(
                    ~DBCourse.id.like("%-U%")
                    & ~DBCourse.id.like("%-G%")
                    & ~DBCourse.id.like("%-LW %")
                    & ~DBCourse.id.like("%-MD %")
                    & ~DBCourse.id.like("%-DN %")
                    & ~(DBCourse.id.like("%-G% %8%"))  # Exclude already covered PhD
                    & ~(DBCourse.id.like("%-G% %9%"))
                )
        if level_conditions:
            query = query.filter(or_(*level_conditions))

    # Pagination
    offset = (page - 1) * limit
    courses = query.offset(offset).limit(limit).all()

    # Post-processing: Filter sections if specific filters are applied
    # This ensures that if I search for "Fall 2024", I only see Fall 2024 sections in the response
    if semester:
        for course in courses:
            course.sections = [s for s in course.sections if s.semester == semester]

    logger.info(f"Found {len(courses)} courses for query: {q}")
    return courses


@app.get("/courses/stream")
async def stream_courses(
    q: str | None = Query(None, alias="query"),
    semester: str | None = None,
    level: str | None = None,
    school: list[str] | None = Query(None),
    subject: list[str] | None = Query(None),
    use_semantic: bool = False,
    limit: int = 100,
    token_query: str | None = Query(None, alias="token"),
    db: Session = Depends(get_db),
):
    """Stream course results with 'thinking' events for AI search."""
    
    async def event_generator():
        # Authenticate manually for the stream since it might come from query
        try:
            current_user = await get_current_user(token_query=token_query, db=db)
        except HTTPException:
            yield f"data: {json.dumps({'type': 'error', 'content': 'Authentication failed'})}\n\n"
            return

        # 1. Thought: Analysis
        yield f"data: {json.dumps({'type': 'thought', 'content': 'Analyzing search intent...'})}\n\n"
        await asyncio.sleep(0.5)

        results = []

        if use_semantic and q:
            # 2. Thought: Search
            yield f"data: {json.dumps({'type': 'thought', 'content': f'Searching knowledge base for: {q}'})}\n\n"
            
            try:
                from app.embeddings import perform_vector_search
                
                # Run synchronous search
                results = perform_vector_search(db, q, limit)
                
            except Exception as e:
                logger.error(f"Semantic search failed: {e}")
                yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"
                return

        else:
            # Fallback to standard search if no semantic flag or query
            yield f"data: {json.dumps({'type': 'thought', 'content': 'Performing standard keyword search...'})}\n\n"
            # Reuse get_courses logic essentially, but we need to call it or copy logic.
            # Calling get_courses directly is easier if we can genericize it.
            # specific filters would need to be passed
            # For now, let's just do a basic filtered query here to save code duplication
            # OR better: call the get_courses function directly!
            results = get_courses(
                q=q, 
                semester=semester, 
                level=level if level else None, # get_courses expects list or None
                school=school, 
                subject=subject,
                limit=limit, 
                db=db,
                current_user=current_user # Pass current_user
            )
            if not isinstance(results, list): # handle pagination result if it changes
                 results = []

        # Serialize results using Pydantic model
        # We need to convert SQLAlchemy objects to dicts or let Pydantic handle it.
        # Since we are dumping to JSON manually for SSE, we need `jsonable_encoder` or similar.
        from fastapi.encoders import jsonable_encoder
        results_json = jsonable_encoder([CourseSchema.model_validate(c) for c in results])
        
        yield f"data: {json.dumps({'type': 'result', 'content': results_json})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/courses/{course_id}", response_model=CourseSchema)
def get_course(
    course_id: str,
    db: Session = Depends(get_db),
    current_user: DBUser = Depends(get_current_user),
):
    """Get details for a specific course by ID."""
    course = db.query(DBCourse).filter(DBCourse.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course





@app.get("/search/vector", response_model=list[CourseSchema])
def vector_search(
    q: str,
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: DBUser = Depends(get_current_user),
):
    """Perform semantic search using Cloud-Native APIs.

    1. Embed query via Hugging Face Inference API (BGE-M3).
    2. Retrieve candidates via pgvector cosine distance.
    3. Rerank via Jina AI API (jina-reranker-v2).
    """
    from app.embeddings import perform_vector_search

    try:
        return perform_vector_search(db, q, limit)
    except Exception as e:
        logger.error(f"Vector search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))




@app.post("/scrape/albert")
def trigger_albert_scrape(subject: str = "CSCI-UA", db: Session = Depends(get_db)):
    """Trigger an Albert scrape for a specific subject (Skeleton Mode)."""
    logger.info(f"Triggering Albert scrape for subject: {subject}")
    scraper = NYU_Albert_Scraper()
    scraper.scrape_subject(subject)

    # Logic to persist Albert data (which includes Sections)
    return {
        "message": "Albert scraping initiated (Skeleton Mode)",
        "subject": subject,
    }


# --- Instructor Endpoints ---


@app.get("/instructors", response_model=list[InstructorResponse])
def get_instructors(
    db: Session = Depends(get_db), current_user: DBUser = Depends(get_current_user)
):
    """Get all instructors."""
    instructors = db.query(DBInstructor).all()

    # Convert photo paths to URLs
    for instructor in instructors:
        if instructor.photo_local_path:
            instructor.photo_url = (
                f"/static/instructor_photos/{os.path.basename(instructor.photo_local_path)}"
            )

    return instructors


@app.get("/instructors/{instructor_id}", response_model=InstructorResponse)
def get_instructor(
    instructor_id: int,
    db: Session = Depends(get_db),
    current_user: DBUser = Depends(get_current_user),
):
    """Get a specific instructor by ID."""
    instructor = db.query(DBInstructor).filter(DBInstructor.id == instructor_id).first()
    if not instructor:
        raise HTTPException(status_code=404, detail="Instructor not found")

    # Convert photo path to URL
    if instructor.photo_local_path:
        instructor.photo_url = (
            f"/static/instructor_photos/{os.path.basename(instructor.photo_local_path)}"
        )

    return instructor


@app.post("/instructors/sync")
def sync_instructors(db: Session = Depends(get_db)):
    """Scrape faculty directory and sync instructor data."""
    from app.instructor_scraper import update_instructor_database

    try:
        count = update_instructor_database(db)
        return {"message": "Instructor sync completed", "instructors_processed": count}
    except Exception as e:
        logger.error(f"Instructor sync failed: {e}")
        raise HTTPException(status_code=500, detail=f"Instructor sync failed: {str(e)}") from e


@app.get("/courses/{course_id}/instructors", response_model=list[InstructorResponse])
def get_course_instructors(
    course_id: str,
    db: Session = Depends(get_db),
    current_user: DBUser = Depends(get_current_user),
):
    """Get all instructors for a specific course."""
    # Get unique instructors for this course
    instructors = (
        db.query(DBInstructor)
        .join(DBCourseInstructor)
        .filter(DBCourseInstructor.course_id == course_id)
        .distinct()
        .all()
    )

    # Convert photo paths to URLs
    for instructor in instructors:
        if instructor.photo_local_path:
            instructor.photo_url = (
                f"/static/instructor_photos/{os.path.basename(instructor.photo_local_path)}"
            )

    return instructors
