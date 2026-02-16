import logging
from typing import Any

from celery import Celery
from sqlalchemy.exc import IntegrityError

from .config import settings
from .database import DBCourse, DBSection, SessionLocal
from .scraper.bulletin import NYU_Bulletin_Scraper
from .scraper.class_search import NYU_ClassSearch_Scraper

logger = logging.getLogger(__name__)

celery_app = Celery("worker", broker=settings.REDIS_URL, backend=settings.REDIS_URL)


@celery_app.task(name="generate_embeddings_task")
def generate_embeddings_task() -> dict[str, Any]:
    """Generates real semantic embeddings using Hugging Face Inference API (BGE-M3)."""
    from app.embeddings import generate_embeddings_api

    db = SessionLocal()
    try:
        courses = db.query(DBCourse).filter(DBCourse.embedding.is_(None)).all()
        if not courses:
            return {"status": "No courses need embeddings"}

        logger.info(
            f"Generating API embeddings for {len(courses)} courses using HF Inference (BGE-M3)..."
        )

        # Prepare texts: Title + Description
        texts = [f"{c.title}: {c.description}" for c in courses]

        # Chunking (API limits usually ~50-100 items per batch)
        batch_size = 50
        total_processed = 0

        for i in range(0, len(courses), batch_size):
            batch_texts = texts[i : i + batch_size]
            batch_courses = courses[i : i + batch_size]

            try:
                embeddings = generate_embeddings_api(batch_texts)

                for idx, c in enumerate(batch_courses):
                    if idx < len(embeddings):
                        c.embedding = embeddings[idx]

                db.commit()  # Commit each batch
                total_processed += len(batch_courses)

            except Exception as e:
                logger.error(f"Batch {i} failed: {e}")
                # Continue to next batch? or retry? For now, log and continue.

        return {"status": "Embeddings generated (API)", "count": total_processed}
    finally:
        db.close()


def run_scrape_courses(task_obj: Any, url: str | None = None) -> dict[str, Any]:
    """Execute the course scraping logic."""
    scrape_url = url or settings.DEFAULT_SCRAPE_URL
    logger.info(f"Starting background scrape for: {scrape_url}")

    scraper = NYU_Bulletin_Scraper(scrape_url)
    courses_iterable = scraper.scrape()

    db = SessionLocal()
    new_count = 0
    total_count = 0
    try:
        for c in courses_iterable:
            total_count += 1
            search_id = c.id.replace(" ", "").replace("-", "").lower()

            # Use an UPSERT-like logic
            db_course = db.query(DBCourse).filter(DBCourse.id == c.id).first()
            if db_course:
                db_course.title = c.title
                db_course.description = c.description
                db_course.credits = c.credits
                db_course.prerequisites = c.prerequisites
                db_course.search_id = search_id
            else:
                new_course = DBCourse(
                    id=c.id,
                    search_id=search_id,
                    title=c.title,
                    description=c.description,
                    credits=c.credits,
                    prerequisites=c.prerequisites,
                )
                db.add(new_course)
                new_count += 1

            if total_count % 20 == 0 and task_obj:
                task_obj.update_state(
                    state="PROGRESS",
                    meta={
                        "current": total_count,
                        "total": 5000,
                        "message": f"Scraped {total_count} courses from Bulletin...",
                    },
                )

            if total_count % 100 == 0:
                db.commit()

        db.commit()
        return {
            "status": "completed",
            "new_records": new_count,
            "total_found": total_count,
        }
    finally:
        db.close()


