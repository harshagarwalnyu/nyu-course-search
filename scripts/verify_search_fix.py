import requests
import json
import sys
import os

# Add backend to path to import auth
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

# Override DB URL for Host -> Docker connection
os.environ["DATABASE_URL"] = "postgresql://user:password@localhost:5433/course_db"

from app.auth import create_access_token
from app.database import SessionLocal, DBUser

def create_test_user():
    db = SessionLocal()
    try:
        email = "test@nyu.edu"
        user = db.query(DBUser).filter(DBUser.email == email).first()
        if not user:
            print(f"Creating test user: {email}")
            user = DBUser(email=email)
            db.add(user)
            db.commit()
        else:
            print(f"Test user {email} already exists.")
    except Exception as e:
        print(f"Error creating test user: {e}")
    finally:
        db.close()

def test_search():
    # Ensure user exists
    create_test_user()

    base_url = "http://localhost:8005"
    
    # 1. Generate Auth Token
    print("Generating auth token...")
    token = create_access_token(data={"sub": "test@nyu.edu"})
    headers = {"Authorization": f"Bearer {token}"}
    
    # The frontend sends 'query'
    params = {"query": "machine learning"}
    
    print(f"Testing search with params: {params}")
    try:
        response = requests.get(f"{base_url}/courses", params=params, headers=headers)
        response.raise_for_status()
        results = response.json()
        
        print(f"Search returned {len(results)} results.")
        if len(results) > 0:
            first_course = results[0]
            print(f"Top result: {first_course.get('id')} - {first_course.get('title')}")
            print("SUCCESS: Search found results!")
        else:
            print("FAILURE: No results found.")
            
    except Exception as e:
        print(f"Error connecting to backend: {e}")
        if hasattr(e, 'response') and e.response is not None:
             print(f"Response: {e.response.text}")
        print("Note: Ensure the backend is running locally at http://localhost:8005")

if __name__ == "__main__":
    test_search()
