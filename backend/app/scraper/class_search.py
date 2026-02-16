import json
import logging

import requests

logger = logging.getLogger(__name__)


class NYU_ClassSearch_Scraper:
    """Scraper for NYU Class Search API."""

    def __init__(self):
        """Initialize scraper."""
        self.search_url = "https://bulletins.nyu.edu/class-search/api/?page=fose&route=search"
        self.base_url = "https://bulletins.nyu.edu/class-search/"
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                "Content-Type": "application/json",
            }
        )

    def clean_html(self, raw_html: str) -> str:
        """Strips HTML tags and cleans up whitespace."""
        if not raw_html:
            return ""
        import html
        import re

        from bs4 import BeautifulSoup

        # Unescape HTML entities first (e.g. &nbsp; -> space, &amp; -> &)
        cleaned = html.unescape(raw_html)

        soup = BeautifulSoup(cleaned, "lxml")
        # Replace common tags with spaces to avoid merging words
        for br in soup.find_all("br"):
            br.replace_with(" ")
        for p in soup.find_all("p"):
            p.append(" ")

        text = soup.get_text(separator=" ")

        # Specific fixes for user-reported issues:
        # 1. "Prerequisite:CS-UY" -> "Prerequisite: CS-UY"
        text = re.sub(r"(Prerequisites?|Requirements?):(\S)", r"\1: \2", text, flags=re.IGNORECASE)

        # 2. "4513or" -> "4513 or" (avoiding 1st, 2nd, 3rd)
        # Look for number followed immediately by specific conjunctions or "CS"
        text = re.sub(r"(\d)(or|and)\b", r"\1 \2", text)

        # Collapse multiple spaces into one and strip leading/trailing
        return re.sub(r"\s+", " ", text).strip()

    def get_all_subjects(self) -> list[str]:
        """Fetches all available subject codes without filtering by school."""
        try:
            response = self.session.get(self.base_url, timeout=10)
            response.raise_for_status()
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(response.text, "lxml")
            options = soup.select("select#crit-subject option")
            subjects = []
            for opt in options:
                val = opt.get("value")
                if isinstance(val, str) and val:
                    subjects.append(val)
            return sorted(list(set(subjects)))
        except Exception as e:
            logger.error(f"Failed to fetch all subjects: {e}")
            return []

    def get_semesters(self) -> list[dict]:
        """Scrapes available semesters from the class search page."""
        try:
            response = self.session.get(self.base_url, timeout=10)
            response.raise_for_status()

            # Simple text parsing for semesters since it's embedded in JS/HTML
            import re

            match = re.search(r"srcDBs:\s*(\[.*?\])", response.text)
            if match:
                return json.loads(match.group(1))
            return []
        except Exception as e:
            logger.error(f"Failed to fetch semesters: {e}")
            return []

    def get_subjects(self, school: str = "UA,NA") -> list[str]:
        """Scrapes subject codes for a given school."""
        try:
            response = self.session.get(self.base_url, timeout=10)
            response.raise_for_status()

            from bs4 import BeautifulSoup

            soup = BeautifulSoup(response.text, "html.parser")
            # Subjects are usually in a select with id 'crit-subject'
            options = soup.select("select#crit-subject option")
            subjects: list[str] = []
            school_codes = [s.strip() for s in school.split(",")]
            for opt in options:
                val = opt.get("value")
                if isinstance(val, str) and val:
                    # Check if any school code is in the value (e.g. "UA" in "CSCI-UA")
                    if any(code in val for code in school_codes):
                        subjects.append(val)
            return list(set(subjects))
        except Exception as e:
            logger.error(f"Failed to fetch subjects: {e}")
            return []

    def scrape_sections(self, srcdb: str, subject: str | None = None) -> list[dict]:
        """Scrapes sections for a given semester and optionally a subject."""
        payload: dict = {"other": {"srcdb": srcdb}, "criteria": []}
        if subject:
            payload["criteria"].append({"field": "subject", "value": subject})
        else:
            # Default to CAS if no subject
            payload["criteria"].append({"field": "school", "value": "UA,NA"})

        try:
            logger.info(f"Searching sections for srcdb={srcdb}, subject={subject}...")
            response = self.session.post(self.search_url, json=payload, timeout=60)
            response.raise_for_status()
            data = response.json()

            results = data.get("results", [])
            logger.info(f"Found {len(results)} sections.")
            return results
        except Exception as e:
            logger.error(f"Failed to scrape sections: {e}")
            return []

    def get_section_details(self, srcdb: str, code: str, crn: str) -> dict:
        """Fetches detailed information for a specific section."""
        url = "https://bulletins.nyu.edu/class-search/api/?page=fose&route=details"
        payload = {"group": f"code:{code}", "key": f"crn:{crn}", "srcdb": srcdb}
        try:
            response = self.session.post(url, json=payload, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to fetch details for {code} ({crn}): {e}")
            return {}
