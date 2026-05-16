"""
GovDeals scraper — uses their public search API (JSON endpoint).
No auth required. Rate-limit politely.
"""

import logging
import time
import requests
from datetime import datetime
from scrapers.base import BaseScraper, Listing

log = logging.getLogger(__name__)

SEARCH_URL = "https://www.govdeals.com/api/search/listings"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; AuctionArbitrageBot/1.0)",
    "Accept": "application/json",
}

# GovDeals category IDs for IT/electronics
IT_CATEGORIES = ["1"]  # Computers & Electronics


class GovDealsScraper(BaseScraper):
    name = "GovDeals"

    def fetch_listings(self, keywords: list[str]) -> list[Listing]:
        results = []
        seen_ids = set()

        for keyword in keywords:
            try:
                listings = self._search(keyword)
                for item in listings:
                    lid = str(item.get("auctionId") or item.get("id", ""))
                    if not lid or lid in seen_ids:
                        continue
                    seen_ids.add(lid)
                    listing = self._parse(item)
                    if listing:
                        results.append(listing)
                time.sleep(1.5)  # polite delay between keyword searches
            except Exception as e:
                log.error(f"GovDeals keyword '{keyword}' failed: {e}")

        return results

    def _search(self, keyword: str) -> list[dict]:
        params = {
            "searchString": keyword,
            "category": ",".join(IT_CATEGORIES),
            "pageSize": 50,
            "pageNumber": 1,
            "sortBy": "endDateAsc",
            "auctionStatus": "open",
        }
        resp = requests.get(SEARCH_URL, params=params, headers=HEADERS, timeout=15)

        # Fallback: if JSON API path doesn't work, try alternate endpoint
        if resp.status_code != 200:
            return self._search_html_api(keyword)

        data = resp.json()
        return data.get("listings", data.get("results", data if isinstance(data, list) else []))

    def _search_html_api(self, keyword: str) -> list[dict]:
        """Alternate: GovDeals public search endpoint (older format)."""
        url = "https://www.govdeals.com/index.cfm"
        params = {
            "fa": "Main.AdvSearchResultsNew",
            "searchPg": "General",
            "kWord": keyword,
            "sortBy": "ad",         # auction end date ascending
            "recount": "0",
            "pageNbr": "1",
            "Category": "1",        # Computers & Electronics
        }
        resp = requests.get(url, params=params, headers={
            **HEADERS, "Accept": "text/html,application/xhtml+xml"
        }, timeout=15)
        resp.raise_for_status()
        return self._parse_html(resp.text)

    def _parse_html(self, html: str) -> list[dict]:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        items = []

        for card in soup.select(".listing-card, .srp-listing, [data-auction-id]"):
            try:
                aid = card.get("data-auction-id") or card.get("data-id", "")
                title_el = card.select_one(".listing-title, h3, h2")
                title = title_el.get_text(strip=True) if title_el else ""
                bid_el = card.select_one(".current-bid, .bid-amount, .price")
                bid_raw = bid_el.get_text(strip=True) if bid_el else "0"
                end_el = card.select_one(".auction-end, .end-date, time")
                end_raw = end_el.get("datetime") or end_el.get_text(strip=True) if end_el else ""
                loc_el = card.select_one(".location, .city-state")
                location = loc_el.get_text(strip=True) if loc_el else ""
                link_el = card.select_one("a[href]")
                href = link_el["href"] if link_el else ""
                url = href if href.startswith("http") else f"https://www.govdeals.com{href}"

                items.append({
                    "auctionId": aid,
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
            lid = str(item.get("auctionId") or item.get("id", ""))
            title = item.get("title") or item.get("name") or item.get("auctionTitle", "")
            bid_raw = str(item.get("currentBid") or item.get("currentAmount") or item.get("bid", "0"))
            bid = self._safe_price(bid_raw)
            location = item.get("location") or item.get("cityState") or item.get("city", "")
            end_raw = item.get("endDate") or item.get("closeDate") or item.get("auctionEndDate", "")
            url = item.get("url") or item.get("listingUrl") or ""
            if not url and lid:
                url = f"https://www.govdeals.com/index.cfm?fa=Main.Item&itemid={lid}"

            ends_at = None
            for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%m/%d/%Y %I:%M %p"):
                try:
                    ends_at = datetime.strptime(end_raw[:19], fmt)
                    break
                except Exception:
                    continue

            if not lid or not title:
                return None

            return Listing(
                id=f"govdeals-{lid}",
                site="GovDeals",
                title=title,
                url=url,
                current_bid=bid,
                location=str(location),
                ends_at=ends_at,
            )
        except Exception as e:
            log.debug(f"GovDeals parse error: {e} — item={item}")
            return None
