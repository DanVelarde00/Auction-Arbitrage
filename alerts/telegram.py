"""
Telegram alert sender.
Get a bot token from @BotFather and your chat ID from @userinfobot.
"""

import logging
import requests
from datetime import datetime, timezone
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

log = logging.getLogger(__name__)


def send_alert(listing: dict) -> bool:
    """Send a deal alert. listing is the dict passed to db.save_listing."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log.warning("Telegram not configured — skipping alert")
        return False

    text = _format(listing)
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }

    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        log.info(f"Telegram alert sent: {listing['title'][:60]}")
        return True
    except Exception as e:
        log.error(f"Telegram send failed: {e}")
        return False


def send_message(text: str) -> bool:
    """Send a raw message (for status pings, errors, etc.)."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(url, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML",
        }, timeout=10)
        resp.raise_for_status()
        return True
    except Exception:
        return False


def _format(listing: dict) -> str:
    bid = listing.get("current_bid", 0)
    est = listing.get("est_value", 0)
    ratio = listing.get("ratio", 0)
    title = listing.get("title", "Unknown")
    site = listing.get("site", "")
    location = listing.get("location", "Unknown")
    url = listing.get("url", "")
    ends_at = listing.get("ends_at", "")

    time_left = ""
    if ends_at:
        try:
            end_dt = datetime.fromisoformat(str(ends_at))
            if end_dt.tzinfo is None:
                end_dt = end_dt.replace(tzinfo=timezone.utc)
            delta = end_dt - datetime.now(timezone.utc)
            total_secs = int(delta.total_seconds())
            if total_secs > 0:
                h, rem = divmod(total_secs, 3600)
                m = rem // 60
                time_left = f"{h}h {m}m"
            else:
                time_left = "ended"
        except Exception:
            time_left = str(ends_at)

    lines = [
        f"🔨 <b>AUCTION ALERT</b>",
        f"<b>{title}</b>",
        f"📍 {site} | {location}",
        f"💰 Bid: <b>${bid:,.0f}</b>  |  Est. Parts: <b>${est:,.0f}</b>  |  Ratio: <b>{ratio:.1f}x</b>",
    ]
    if time_left:
        lines.append(f"⏱ Ends: {time_left}")
    if url:
        lines.append(f"🔗 <a href=\"{url}\">{url}</a>")

    return "\n".join(lines)
