import os
from dotenv import load_dotenv

load_dotenv()

# --- Telegram ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# --- eBay ---
EBAY_APP_ID = os.getenv("EBAY_APP_ID")

# --- Thresholds ---
MIN_RATIO = float(os.getenv("MIN_RATIO", "2.0"))   # parts value / current bid
MAX_BID = float(os.getenv("MAX_BID", "500"))        # ignore listings above this bid price
MIN_BID = float(os.getenv("MIN_BID", "1"))          # ignore $0 listings

# --- Geo ---
# Comma-separated state abbreviations to include. Empty = all.
ALLOWED_STATES = [s.strip().upper() for s in os.getenv("ALLOWED_STATES", "").split(",") if s.strip()]

# --- Scheduling ---
SCRAPE_INTERVAL_MINUTES = int(os.getenv("SCRAPE_INTERVAL_MINUTES", "30"))

# --- IT Hardware keywords to search ---
SEARCH_KEYWORDS = [
    "server",
    "workstation",
    "networking",
    "switch",
    "router",
    "firewall",
    "NAS",
    "storage array",
    "GPU",
    "graphics card",
    "rack",
    "UPS",
    "laptop",
    "desktop",
    "computer",
]

# --- DB ---
DB_PATH = os.getenv("DB_PATH", "active/arbitrage.db")
LOG_PATH = os.getenv("LOG_PATH", "active/logs/scraper.log")
