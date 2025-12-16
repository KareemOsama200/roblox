#!/usr/bin/env python3
import argparse
import logging
import sys
from datetime import datetime

from src.logger_setup import setup_logging
from src.roblox_fetcher import RobloxFetcher
from src.data_processor import DataProcessor
from src.sheets_handler import SheetsHandler
from src.scheduler import Scheduler
from src.config import UPDATE_INTERVAL_MINUTES, GOOGLE_SHEET_NAME

logger = logging.getLogger(__name__)


class RobloxAnalytics:
    
    def __init__(self, use_sheets: bool = True):
        self.fetcher = RobloxFetcher()
        self.processor = DataProcessor()
        self.sheets_handler = SheetsHandler() if use_sheets else None
        self.use_sheets = use_sheets
        self._sheets_initialized = False
    
    def initialize_sheets(self) -> bool:
        if not self.use_sheets:
            return True
        
        if self._sheets_initialized:
            return True
        
        if self.sheets_handler and self.sheets_handler.open_or_create_spreadsheet():
            self._sheets_initialized = True
            url = self.sheets_handler.get_spreadsheet_url()
            logger.info(f"Google Sheet ready: {url}")
            return True
        else:
            logger.warning("Google Sheets not available. Running in data-only mode.")
            self.use_sheets = False
            return False
    
    def run_collection(self) -> dict:
        start_time = datetime.now()
        logger.info("=" * 50)
        logger.info("Starting Roblox data collection...")
        
        logger.info("Fetching games from all categories...")
        games_by_category = self.fetcher.fetch_all_categories()
        
        total_games = sum(len(games) for games in games_by_category.values())
        logger.info(f"Fetched {total_games} total games across {len(games_by_category)} categories")
        
        if total_games == 0:
            logger.warning("No games fetched. Check API connectivity.")
            return {"status": "no_data", "experiences": 0}
        
        logger.info("Enriching game data with details and votes...")
        enriched_data = self.fetcher.enrich_game_data(games_by_category)
        
        logger.info("Processing experience data...")
        experiences = self.processor.process_all_categories(enriched_data)
        rows = self.processor.to_sheet_rows(experiences)
        
        result = {
            "status": "success",
            "experiences": len(experiences),
            "categories": list(games_by_category.keys()),
            "using_fallback": self.fetcher.is_using_fallback(),
            "fallback_categories": self.fetcher.get_fallback_categories()
        }
        
        if self.fetcher.is_using_fallback():
            fallback_cats = self.fetcher.get_fallback_categories()
            if fallback_cats:
                logger.warning(f"Note: Categories using fallback data: {', '.join(fallback_cats)}")
        
        if self.use_sheets and self._sheets_initialized and self.sheets_handler:
            logger.info("Updating Google Sheet...")
            stats = self.sheets_handler.update_data(experiences, rows)
            result["sheets_stats"] = stats
        else:
            logger.info("Google Sheets not configured. Data collected but not exported.")
            self._print_sample_data(experiences[:5])
        
        elapsed = (datetime.now() - start_time).total_seconds()
        logger.info(f"Collection completed in {elapsed:.2f} seconds")
        logger.info(f"Processed {len(experiences)} unique experiences")
        logger.info("=" * 50)
        
        return result
    
    def _print_sample_data(self, experiences: list):
        logger.info("\nSample data collected:")
        logger.info("-" * 80)
        for exp in experiences:
            logger.info(
                f"  {exp['experience_name'][:30]:30} | "
                f"Players: {exp['live_player_count']:>10,} | "
                f"Visits: {exp['total_visits']:>15,} | "
                f"Category: {exp['category']}"
            )
        logger.info("-" * 80)


def main():
    parser = argparse.ArgumentParser(
        description="Roblox Front-Page Experience Analytics"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run once and exit (no scheduling)"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=UPDATE_INTERVAL_MINUTES,
        help=f"Update interval in minutes (default: {UPDATE_INTERVAL_MINUTES})"
    )
    parser.add_argument(
        "--no-sheets",
        action="store_true",
        help="Run without Google Sheets integration"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging"
    )
    
    args = parser.parse_args()
    
    log_level = logging.DEBUG if args.debug else logging.INFO
    setup_logging(log_level)
    
    logger.info("Roblox Analytics System Starting...")
    logger.info(f"Update interval: {args.interval} minutes")
    logger.info(f"Google Sheets: {'Disabled' if args.no_sheets else 'Enabled'}")
    
    analytics = RobloxAnalytics(use_sheets=not args.no_sheets)
    
    if not args.no_sheets:
        analytics.initialize_sheets()
    
    if args.once:
        logger.info("Running single collection...")
        result = analytics.run_collection()
        logger.info(f"Result: {result}")
    else:
        scheduler = Scheduler(interval_minutes=args.interval)
        logger.info(f"Starting scheduled collection every {args.interval} minutes...")
        scheduler.start(analytics.run_collection, run_immediately=True)


if __name__ == "__main__":
    main()
