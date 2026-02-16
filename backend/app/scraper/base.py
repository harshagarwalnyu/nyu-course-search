from abc import ABC, abstractmethod
from collections.abc import Iterable

from app.models import Course


class Scraper(ABC):
    """Abstract base class for all scrapers."""

    @abstractmethod
    def scrape(self) -> Iterable[Course]:
        """Scrapes the source and returns an iterable of Course objects."""
        pass
