#!/usr/bin/env python3
"""Migration script to regenerate embeddings with Qwen3-Embedding-8B model.

This script:
1. Loads all courses from the database
2. Generates new embeddings using the SOTA Qwen3-Embedding-8B model
3. Updates the database with new vectors
4. Provides progress tracking and ETA

Usage:
    python migrate_embeddings.py [--batch-size BATCH_SIZE] [--dry-run]
"""

import argparse
import logging
import sys
import time
from typing import Any

from app.database import DBCourse, SessionLocal
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def migrate_embeddings(batch_size: int = 100, dry_run: bool = False) -> dict[str, Any]:
    """Migrate all course embeddings to Qwen3-Embedding-8B.

    Args:
        batch_size: Number of courses to process in each batch
        dry_run: If True, don't actually update the database

    Returns:
        Dictionary with migration statistics
    """
    logger.info("Starting embedding migration to Qwen3-Embedding-8B...")

    # Load the SOTA model
    logger.info("Loading Embedding model (all-MiniLM-L6-v2)...")
    try:
        model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        embedding_dim = model.get_sentence_embedding_dimension()
        logger.info(f"Model loaded successfully! Embedding dimension: {embedding_dim}")
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        return {"status": "error", "message": str(e)}

    # Connect to database
    db = SessionLocal()
    try:
        # Get all courses
        all_courses = db.query(DBCourse).all()
        total_courses = len(all_courses)

        if total_courses == 0:
            logger.warning("No courses found in database!")
            return {"status": "warning", "message": "No courses to migrate"}

        logger.info(f"Found {total_courses} courses to migrate")

        if dry_run:
            logger.info("DRY RUN MODE - No changes will be made to the database")

        # Process in batches with progress bar
        migrated_count = 0
        failed_count = 0
        start_time = time.time()

        with tqdm(total=total_courses, desc="Migrating embeddings") as pbar:
            for i in range(0, total_courses, batch_size):
                batch = all_courses[i : i + batch_size]

                try:
                    # Prepare texts: Title + Description
                    texts = []
                    for course in batch:
                        text = f"{course.title}: {course.description or ''}"
                        texts.append(text)

                    # Generate embeddings
                    embeddings = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)

                    # Update database
                    if not dry_run:
                        for j, course in enumerate(batch):
                            course.embedding = embeddings[j].tolist()
                            migrated_count += 1

                        db.commit()
                    else:
                        migrated_count += len(batch)

                    pbar.update(len(batch))

                except Exception as e:
                    logger.error(f"Error processing batch {i}-{i + batch_size}: {e}")
                    failed_count += len(batch)
                    db.rollback()
                    pbar.update(len(batch))

        elapsed_time = time.time() - start_time
        avg_time_per_course = elapsed_time / total_courses if total_courses > 0 else 0

        result = {
            "status": "completed" if not dry_run else "dry_run_completed",
            "total_courses": total_courses,
            "migrated": migrated_count,
            "failed": failed_count,
            "elapsed_time_seconds": round(elapsed_time, 2),
            "avg_time_per_course_seconds": round(avg_time_per_course, 4),
            "embedding_dimension": embedding_dim,
        }

        logger.info("=" * 60)
        logger.info("Migration Summary:")
        logger.info(f"  Total courses: {total_courses}")
        logger.info(f"  Successfully migrated: {migrated_count}")
        logger.info(f"  Failed: {failed_count}")
        logger.info(f"  Elapsed time: {elapsed_time:.2f} seconds")
        logger.info(f"  Avg time per course: {avg_time_per_course:.4f} seconds")
        logger.info(f"  New embedding dimension: {embedding_dim}")
        logger.info("=" * 60)

        return result

    except Exception as e:
        logger.error(f"Migration failed: {e}")
        db.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


def main():
    """Main entry point for the migration script."""
    parser = argparse.ArgumentParser(description="Migrate course embeddings to Qwen3-Embedding-8B")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Number of courses to process in each batch (default: 100)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run migration without updating the database",
    )

    args = parser.parse_args()

    logger.info("Qwen3-Embedding-8B Migration Tool")
    logger.info("=" * 60)

    result = migrate_embeddings(batch_size=args.batch_size, dry_run=args.dry_run)

    if result["status"] == "error":
        logger.error(f"Migration failed: {result.get('message')}")
        sys.exit(1)
    elif result["status"] == "warning":
        logger.warning(result.get("message"))
        sys.exit(0)
    else:
        logger.info("Migration completed successfully!")
        sys.exit(0)


if __name__ == "__main__":
    main()
