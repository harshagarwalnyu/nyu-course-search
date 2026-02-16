import logging
import os
import sys

# Add the current directory to sys.path
sys.path.append(os.getcwd())

# Force local SQLite for this manual run
# os.environ["DATABASE_URL"] = "sqlite:///./local.db"

from app.database import init_db
from app.scraper.class_search import NYU_ClassSearch_Scraper
from app.worker import (
    generate_embeddings_task,
    run_scrape_courses,
    run_scrape_sections,
)

# Setup logging to see progress in console
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def main():
    """Execute manual synchronization script."""
    logger.info("Starting Manual Master Sync (Global Inventory)...")

    # Initialize DB
    init_db()

    # 1. Scrape Global Bulletin
    logger.info("Step 1: Scraping Global Bulletin Inventory...")
    # Passing None for task_obj as we are running manually
    run_scrape_courses(None, url="https://bulletins.nyu.edu/courses/")

    # 2. Scrape Class Search for Sections (Targeting last 5 semesters)
    logger.info("Step 2: Syncing Sections for last 5 semesters...")
    scraper = NYU_ClassSearch_Scraper()
    semesters = scraper.get_semesters()
    all_sems = sorted(semesters, key=lambda x: x.get("code", ""), reverse=True)
    target_sems = [s for s in all_sems if s.get("status") in ["clss-publish", "historical"]][:5]

    for sem in target_sems:
        logger.info(f"Syncing {sem['name']}...")
        run_scrape_sections(None, sem["code"], sem["name"])

    # 3. Generate Embeddings
    logger.info("Step 3: Generating AI Semantic Embeddings...")
    generate_embeddings_task()

    logger.info("Manual Master Sync Completed successfully!")


if __name__ == "__main__":
    main()
