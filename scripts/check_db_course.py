import os
import sys

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from backend.app.database import DBCourse, SessionLocal


def check_course():
    db = SessionLocal()
    try:
        # Check for csuy3943
        search_norm = "csuy3943"
        course = db.query(DBCourse).filter(DBCourse.search_id == search_norm).first()
        if course:
            print(f"Found course: {course.id} - {course.title}")
        else:
            print(f"Course with search_id '{search_norm}' not found.")
            
            # search for anything matching 3943
            others = db.query(DBCourse).filter(DBCourse.id.like("%3943%")).all()
            if others:
                print("Other matches:")
                for o in others:
                    print(f"  {o.id}: {o.title} (search_id: {o.search_id})")
            else:
                print("No courses found with '3943' in ID.")
    finally:
        db.close()

if __name__ == "__main__":
    check_course()
