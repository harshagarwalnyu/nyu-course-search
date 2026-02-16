"""Instructor scraper service for NYU Tandon faculty directory.

This module scrapes the NYU Tandon Computer Science faculty directory
to retrieve instructor information including names, titles, photos, and research interests.
"""

import logging
import re
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup
from fuzzywuzzy import fuzz
from PIL import Image
from sqlalchemy.orm import Session

from app.database import DBInstructor

logger = logging.getLogger(__name__)

# Constants
FACULTY_DIRECTORY_URL = "https://engineering.nyu.edu/faculty"
PHOTO_STORAGE_DIR = Path("static/instructor_photos")
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
FUZZY_MATCH_THRESHOLD = 85  # Minimum similarity score for name matching


def ensure_photo_directory() -> None:
    """Ensure the photo storage directory exists."""
    PHOTO_STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def normalize_name(name: str) -> str:
    """Normalize instructor name for matching.

    Args:
        name: Raw name string

    Returns:
        Normalized name (lowercase, no extra spaces)
    """
    # Remove titles like Dr., Prof., etc.
    name = re.sub(r"\b(Dr|Prof|Professor|Mr|Ms|Mrs)\.?\s+", "", name, flags=re.IGNORECASE)
    # Remove extra whitespace
    name = " ".join(name.split())
    return name.strip().lower()


def download_instructor_photo(photo_url: str, instructor_name: str) -> str | None:
    """Download and save instructor photo locally.

    Args:
        photo_url: URL of the instructor photo
        instructor_name: Name of the instructor (for filename)

    Returns:
        Local file path if successful, None otherwise
    """
    try:
        ensure_photo_directory()

        # Create safe filename from instructor name
        safe_name = re.sub(r"[^\w\s-]", "", instructor_name.lower())
        safe_name = re.sub(r"[-\s]+", "_", safe_name)

        # Determine file extension from URL
        ext = ".jpg"
        if "." in photo_url:
            url_ext = photo_url.rsplit(".", 1)[-1].lower()
            if url_ext in ["jpg", "jpeg", "png", "gif", "webp"]:
                ext = f".{url_ext}"

        filename = f"{safe_name}{ext}"
        filepath = PHOTO_STORAGE_DIR / filename

        # Download image
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(photo_url, headers=headers, timeout=10)
        response.raise_for_status()

        # Save original image
        with open(filepath, "wb") as f:
            f.write(response.content)

        # Optimize image (resize to 200x200, compress)
        try:
            img = Image.open(filepath)
            img.thumbnail((200, 200), Image.Resampling.LANCZOS)
            img.save(filepath, optimize=True, quality=85)
        except Exception as e:
            logger.warning(f"Could not optimize image for {instructor_name}: {e}")

        logger.info(f"Downloaded photo for {instructor_name} to {filepath}")
        return str(filepath)

    except Exception as e:
        logger.error(f"Failed to download photo for {instructor_name}: {e}")
        return None


def scrape_faculty_directory() -> list[dict[str, Any]]:
    """Scrape NYU Tandon faculty directory for instructor information.

    Returns:
        List of dictionaries containing instructor data
    """
    faculty_list = []

    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(FACULTY_DIRECTORY_URL, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "html.parser")

        # Find all faculty member cards/entries
        # Note: This selector may need adjustment based on actual HTML structure
        faculty_cards = soup.find_all("div", class_=re.compile(r"faculty|person|profile", re.I))

        if not faculty_cards:
            # Fallback: try different selectors
            faculty_cards = soup.find_all("article")

        logger.info(f"Found {len(faculty_cards)} potential faculty entries")

        for card in faculty_cards:
            try:
                # Extract name
                name_elem = card.find(["h2", "h3", "h4"], class_=re.compile(r"name|title", re.I))
                if not name_elem:
                    name_elem = card.find(["a"], class_=re.compile(r"name", re.I))

                if not name_elem:
                    continue

                name = name_elem.get_text(strip=True)

                # Extract title
                title_elem = card.find(class_=re.compile(r"title|position|role", re.I))
                title = title_elem.get_text(strip=True) if title_elem else None

                # Extract photo URL
                photo_elem = card.find("img")
                photo_url = None
                if photo_elem and photo_elem.get("src"):
                    photo_url = photo_elem["src"]
                    # Make absolute URL if relative
                    if photo_url.startswith("/"):
                        photo_url = f"https://engineering.nyu.edu{photo_url}"

                # Extract profile URL
                profile_elem = card.find("a", href=True)
                profile_url = None
                if profile_elem:
                    profile_url = profile_elem["href"]
                    if profile_url.startswith("/"):
                        profile_url = f"https://engineering.nyu.edu{profile_url}"

                # Extract research interests (if available)
                research_elem = card.find(class_=re.compile(r"research|interest|expertise", re.I))
                research_interests = research_elem.get_text(strip=True) if research_elem else None

                faculty_data = {
                    "name": name,
                    "title": title,
                    "photo_url": photo_url,
                    "profile_url": profile_url,
                    "research_interests": research_interests,
                }

                faculty_list.append(faculty_data)
                logger.debug(f"Scraped faculty: {name}")

            except Exception as e:
                logger.warning(f"Error parsing faculty card: {e}")
                continue

        logger.info(f"Successfully scraped {len(faculty_list)} faculty members")

    except Exception as e:
        logger.error(f"Failed to scrape faculty directory: {e}")

    return faculty_list