def run_scrape_sections(
    task_obj: Any,
    srcdb: str,
    semester_name: str,
    subject_limit: int | None = None,
) -> dict[str, Any]:
    """Execute the section scraping logic."""
    logger.info(f"Starting exhaustive section scrape for: {semester_name} ({srcdb})")
    scraper = NYU_ClassSearch_Scraper()
    subjects = scraper.get_all_subjects()
    if subject_limit:
        subjects = subjects[:subject_limit]

    db = SessionLocal()
    total_added = 0
    total_subjects = len(subjects)
    try:
        db.query(DBSection).filter(DBSection.semester == semester_name).delete()
        db.commit()

        for i, subject in enumerate(subjects):
            if task_obj:
                task_obj.update_state(
                    state="PROGRESS",
                    meta={
                        "current": i + 1,
                        "total": total_subjects,
                        "subject": subject,
                        "semester": semester_name,
                        "message": f"Syncing {semester_name}: {subject} ({i + 1}/{total_subjects})",
                    },
                )

            sections_data = scraper.scrape_sections(srcdb, subject=subject)
            for s in sections_data:
                course_id = s.get("code")
                crn = s.get("crn")
                if not course_id or not crn:
                    continue

                db_course = db.query(DBCourse).filter(DBCourse.id == course_id).first()
                if not db_course:
                    details = scraper.get_section_details(srcdb, course_id, crn)
                    try:
                        search_id = course_id.replace(" ", "").replace("-", "").lower()
                        new_course = DBCourse(
                            id=course_id,
                            search_id=search_id,
                            title=details.get("title") or s.get("title") or "Unknown Title",
                            description=scraper.clean_html(
                                details.get("description") or "Details synced from class search."
                            ),
                            credits=0.0,
                        )
                        if details.get("hours_html"):
                            import re

                            h_match = re.search(r"(\d+(?:\.\d+)?)", details["hours_html"])
                            if h_match:
                                new_course.credits = float(h_match.group(1))

                        db.add(new_course)
                        db.commit()
                    except IntegrityError:
                        db.rollback()
                        db_course = db.query(DBCourse).filter(DBCourse.id == course_id).first()

                section_id = f"{srcdb}_{crn}"
                new_section = DBSection(
                    id=section_id,
                    course_id=course_id,
                    section_code=crn,
                    semester=semester_name,
                    timing=s.get("meets"),
                    instructor=s.get("instr"),
                    location=s.get("loc") or s.get("building") or "TBA",
                    status="Open" if s.get("stat") == "A" else "Closed",
                    type=s.get("schd"),
                )
                db.add(new_section)
                total_added += 1

            db.commit()
        return {"semester": semester_name, "count": total_added}
    finally:
        db.close()


@celery_app.task(bind=True, name="scrape_courses_task")
def scrape_courses_task(self: Any, url: str | None = None) -> dict[str, Any]:
    """Celery task wrapper for course scraping."""
    return run_scrape_courses(self, url)


@celery_app.task(bind=True, name="scrape_sections_task")
def scrape_sections_task(self: Any, srcdb: str, semester_name: str) -> dict[str, Any]:
    """Celery task wrapper for section scraping."""
    return run_scrape_sections(self, srcdb, semester_name)


def run_pulse_update(task_obj: Any) -> dict[str, Any]:
    """Lightweight update for section status and timing only."""
    logger.info("Starting Pulse Availability Update...")
    scraper = NYU_ClassSearch_Scraper()
    db = SessionLocal()
    try:
        # Get active semesters (current and upcoming/recently passed)
        semesters = scraper.get_semesters()
        active_sems = [s for s in semesters if s.get("status") == "clss-publish"]

        total_updated = 0
        for sem in active_sems:
            srcdb = sem["code"]
            sem_name = sem["name"]
            # We only update sections that we already have
            existing_sections = db.query(DBSection).filter(DBSection.semester == sem_name).all()

            # Group by subject to minimize FOSE calls
            subjects = list(
                set([s.course_id.split("-")[0] for s in existing_sections if "-" in s.course_id])
            )

            for subject in subjects:
                sections_data = scraper.scrape_sections(srcdb, subject=subject)
                section_map = {f"{srcdb}_{s.get('crn')}": s for s in sections_data}

                for section in existing_sections:
                    if section.id in section_map:
                        s_data = section_map[section.id]
                        section.status = "Open" if s_data.get("stat") == "A" else "Closed"
                        section.timing = s_data.get("meets")
                        total_updated += 1

            db.commit()
        return {
            "status": "Pulse update completed",
            "updated_count": total_updated,
        }
    finally:
        db.close()


