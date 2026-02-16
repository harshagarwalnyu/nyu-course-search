import logging
import re
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup

from app.models import Course
from app.scraper.base import Scraper

logger = logging.getLogger(__name__)


class NYU_Bulletin_Scraper(Scraper):
    """Scraper for NYU Bulletins."""

    def __init__(self, url: str):
        """Initialize with bulletin URL."""
        self.url = url
        self.credits_pattern = re.compile(r"(\d+(?:\.\d+)?)", re.IGNORECASE)
        self.base_domain = "https://bulletins.nyu.edu"

    def scrape(self) -> Iterable[Course]:
        """Scrape courses from the bulletin."""
        yield from self._scrape_url(self.url, is_root=True)

    def _scrape_url(self, url: str, is_root: bool = False) -> Iterable[Course]:
        logger.info(f"Scraping {url}...")
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, "html.parser")

            # Check if this is a directory page (Course Inventory A-Z)
            sitemap = soup.select_one("div.sitemap, div.az_sitemap")
            if sitemap and is_root:
                logger.info("Directory page detected. Starting parallel discovery...")
                dept_links = sitemap.select('a[href*="/courses/"]')
                visited = set()
                urls_to_scrape = []

                for link in dept_links:
                    href = link.get("href")
                    if not isinstance(href, str) or not href:
                        continue
                    # Skip anchor links on the same page
                    if href.startswith("#"):
                        continue

                    if not href.startswith("http"):
                        href = self.base_domain + href

                    if href not in visited and "/courses/" in href:
                        visited.add(href)
                        urls_to_scrape.append(href)

                print(f"Discovered {len(urls_to_scrape)} department pages to scrape.")

                # Parallel execution
                with ThreadPoolExecutor(max_workers=10) as executor:
                    future_to_url = {
                        executor.submit(self._fetch_courses_from_url, url): url
                        for url in urls_to_scrape
                    }
                    for future in as_completed(future_to_url):
                        try:
                            yield from future.result()
                        except Exception as e:
                            logger.error(f"Parallel scrape failed for a department: {e}")
                return

            # Otherwise, parse courses on this page
            yield from self._parse_course_blocks(soup, url)

        except Exception as e:
            logger.error(f"Scraping failed for {url}: {e}")

    def _fetch_courses_from_url(self, url: str) -> list[Course]:
        """Helper for parallel scraping to return a list instead of yielding."""
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")
            return list(self._parse_course_blocks(soup, url))
        except Exception as e:
            logger.error(f"Failed to fetch {url}: {e}")
            return []

    def _parse_course_blocks(self, soup: BeautifulSoup, url: str) -> Iterable[Course]:
        course_blocks = soup.select("div.courseblock")
        count = 0
        for block in course_blocks:
            try:
                code_elem = block.select_one("span.detail-code")
                title_elem = block.select_one("span.detail-title")
                hours_elem = block.select_one("span.detail-hours_html")
                desc_elem = block.select_one("div.courseblockextra")

                if not code_elem or not title_elem:
                    continue

                import html
                import re

                # Clean ID: unescape, replace nbsp, collapse spaces
                raw_id = code_elem.get_text(strip=True)
                course_id = html.unescape(raw_id).replace("\xa0", " ")
                course_id = re.sub(r"\s+", " ", course_id).strip()

                # Clean Title
                raw_title = title_elem.get_text(strip=True)
                title = html.unescape(raw_title).replace("\xa0", " ")
                title = re.sub(r"\s+", " ", title).strip()
                # Fix "Prerequisite:CS" in titles if it ever appears, or general spacing
                title = re.sub(
                    r"(Prerequisites?|Requirements?):(\S)", r"\1: \2", title, flags=re.IGNORECASE
                )

                credits = 0.0
                if hours_elem:
                    hours_text = hours_elem.get_text(strip=True)
                    match = self.credits_pattern.search(hours_text)
                    if match:
                        credits = float(match.group(1))

                description = ""
                prereqs = ""

                # FOSE CourseLeaf often has extra blocks for prerequisites
                prereq_elem = block.select_one(
                    "span.detail-prerequisites, span.detail-prerequisite"
                )
                if prereq_elem:
                    prereqs = (
                        prereq_elem.get_text(strip=True)
                        .replace("Prerequisites:", "")
                        .replace("Prerequisite:", "")
                        .strip()
                    )

                if desc_elem:
                    description = desc_elem.get_text(strip=True)
                    # If prereqs not found in span, try to find in text
                    if not prereqs and "Prerequisite" in description:
                        # Simple split or regex could work
                        parts = re.split(
                            r"Prerequisite[s]?\s*:",
                            description,
                            flags=re.IGNORECASE,
                        )
                        if len(parts) > 1:
                            prereqs = parts[1].strip()

                yield Course(
                    id=course_id,
                    title=title,
                    description=description or "No description available.",
                    credits=credits,
                    prerequisites=prereqs or None,
                )
                count += 1
            except Exception as e:
                logger.error(f"Error parsing block: {e}")
                continue
        logger.info(f"Successfully scraped {count} courses from {url}.")