def match_instructor_name(
    section_instructor: str, faculty_list: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Match a section instructor name to a faculty member using fuzzy matching.

    Args:
        section_instructor: Instructor name from course section
        faculty_list: List of faculty data dictionaries

    Returns:
        Matched faculty data or None if no good match found
    """
    if not section_instructor or section_instructor.lower() in ["staff", "tba", "tbd"]:
        return None

    normalized_section = normalize_name(section_instructor)
    best_match = None
    best_score = 0

    for faculty in faculty_list:
        normalized_faculty = normalize_name(faculty["name"])

        # Try different matching strategies
        scores = [
            fuzz.ratio(normalized_section, normalized_faculty),
            fuzz.partial_ratio(normalized_section, normalized_faculty),
            fuzz.token_sort_ratio(normalized_section, normalized_faculty),
        ]

        max_score = max(scores)

        if max_score > best_score:
            best_score = max_score
            best_match = faculty

    if best_score >= FUZZY_MATCH_THRESHOLD and best_match:
        logger.info(
            f"Matched '{section_instructor}' to '{best_match['name']}' (score: {best_score})"
        )
        return best_match
    else:
        logger.debug(f"No good match for '{section_instructor}' (best score: {best_score})")
        return None


def update_instructor_database(db: Session) -> int:
    """Scrape faculty directory and update the instructor database.

    Args:
        db: Database session

    Returns:
        Number of instructors added/updated
    """
    faculty_list = scrape_faculty_directory()

    if not faculty_list:
        logger.warning("No faculty data scraped, skipping database update")
        return 0

    count = 0

    for faculty_data in faculty_list:
        try:
            # Check if instructor already exists
            existing = (
                db.query(DBInstructor).filter(DBInstructor.name == faculty_data["name"]).first()
            )

            # Download photo if URL provided
            photo_local_path = None
            if faculty_data.get("photo_url"):
                photo_local_path = download_instructor_photo(
                    faculty_data["photo_url"], faculty_data["name"]
                )

            if existing:
                # Update existing instructor
                existing.title = faculty_data.get("title")
                existing.photo_url = faculty_data.get("photo_url")
                if photo_local_path:
                    existing.photo_local_path = photo_local_path
                existing.profile_url = faculty_data.get("profile_url")
                existing.research_interests = faculty_data.get("research_interests")
                logger.info(f"Updated instructor: {faculty_data['name']}")
            else:
                # Create new instructor
                new_instructor = DBInstructor(
                    name=faculty_data["name"],
                    title=faculty_data.get("title"),
                    photo_url=faculty_data.get("photo_url"),
                    photo_local_path=photo_local_path,
                    profile_url=faculty_data.get("profile_url"),
                    research_interests=faculty_data.get("research_interests"),
                )
                db.add(new_instructor)
                logger.info(f"Added new instructor: {faculty_data['name']}")

            count += 1

        except Exception as e:
            logger.error(f"Error updating instructor {faculty_data.get('name')}: {e}")
            continue

    db.commit()
    logger.info(f"Database update complete: {count} instructors processed")

    return count