@celery_app.task(bind=True, name="full_sync_task")
def full_sync_task(self: Any) -> dict[str, Any]:
    """Orchestrates exhaustive Master Sync for 17,000+ courses."""
    logger.info("Starting Master Exhaustive Sync...")

    # 1. Scrape Global Bulletin + Critical School Silos
    bulletin_urls = [
        "https://bulletins.nyu.edu/courses/",  # Global
        # --- Undergraduate ---
        "https://bulletins.nyu.edu/undergraduate/arts-science/courses/",
        "https://bulletins.nyu.edu/undergraduate/dentistry/courses/",
        "https://bulletins.nyu.edu/undergraduate/individualized-study/courses/",
        "https://bulletins.nyu.edu/undergraduate/business/courses/",
        "https://bulletins.nyu.edu/undergraduate/liberal-studies/courses/",
        "https://bulletins.nyu.edu/undergraduate/abu-dhabi/courses/",
        "https://bulletins.nyu.edu/undergraduate/shanghai/courses/",
        "https://bulletins.nyu.edu/undergraduate/public-service/courses/",
        "https://bulletins.nyu.edu/undergraduate/nursing/courses/",
        "https://bulletins.nyu.edu/undergraduate/global-public-health/courses/",
        "https://bulletins.nyu.edu/undergraduate/professional-studies/courses/",
        "https://bulletins.nyu.edu/undergraduate/social-work/courses/",
        "https://bulletins.nyu.edu/undergraduate/culture-education-human-development/courses/",
        "https://bulletins.nyu.edu/undergraduate/engineering/courses/",
        "https://bulletins.nyu.edu/undergraduate/arts/courses/",
        # --- Graduate ---
        "https://bulletins.nyu.edu/graduate/dentistry/courses/",
        "https://bulletins.nyu.edu/graduate/individualized-study/courses/",
        "https://bulletins.nyu.edu/graduate/arts-science/courses/",
        "https://bulletins.nyu.edu/graduate/business/courses/",
        "https://bulletins.nyu.edu/graduate/abu-dhabi/courses/",
        "https://bulletins.nyu.edu/graduate/medicine-long-island/courses/",
        "https://bulletins.nyu.edu/graduate/medicine-grossman/courses/",
        "https://bulletins.nyu.edu/graduate/shanghai/courses/",
        "https://bulletins.nyu.edu/graduate/public-service/courses/",
        "https://bulletins.nyu.edu/graduate/nursing/courses/",
        "https://bulletins.nyu.edu/graduate/global-public-health/courses/",
        "https://bulletins.nyu.edu/graduate/law/courses/",
        "https://bulletins.nyu.edu/graduate/professional-studies/courses/",
        "https://bulletins.nyu.edu/graduate/social-work/courses/",
        "https://bulletins.nyu.edu/graduate/culture-education-human-development/courses/",
        "https://bulletins.nyu.edu/graduate/engineering/courses/",
        "https://bulletins.nyu.edu/graduate/arts/courses/",
    ]

    for url in bulletin_urls:
        logger.info(f"Targeting Bulletin: {url}")
        run_scrape_courses(self, url=url)

    # 2. Scrape Class Search for Sections and discovery of missing courses
    scraper = NYU_ClassSearch_Scraper()
    semesters = scraper.get_semesters()

    # Identify the last 5 semesters (sorted by code descending)
    all_sems = sorted(semesters, key=lambda x: x.get("code", ""), reverse=True)
    # Filter for those that have sections (published or historical)
    target_sems = [s for s in all_sems if s.get("status") in ["clss-publish", "historical"]][:5]

    logger.info(f"Targeting semesters: {[s['name'] for s in target_sems]}")

    for sem in target_sems:
        run_scrape_sections(self, sem["code"], sem["name"])

    # 3. Generate Embeddings
    generate_embeddings_task.delay()

    return {
        "status": "Master sync completed",
        "semesters_synced": [s["name"] for s in target_sems],
    }


