import os
import sys

import pytest
from app.database import Base, DBCourse, DBSection, SessionLocal, engine, get_db
from fastapi.testclient import TestClient

# Add the 'backend' directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from main import app


# Override the get_db dependency for tests
def override_get_db():
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="module")
def client():
    # Drop all tables and recreate them for a clean state
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    # Seed some data
    c1 = DBCourse(
        id="CSCI-UA 101",
        search_id="csciua101",
        title="Intro to CS",
        description="Basics",
        credits=4.0,
    )
    c2 = DBCourse(
        id="CS-UY 1114",
        search_id="csuy1114",
        title="Intro to Programming",
        description="Python",
        credits=4.0,
    )
    c3 = DBCourse(
        id="ECON-UA 1",
        search_id="econua1",
        title="Intro to Econ",
        description="Micro",
        credits=4.0,
    )
    c4 = DBCourse(
        id="DS-GA 1001",
        search_id="dsga1001",
        title="Intro to Data Science",
        description="Data",
        credits=3.0,
    )
    c5 = DBCourse(
        id="MATH-UA 121",
        search_id="mathua121",
        title="Calculus I",
        description="Math",
        credits=4.0,
    )
    c6 = DBCourse(
        id="BIOL-GA 100",
        search_id="biolga100",
        title="Biology Grad",
        description="Biology",
        credits=4.0,
    )
    c7 = DBCourse(
        id="ART-SHU 200",
        search_id="artshu200",
        title="Shanghai Art",
        description="Art",
        credits=4.0,
    )
    c8 = DBCourse(
        id="FILM-GT 100",
        search_id="filmgt100",
        title="Film Grad",
        description="Film",
        credits=4.0,
    )

    # Add a section for semester filtering
    s1 = DBSection(
        id="S1_1",
        course_id="CSCI-UA 101",
        section_code="001",
        semester="Fall 2024",
    )
    db.add_all([c1, c2, c3, c4, c5, c6, c7, c8, s1])
    db.commit()
    db.close()

    with TestClient(app) as c:
        yield c




def test_multi_subject_filter(client):
    response = client.get("/courses?subject=CSCI&subject=CS")
    assert response.status_code == 200
    data = response.json()
    ids = {c["id"] for c in data}
    assert "CSCI-UA 101" in ids
    assert "CS-UY 1114" in ids
    assert "ECON-UA 1" not in ids


def test_multi_school_filter(client):
    response = client.get("/courses?school=UA&school=UY")
    assert response.status_code == 200
    data = response.json()
    ids = {c["id"] for c in data}
    assert "CSCI-UA 101" in ids
    assert "CS-UY 1114" in ids
    assert "ECON-UA 1" in ids  # ECON-UA 1 is in UA
    assert "DS-GA 1001" not in ids  # DS-GA is not in UA or UY


def test_single_subject_filter(client):
    response = client.get("/courses?subject=ECON")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == "ECON-UA 1"


def test_multi_level_filter(client):
    response = client.get("/courses?level=undergraduate&level=graduate")
    assert response.status_code == 200
    data = response.json()
    ids = {c["id"] for c in data}
    assert "CSCI-UA 101" in ids
    assert "ECON-UA 1" in ids
    assert "DS-GA 1001" in ids
    assert "BIOL-GA 100" in ids
    assert "CS-UY 1114" in ids
    assert "MATH-UA 121" in ids


def test_semester_filter(client):
    response = client.get("/courses?semester=Fall%202024")  # Encoded space
    assert response.status_code == 200
    data = response.json()
    ids = {c["id"] for c in data}
    assert "CSCI-UA 101" in ids
    assert "CS-UY 1114" not in ids  # Only c1 has section


def test_options_endpoint_initial(client):
    response = client.get("/options")
    assert response.status_code == 200
    data = response.json()
    assert "semesters" in data
    assert "levels" in data
    assert "schools" in data
    assert "subjects" in data
    assert "Fall 2024" in data["semesters"]
    assert "undergraduate" in data["levels"]
    assert "graduate" in data["levels"]
    assert "College of Arts & Science (CAS)" in data["schools"]
    assert "Tandon School of Engineering (SOE)" in data["schools"]
    assert "Graduate School of Arts & Science (GSAS)" in data["schools"]
    assert "NYU Shanghai" in data["schools"]
    assert "Tisch School of the Arts" in data["schools"]
    assert "Computer Science" in data["subjects"]
    assert "CSCI" in data["subjects"]["Computer Science"]
    assert "DS" in data["subjects"]["Data Science"]


def test_options_endpoint_cascading(client):
    # Filter by Fall 2024 semester, only CSCI-UA 101 has a section
    response = client.get("/options?semester=Fall%202024")
    assert response.status_code == 200
    data = response.json()
    assert data["semesters"] == ["Fall 2024"]  # Should reflect the input semester as active option
    assert data["levels"] == ["undergraduate"]
    assert data["schools"] == ["College of Arts & Science (CAS)"]
    assert "CSCI" in data["subjects"]["Computer Science"]
