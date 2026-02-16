"""Seed data for course search database."""

from app.database import DBCourse, DBCourseInstructor, DBInstructor, DBSection, SessionLocal


def seed_database():
    db = SessionLocal()
    try:
        # Check if already seeded
        if db.query(DBCourse).first():
            print("Database already has data. Skipping seed.")
            return

        print("Seeding database with initial data...")

        # Sample Instructor
        yann = DBInstructor(
            name="Yann LeCun",
            title="Silver Professor of Computer Science",
            photo_url="https://cims.nyu.edu/~lecun/yann-20170130-51b.jpg",
            profile_url="https://cims.nyu.edu/~lecun/",
            research_interests=(
                "Machine Learning, Computer Vision, ""Mobile Robotics, Computational Neuroscience"
            ),
        )
        db.add(yann)
        db.flush()

        # Sample Course
        ds = DBCourse(
            id="DS-GA 1001",
            title="Introduction to Data Science",
            description=(
                "This course provides an overview of the field of data science, covering topics "
                "such as data collection, cleaning, analysis, and visualization."
            ),
            credits=3.0,
            embedding=[0.0] * 384,  # Placeholder for all-MiniLM-L6-v2 size
        )
        db.add(ds)
        db.flush()

        # Link Instructor and Course via Section
        sec = DBSection(
            course_id=ds.id,
            section_code="001",
            semester="Spring 2026",
            timing="Tue 4:55PM - 6:55PM",
            instructor="Yann LeCun",
            location="Online",
            status="Open",
            type="Lecture",
        )
        db.add(sec)
        db.flush()

        # Add to bridge table
        bridge = DBCourseInstructor(course_id=ds.id, instructor_id=yann.id)
        db.add(bridge)

        db.commit()
        print("✓ Database seeded successfully.")
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
