"""
PublicSurplus scraper — uses their search endpoint.
IT/Computer equipment is category 24.
"""

import logging
import time
import requests
from datetime import datetime
from bs4 import BeautifulSoup
from scrapers.base import BaseScraper, Listing

log = logging.getLogger(__name__)

BASE_URL = "https://www.publicsurplus.com"
SEARCH_URL = f"{BASE_URL}/sms/browse/cataucs"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; AuctionArbitrageBot/1.0)",
    "Accept": "text/html,application/xhtml+xml",
}

# Category IDs: 24 = Computers/Electronics, 21 = Office Equipment
IT_CATEGORY_IDS = ["24", "21"]


class PublicSurplusScraper(BaseScraper):
    name = "PublicSurplus"

    def fetch_listings(self, keywords: list[str]) -> list[Listing]:
        results = []
        seen_ids = set()

        for cat_id in IT_CATEGORY_IDS:
            try:
                items = self._fetch_category(cat_id)
                for item in items:
                    lid = item.get("id", "")
                    if not lid or lid in seen_ids:
                        continue
                    # Filter by keywords (title match)
                    title_lower = item.get("title", "").lower()
                    if not any(kw.lower() in title_lower for kw in keywords):
                        continue
                    seen_ids.add(lid)
                    listing = self._parse(item)
                    if listing:
                        results.append(listing)
                time.sleep(1.5)
            except Exception as e:
                log.error(f"PublicSurplus category {cat_id} failed: {e}")

        return results

    def _fetch_category(self, cat_id: str) -> list[dict]:
        params = {
            "catid": cat_id,
            "sortField": "auctionend",
            "sortDir": "ASC",
            "status": "open",
        }
        resp = requests.get(SEARCH_URL, params=params, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        return self._parse_html(resp.text)

    def _parse_html(self, html: str) -> list[dict]:
        soup = BeautifulSoup(html, "html.parser")
        items = []

        for row in soup.select("table.tblAuctions tr, .auc-listing-row, [data-auc-id]"):
            try:
                # Try data attribute first
                aid = row.get("data-auc-id") or row.get("data-id", "")

                cells = row.select("td")
                if len(cells) < 3 and not aid:
                    continue

                link_el = row.select_one("a[href*='/sms/auction/']")
                if not link_el:
                    continue

                href = link_el["href"]
                url = href if href.startswith("http") else f"{BASE_URL}{href}"

                # Extract auction ID from URL if not in data attr
                if not aid and "/sms/auction/" in href:
                    aid = href.split("/sms/auction/")[-1].split("/")[0]

                title = link_el.get_text(strip=True)

                bid_el = row.select_one(".bid, .currentBid, td:nth-child(3)")
                bid_raw = bid_el.get_text(strip=True) if bid_el else "0"

                end_el = row.select_one(".auctionEnd, .endDate, td:nth-child(4), time")
                end_raw = end_el.get("datetime") or end_el.get_text(strip=True) if end_el else ""

                loc_el = row.select_one(".location, .city, td:nth-child(5)")
                location = loc_el.get_text(strip=True) if loc_el else ""

                if aid and title:
                    items.append({
                        "id": str(aid),
                        "title": title,
                        "currentBid": bid_raw,
                        "endDate": end_raw,
                        "location": location,
                        "url": url,
                    })
            except Exception:
                continue

        return items

    def _parse(self, item: dict) -> Listing | None:
        try:
            lid = item.get("id", "")
            title = item.get("title", "")
            bid = self._safe_price(str(item.get("currentBid", "0")))
            location = item.get("location", "")
            end_raw = item.get("endDate", "")
            url = item.get("url", "")

            ends_at = None
            for fmt in ("%m/%d/%Y %I:%M %p", "%Y-%m-%dT%H:%M:%S", "%m/%d/%Y"):
                try:
                    ends_at = datetime.strptime(end_raw.strip()[:16], fmt[:len(end_raw.strip()[:16])])
                    break
                except Exception:
                    continue

            if not lid or not title:
                return None

            return Listing(
                id=f"ps-{lid}",
                site="PublicSurplus",
                title=title,
                url=url,
                current_bid=bid,
                location=location,
                ends_at=ends_at,
            )
        except Exception as e:
            log.debug(f"PublicSurplus parse error: {e}")
            return None
