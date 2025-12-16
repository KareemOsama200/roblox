import os
from dotenv import load_dotenv

load_dotenv()

ROBLOX_CHARTS_URL = "https://www.roblox.com/charts"
ROBLOX_GAMES_API = "https://games.roblox.com/v1/games"
ROBLOX_DISCOVER_API = "https://apis.roblox.com/explore-api/v1/get-sorts"
ROBLOX_OMNI_API = "https://apis.roblox.com/discovery-api/omni-recommendation"

GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
GOOGLE_SHEET_NAME = os.getenv("GOOGLE_SHEET_NAME", "Roblox Analytics")
GOOGLE_WORKSHEET_NAME = os.getenv("GOOGLE_WORKSHEET_NAME", "Experience Data")

UPDATE_INTERVAL_MINUTES = int(os.getenv("UPDATE_INTERVAL_MINUTES", "30"))

MAX_EXPERIENCES_PER_CATEGORY = int(os.getenv("MAX_EXPERIENCES_PER_CATEGORY", "50"))

REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
RETRY_DELAY = 5

SHEET_HEADERS = [
    "Experience ID",
    "Experience Name",
    "Category",
    "Live Player Count",
    "Total Visits",
    "Favorites Count",
    "Like Percentage",
    "Up Votes",
    "Down Votes",
    "Creation Date",
    "Last Updated"
]

LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = "roblox_scraper.log"
