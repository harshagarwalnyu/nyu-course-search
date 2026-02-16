import os
import sys

import pytest
from app.database import Base, SessionLocal, engine, get_db
from fastapi.testclient import TestClient

# Add the backend directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app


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
    yield
    # We don't drop tables here to avoid breaking concurrent tests or state, 
    # but for auth flow we might want clean user table. 
    # Since we use Docker Postgres, let's keep it persistent or drop if needed.
    # For now, drop to ensure clean state for auth tests.
    Base.metadata.drop_all(bind=engine)


def test_auth_otp_flow():
    # 1. Request OTP for non-nyu email
    response = client.post("/auth/request-otp", json={"email": "test@gmail.com"})
    assert response.status_code == 400
    assert "nyu.edu" in response.json()["detail"]

    # 2. Request OTP for nyu email
    email = "student@nyu.edu"
    response = client.post("/auth/request-otp", json={"email": email})
    assert response.status_code == 200
    assert response.json()["message"] == "OTP sent to your NYU email"

    # 3. Verify OTP (we need to get it from DB since we mock email)
    db = SessionLocal()
    from app.database import DBUserOTP

    # In a real test, we might mock the generate_otp to return a fixed value
    # But here we'll just check if it was created
    otp_record = db.query(DBUserOTP).filter(DBUserOTP.email == email).first()
    assert otp_record is not None

    # Since we can't easily get the plain OTP from hash, let's mock generate_otp in auth.py for this test
    # Or just manually set a known OTP hash
    from app.auth import get_otp_hash

    known_otp = "123456"
    otp_record.otp_hash = get_otp_hash(known_otp)
    db.commit()

    # 4. Verify with correct OTP
    response = client.post("/auth/verify-otp", json={"email": email, "otp": known_otp})
    assert response.status_code == 200
    assert "access_token" in response.json()
    token = response.json()["access_token"]

    # 5. Access protected route
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == email


def test_favorites_flow():
    # Setup: Create user and course
    email = "fav_user@nyu.edu"
    client.post("/auth/request-otp", json={"email": email})

    db = SessionLocal()
    from app.auth import get_otp_hash
    from app.database import DBCourse, DBUserOTP

    otp_record = db.query(DBUserOTP).filter(DBUserOTP.email == email).first()
    otp_record.otp_hash = get_otp_hash("111111")

    course = DBCourse(
        id="TEST-101",
        search_id="test101",
        title="Test Course",
        description="Desc",
        credits=4.0,
    )
    db.add(course)
    db.commit()

    response = client.post("/auth/verify-otp", json={"email": email, "otp": "111111"})
    token = response.json()["access_token"]

    # 1. Favorite course
    response = client.post(
        "/courses/TEST-101/favorite",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "added"

    # 2. Check favorites
    response = client.get("/users/me/favorites", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == "TEST-101"

    # 3. Unfavorite
    response = client.post(
        "/courses/TEST-101/favorite",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "removed"

    # 4. Check favorites again
    response = client.get("/users/me/favorites", headers={"Authorization": f"Bearer {token}"})
    assert len(response.json()) == 0
