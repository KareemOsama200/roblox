# Roblox Analytics Automation System

## Overview
A production-ready Python automation system that fetches live Roblox front-page experience data from official APIs and automatically updates Google Sheets on a configurable schedule.

## Project Structure
```
├── main.py                 # Main entry point
├── src/
│   ├── __init__.py
│   ├── config.py          # Central configuration
│   ├── roblox_fetcher.py  # Roblox API integration (two-tier: live + fallback)
│   ├── data_processor.py  # Data processing and formatting
│   ├── sheets_handler.py  # Google Sheets integration
│   ├── scheduler.py       # Time-based scheduling
│   └── logger_setup.py    # Logging configuration
├── .env.example           # Environment variable template
├── SETUP.md               # Detailed setup instructions
└── games_list.json        # Optional: Custom game list for fallback
```

## Running the System

### Quick Start (No Google Sheets)
```bash
python main.py --once --no-sheets
```

### With Google Sheets
1. Set up Google Cloud service account
2. Add credentials as `GOOGLE_CREDENTIALS_JSON` secret
3. Run: `python main.py --once`

### Scheduled Mode
```bash
python main.py --interval 30
```

## Data Sources

The system uses a two-tier approach:

1. **Primary: Live Roblox Explore API**
   - Fetches real-time front-page categories
   - Categories: Top Playing Now, Top Trending, Up-and-Coming

2. **Fallback: Curated Game List**
   - Used when live API is unavailable
   - Configurable via `games_list.json`

## Data Collected
- Experience ID and Name
- Category (from live front-page)
- Live Player Count
- Total Visits
- Favorites Count
- Like/Dislike Ratio
- Creation Date
- Last Updated Timestamp

## Configuration
All settings are in `src/config.py` and can be overridden via environment variables.

## Dependencies
- requests: HTTP client for Roblox APIs
- gspread: Google Sheets API client
- google-auth: Google authentication
- schedule: Time-based job scheduling
- tenacity: Retry logic
- python-dotenv: Environment variable management

## Recent Changes
- 2024-12: Implemented live Roblox Explore API integration
- 2024-12: Added two-tier fetching (live API + fallback)
- 2024-12: Dynamic categories from Roblox front page
