"""
eBay Finding API — queries completed/sold listings to estimate parts value.
Uses findCompletedItems with soldItemsOnly filter.
Free AppID from https://developer.ebay.com
"""

import logging
import re
import requests
from config import EBAY_APP_ID

log = logging.getLogger(__name__)

FINDING_API_URL = "https://svcs.ebay.com/services/search/FindingService/v1"

# Words to strip from titles before eBay search (lot numbers, gov jargon, etc.)
STRIP_WORDS = re.compile(
    r"\b(lot|#\d+|\d{4,}|county|city|state|gov|surplus|auction|used|as-is|untested|"
    r"for parts|not working|broken|lot#|asset|tag|property)\b",
    re.IGNORECASE,
)


def estimate_value(title: str, max_results: int = 10) -> float:
    """Return median sold price from eBay for a cleaned version of the title."""
    if not EBAY_APP_ID:
        log.warning("EBAY_APP_ID not set — skipping eBay pricing")
        return 0.0

    query = _clean_title(title)
    if not query:
        return 0.0

    try:
        prices = _fetch_sold_prices(query, max_results)
        if not prices:
            return 0.0
        prices.sort()
        mid = len(prices) // 2
        # Use median
        if len(prices) % 2 == 0:
            return (prices[mid - 1] + prices[mid]) / 2
        return prices[mid]
    except Exception as e:
        log.error(f"eBay pricing error for '{query}': {e}")
        return 0.0


def _clean_title(title: str) -> str:
    cleaned = STRIP_WORDS.sub("", title)
    # Collapse whitespace
    cleaned = " ".join(cleaned.split())
    # Keep only first ~5 meaningful words for a tight eBay search
    words = cleaned.split()[:6]
    return " ".join(words).strip()


def _fetch_sold_prices(query: str, max_results: int) -> list[float]:
    params = {
        "OPERATION-NAME": "findCompletedItems",
        "SERVICE-VERSION": "1.0.0",
        "SECURITY-APPNAME": EBAY_APP_ID,
        "RESPONSE-DATA-FORMAT": "JSON",
        "REST-PAYLOAD": "",
        "keywords": query,
        "itemFilter(0).name": "SoldItemsOnly",
        "itemFilter(0).value": "true",
        "itemFilter(1).name": "ListingType",
        "itemFilter(1).value": "Auction",
        "sortOrder": "EndTimeSoonest",
        "paginationInput.entriesPerPage": str(max_results),
    }

    resp = requests.get(FINDING_API_URL, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    try:
        items = (
            data["findCompletedItemsResponse"][0]
            ["searchResult"][0]
            ["item"]
        )
    except (KeyError, IndexError):
        return []

    prices = []
    for item in items:
        try:
            price = float(
                item["sellingStatus"][0]["currentPrice"][0]["__value__"]
            )
            prices.append(price)
        except Exception:
            continue

    return prices
