"""
Auction Arbitrage — main orchestrator.
Run: python main.py
Scrapes GovDeals + PublicSurplus on a schedule, prices via eBay, alerts via Telegram.
"""

import logging
import time
import schedule
from datetime import datetime

import config
from db.models import init_db, is_seen, save_listing
from scrapers.govdeals import GovDealsScraper
from scrapers.publicsurplus import PublicSurplusScraper
from pricing.ebay import estimate_value
from alerts.telegram import send_alert, send_message

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(config.LOG_PATH),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

SCRAPERS = [GovDealsScraper(), PublicSurplusScraper()]


def run_cycle():
    log.info("=== Starting scrape cycle ===")
    found = 0
    alerted = 0

    for scraper in SCRAPERS:
        try:
            listings = scraper.fetch_listings(config.SEARCH_KEYWORDS)
            log.info(f"{scraper.name}: {len(listings)} listings fetched")

            for listing in listings:
                if is_seen(listing.id):
                    continue

                # Filter by bid range
                if listing.current_bid < config.MIN_BID or listing.current_bid > config.MAX_BID:
                    save_listing(_to_db(listing, est_value=0, ratio=0, alerted=0))
                    continue

                # Geo filter
                if config.ALLOWED_STATES:
                    loc_upper = listing.location.upper()
                    if not any(state in loc_upper for state in config.ALLOWED_STATES):
                        save_listing(_to_db(listing, est_value=0, ratio=0, alerted=0))
                        continue

                # Price it
                est_value = estimate_value(listing.title)
                ratio = (est_value / listing.current_bid) if listing.current_bid > 0 else 0

                found += 1
                do_alert = ratio >= config.MIN_RATIO and est_value > 0

                record = _to_db(listing, est_value=est_value, ratio=ratio, alerted=int(do_alert))
                save_listing(record)

                if do_alert:
                    send_alert(record)
                    alerted += 1
                    log.info(f"ALERT: {listing.title[:60]} | bid=${listing.current_bid} est=${est_value:.0f} ratio={ratio:.1f}x")

        except Exception as e:
            log.error(f"{scraper.name} cycle error: {e}", exc_info=True)

    log.info(f"=== Cycle done: {found} new listings, {alerted} alerts sent ===")


def _to_db(listing, est_value: float, ratio: float, alerted: int) -> dict:
    return {
        "id": listing.id,
        "site": listing.site,
        "title": listing.title,
        "url": listing.url,
        "current_bid": listing.current_bid,
        "est_value": est_value,
        "ratio": ratio,
        "location": listing.location,
        "ends_at": listing.ends_at.isoformat() if listing.ends_at else None,
        "alerted": alerted,
    }


def main():
    init_db()
    log.info(f"Auction Arbitrage starting — interval={config.SCRAPE_INTERVAL_MINUTES}m, min_ratio={config.MIN_RATIO}x")
    send_message(f"🚀 Auction Arbitrage online. Scraping every {config.SCRAPE_INTERVAL_MINUTES} min. Threshold: {config.MIN_RATIO}x")

    # Run immediately, then on schedule
    run_cycle()

    schedule.every(config.SCRAPE_INTERVAL_MINUTES).minutes.do(run_cycle)

    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