@celery_app.task(bind=True, name="pulse_update_task")
def pulse_update_task(self: Any) -> dict[str, Any]:
    """Celery task wrapper for pulse updates."""
    return run_pulse_update(self)


@celery_app.task(name="sync_all_semesters_task")
def sync_all_semesters_task() -> dict[str, Any]:
    """Task to trigger section sync for all active semesters."""
    scraper = NYU_ClassSearch_Scraper()
    semesters = scraper.get_semesters()

    for sem in semesters:
        if sem.get("status") in ["clss-publish", "historical"]:
            scrape_sections_task.delay(sem["code"], sem["name"])

    return {"semesters_triggered": len(semesters)}
    return {"semesters_triggered": len(semesters)}


@celery_app.task(name="sync_syllabus_to_graph_task")
def sync_syllabus_to_graph_task(course_id: str) -> dict[str, Any]:
    """Syncs a course to the Neo4j Knowledge Graph.
    Uses DeepSeek-R1 (OpenRouter) to extract concepts and prerequisites.
    """
    import json

    import openai

    from .config import settings
    from .database import DBCourse, SessionLocal
    from .graph_models import Concept, CourseNode, Teaches, init_neontology

    # 0. Initialize Neo4j Connection
    init_neontology(
        uri=settings.NEO4J_URI, username=settings.NEO4J_USER, password=settings.NEO4J_PASSWORD
    )

    db = SessionLocal()
    try:
        # 1. Fetch Course Data
        course = db.query(DBCourse).filter(DBCourse.id == course_id).first()
        if not course:
            return {"status": "Course not found", "id": course_id}

        text_content = f"Title: {course.title}\nDescription: {course.description}\nPrereqs: {course.prerequisites}"

        # 2. Extract Knowledge using DeepSeek-R1
        client = openai.OpenAI(
            base_url="https://openrouter.ai/api/v1", api_key=settings.OPENROUTER_API_KEY
        )

        prompt = f"""
        You are an expert Knowledge Graph Engineer.
        Extract detailed academic CONCEPTS from this course.
        
        Input Course:
        {text_content}
        
        Return JSON ONLY:
        {{
            "concepts": ["concept1", "concept2"],
            "prerequisites": ["concept3"]
        }}
        """

        try:
            response = client.chat.completions.create(
                model="deepseek/deepseek-r1",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from DeepSeek")
            data = json.loads(content)
        except Exception as e:
            logger.error(f"DeepSeek extraction failed: {e}")
            # Fallback: Simple keyword extraction (naive)
            data = {"concepts": course.title.split()[:5], "prerequisites": []}

        # 3. Write to Neo4j
        # Create/Find Course Node
        c_node = CourseNode(course_id=course.id, title=course.title)
        c_node.merge()

        # Link Concepts
        for concept_name in data.get("concepts", []):
            conc_node = Concept(name=concept_name)
            conc_node.merge()

            rel = Teaches(source=c_node, target=conc_node)
            rel.merge()

        # Link Prereqs (Simplified: Concept -> Course, or Concept -> Concept)
        # For this MVP, we just create Concept nodes for prereqs
        for prereq in data.get("prerequisites", []):
            p_node = Concept(name=prereq)
            p_node.merge()
            # Logic for prereq edges would go here

        return {"status": "Graph Sync Complete", "nodes_created": len(data.get("concepts", []))}

    except Exception as e:
        logger.error(f"Graph Sync Failed: {e}")
        return {"status": "Failed", "error": str(e)}
    finally:
        db.close()
