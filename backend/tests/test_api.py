import pytest
from app.database import Base, DBCourse, DBSection, SessionLocal, engine, get_db
from fastapi.testclient import TestClient
from main import app

# Override the get_db dependency for tests
def override_get_db():
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    # Seed Data
    db = SessionLocal()

    def create_c(cid, title, desc, credits):
        sid = cid.replace(" ", "").replace("-", "").lower()
        return DBCourse(
            id=cid,
            search_id=sid,
            title=title,
            description=desc,
            credits=credits,
        )

    course1 = create_c("CSCI-UA 101", "Intro to CS", "Basics", 4.0)
    course2 = create_c("MATH-UA 121", "Calculus I", "Derivatives", 4.0)
    course3 = create_c("CSCI-UA 473", "Machine Learning", "ML models", 4.0)

    try:
        db.add_all([course1, course2, course3])
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

    yield
    Base.metadata.drop_all(bind=engine)


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["service"] == "NYU Course Search Backend"


def test_get_courses_pagination():
    response = client.get("/courses?page=1&limit=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_get_courses_filter_title():
    response = client.get("/courses?q=Intro")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == "CSCI-UA 101"


def test_get_courses_filter_credits():
    response = client.get("/courses?credits=4.0")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3


def test_get_single_course_found():
    # Use URL encoding for the space
    course_id = "CSCI-UA 473"
    response = client.get(f"/courses/{course_id}")
    assert response.status_code == 200
    assert response.json()["id"] == course_id
    assert response.json()["title"] == "Machine Learning"


def test_get_courses_filter_none_found():
    response = client.get("/courses?q=NONEXISTENT")
    assert response.status_code == 200
    assert response.json() == []


def test_get_courses_filter_semester():
    from app.database import DBSection

    db = SessionLocal()
    # Add sections for an existing course
    section1 = DBSection(
        id="s1",
        course_id="CSCI-UA 101",
        section_code="001",
        semester="Fall 2024",
        timing="MW 9-10",
    )
    section2 = DBSection(
        id="s2",
        course_id="CSCI-UA 101",
        section_code="002",
        semester="Spring 2025",
        timing="TR 2-3",
    )
    db.add_all([section1, section2])
    db.commit()
    db.close()

    # Filter by Fall 2024
    response = client.get("/courses?semester=Fall 2024")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == "CSCI-UA 101"
    # Verify ONLY Fall 2024 sections are returned
    assert len(data[0]["sections"]) == 1
    assert data[0]["sections"][0]["semester"] == "Fall 2024"
    assert data[0]["sections"][0]["section_code"] == "001"


from unittest.mock import MagicMock, patch


def test_get_single_course_not_found():
    response = client.get("/courses/INVALID-999")
    assert response.status_code == 404


def test_albert_scrape_trigger():
    response = client.post("/scrape/albert?subject=CSCI-UA")
    assert response.status_code == 200
    assert response.json()["subject"] == "CSCI-UA"


@patch("app.worker.scrape_courses_task.delay")
def test_trigger_scrape_mocked(mock_delay):
    # Setup mock return
    mock_task = MagicMock()
    mock_task.id = "test-task-id"
    mock_delay.return_value = mock_task

    response = client.post("/scrape")
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == "test-task-id"
    assert data["status"] == "Pending"

    # Verify task was called
    from app.config import settings

    mock_delay.assert_called_once_with(settings.DEFAULT_SCRAPE_URL)
