"""Test script to initialize database with new instructor tables and test scraping."""

import os
import sys

# Add parent directory to path (backend/)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, init_db
from app.instructor_scraper import update_instructor_database

print("Initializing database with new schema...")
init_db()
print("✓ Database initialized")

print("\nTesting instructor scraper...")
db = SessionLocal()
try:
    count = update_instructor_database(db)
    print(f"✓ Scraped and stored {count} instructors")
except Exception as e:
    print(f"✗ Scraping failed: {e}")
    import traceback

    traceback.print_exc()
finally:
    db.close()

print("\nDone!")
