from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Listing:
    id: str
    site: str
    title: str
    url: str
    current_bid: float
    location: str
    ends_at: Optional[datetime] = None
    description: str = ""
    category: str = ""
    image_url: str = ""


class BaseScraper(ABC):
    name: str = "base"

    @abstractmethod
    def fetch_listings(self, keywords: list[str]) -> list[Listing]:
        """Return Listing objects for the given keyword list."""
        ...

    def _safe_price(self, raw: str) -> float:
        try:
            return float(raw.replace("$", "").replace(",", "").strip())
        except Exception:
            return 0.0
