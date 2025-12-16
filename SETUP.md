# Roblox Analytics System - Setup Guide

## Quick Start (Test Without Google Sheets)

Run the system immediately to test data collection:

```bash
python main.py --once --no-sheets
```

This will fetch live Roblox front-page data and display sample results without requiring Google Sheets setup.

---

## How It Works

The system uses a **two-tier data fetching approach**:

1. **Primary: Live Roblox API** - Fetches real-time front-page data from Roblox's explore API
   - Top Playing Now (games sorted by concurrent players)
   - Top Trending (rapidly growing games)
   - Up-and-Coming (new popular games)

2. **Fallback: Curated List** - If the live API is unavailable, uses a configurable list of popular games

---

## Full Setup with Google Sheets

### Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Create Project" or select an existing project
3. Note your Project ID

### Step 2: Enable Required APIs

1. In your project, go to **APIs & Services** > **Library**
2. Search for and enable:
   - **Google Sheets API**
   - **Google Drive API**

### Step 3: Create a Service Account

1. Go to **APIs & Services** > **Credentials**
2. Click **Create Credentials** > **Service Account**
3. Fill in:
   - Name: `roblox-analytics-bot`
   - Description: `Service account for Roblox data automation`
4. Click **Create and Continue**
5. Skip the optional role assignment
6. Click **Done**

### Step 4: Generate Service Account Key

1. Click on the service account you just created
2. Go to the **Keys** tab
3. Click **Add Key** > **Create new key**
4. Select **JSON** format
5. Click **Create** - a JSON file will download

### Step 5: Configure Credentials in Replit

**Option A: Environment Variable (Recommended)**

1. In Replit, go to **Secrets** (lock icon in sidebar)
2. Add a new secret:
   - Key: `GOOGLE_CREDENTIALS_JSON`
   - Value: Paste the entire contents of the downloaded JSON file

**Option B: Credentials File**

1. Upload `credentials.json` to the project root
2. Make sure it's in `.gitignore` (it already is)

### Step 6: Create and Share Google Sheet

1. Create a new Google Sheet (or note an existing one's name)
2. Copy the service account email from the JSON file (looks like `name@project.iam.gserviceaccount.com`)
3. Share your Google Sheet with this email address (give it **Editor** access)

### Step 7: Configure Sheet Name

Add to Replit Secrets or `.env`:
```
GOOGLE_SHEET_NAME=Roblox Analytics
```

---

## Running the System

### Single Run (Test)
```bash
python main.py --once
```

### Continuous Scheduled Mode
```bash
python main.py --interval 30
```
This runs every 30 minutes. Change the number for different intervals.

### Debug Mode
```bash
python main.py --once --debug
```

---

## Command Line Options

| Option | Description |
|--------|-------------|
| `--once` | Run once and exit (no scheduling) |
| `--interval N` | Update every N minutes (default: 30) |
| `--no-sheets` | Run without Google Sheets |
| `--debug` | Enable verbose logging |

---

## Data Categories

The system fetches games from these live Roblox front-page categories:

| Category | Description |
|----------|-------------|
| Top Playing Now | Games sorted by current concurrent players |
| Top Trending | Games with rapidly growing player counts |
| Up-and-Coming | New games gaining popularity |

---

## Google Sheet Structure

The system creates/updates a sheet with these columns:

| Column | Description |
|--------|-------------|
| Experience ID | Unique Roblox universe ID |
| Experience Name | Game title |
| Category | Top Playing Now, Top Trending, Up-and-Coming |
| Live Player Count | Current active players |
| Total Visits | All-time visits |
| Favorites Count | Number of favorites |
| Like Percentage | Upvote ratio (0-100%) |
| Up Votes | Number of likes |
| Down Votes | Number of dislikes |
| Creation Date | When the game was created |
| Last Updated | When data was last refreshed |

---

## Deployment Options

### Option 1: Replit Always-On (Recommended)
1. Enable "Always On" in Replit
2. Run `python main.py --interval 30`

### Option 2: Cron Job (Local/VPS)
Add to crontab:
```bash
# Run every 30 minutes
*/30 * * * * cd /path/to/project && python main.py --once
```

### Option 3: Cloud Scheduler (GCP)
Use Cloud Scheduler with Cloud Functions to trigger the script.

---

## Extending the System

### Adding New Categories

Edit `src/roblox_fetcher.py` and add to the `CATEGORY_SORTS` dictionary:

```python
CATEGORY_SORTS = {
    "Top Playing Now": "top-playing-now",
    "Top Trending": "top-trending",
    "Up-and-Coming": "up-and-coming",
    "Your New Category": "sort-id-from-api",  # Add new category
}
```

Available sort IDs from Roblox API:
- `top-playing-now`
- `top-trending`
- `up-and-coming`
- `top-revisited`
- `fun-with-friends`

### Adding New Data Fields

1. Update `SHEET_HEADERS` in `src/config.py`
2. Update `process_experience()` in `src/data_processor.py`
3. Update `to_sheet_row()` in `src/data_processor.py`

### Custom Game List (Fallback)

Create a `games_list.json` file with your own place IDs:

```json
{
  "place_ids": [2753915549, 2474168535, 920587237]
}
```

Or as a simple array:

```json
[2753915549, 2474168535, 920587237]
```

---

## Troubleshooting

### "Google credentials not found"
- Ensure `GOOGLE_CREDENTIALS_JSON` secret is set correctly
- Check that the JSON is valid (no extra spaces or line breaks)

### "Spreadsheet not found"
- Verify the sheet name in `GOOGLE_SHEET_NAME` matches exactly
- Make sure you've shared the sheet with the service account email

### "No games fetched"
- Roblox API may be temporarily unavailable
- The system will automatically fall back to the curated game list
- Check your internet connection
- Try running with `--debug` for more details

### "Using fallback game list"
- This message means the live Roblox API was unavailable
- Data is still collected from a curated list of popular games
- Categories are sorted by live player count data

### Rate Limiting
The system includes automatic retry logic with exponential backoff. If you see rate limit errors, increase `UPDATE_INTERVAL_MINUTES`.
