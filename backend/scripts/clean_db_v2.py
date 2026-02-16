import html
import logging
import re

from app.database import DBCourse, SessionLocal

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def clean_text(text: str | None) -> str | None:
    if not text:
        return text

    # 1. Unescape HTML entities
    text = html.unescape(text)

    # 2. Replace non-breaking spaces
    text = text.replace("\xa0", " ").replace("\r", " ").replace("\n", " ")

    # 3. Collapse multiple spaces (first pass)
    text = re.sub(r"\s+", " ", text).strip()

    # 4. Specific fixes for user-reported issues:
    # "Prerequisite:CS-UY" -> "Prerequisite: CS-UY"
    text = re.sub(r"(Prerequisites?|Requirements?):(\S)", r"\1: \2", text, flags=re.IGNORECASE)

    # "4513or" -> "4513 or"
    text = re.sub(r"(\d)(or|and)\b", r"\1 \2", text)

    # 5. Remove artifacts
    text = text.replace("<br>", " ").replace("<p>", " ").replace("</p>", " ")

    # 6. Final collapse
    text = re.sub(r"\s+", " ", text).strip()

    return text


def clean_database():
    db = SessionLocal()
    try:
        courses = db.query(DBCourse).all()
        logger.info(f"Checking {len(courses)} courses for extended cleaning...")

        updated_count = 0
        for course in courses:
            original_desc = course.description
            original_prereq = course.prerequisites  # Check this too if it exists in DB model?

            # The user mentioned "requirements yellow colored hazard box" which corresponds to prerequisites field usually
            # But in the screenshot it looked like text in description or a separate field.
            # In CourseModal.tsx, it renders `course.prerequisites` in the amber box.

            new_desc = clean_text(original_desc)
            new_prereq = clean_text(course.prerequisites) if course.prerequisites else None

            changed = False
            if new_desc != original_desc:
                course.description = new_desc
                changed = True

            if new_prereq != course.prerequisites:
                course.prerequisites = new_prereq
                changed = True

            if changed:
                updated_count += 1
                if updated_count % 1000 == 0:
                    logger.info(f"Cleaned {updated_count} courses so far...")
                    db.commit()

        db.commit()
        logger.info(f"Cleaning complete. Updated {updated_count} courses.")

    except Exception as e:
        logger.error(f"Error during cleaning: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    clean_database()
