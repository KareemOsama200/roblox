import gspread
import logging
import json
import os
from google.oauth2.service_account import Credentials
from typing import List, Dict, Any, Optional

from src.config import (
    GOOGLE_CREDENTIALS_FILE,
    GOOGLE_SHEET_NAME,
    GOOGLE_WORKSHEET_NAME,
    SHEET_HEADERS
)

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]


class SheetsHandler:
    
    def __init__(self, credentials_file: str = None):
        self.credentials_file = credentials_file or GOOGLE_CREDENTIALS_FILE
        self.client = None
        self.spreadsheet = None
        self.worksheet = None
        self._initialized = False
    
    def _get_credentials(self) -> Credentials:
        creds_json = os.getenv("GOOGLE_CREDENTIALS_JSON")
        if creds_json:
            logger.info("Using credentials from environment variable")
            creds_dict = json.loads(creds_json)
            return Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
        
        if os.path.exists(self.credentials_file):
            logger.info(f"Using credentials from file: {self.credentials_file}")
            return Credentials.from_service_account_file(self.credentials_file, scopes=SCOPES)
        
        raise FileNotFoundError(
            f"Google credentials not found. Please either:\n"
            f"1. Set GOOGLE_CREDENTIALS_JSON environment variable with the JSON content, or\n"
            f"2. Place your service account credentials in {self.credentials_file}"
        )
    
    def initialize(self) -> bool:
        try:
            credentials = self._get_credentials()
            self.client = gspread.authorize(credentials)
            logger.info("Successfully authenticated with Google Sheets API")
            self._initialized = True
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Google Sheets client: {e}")
            return False
    
    def open_or_create_spreadsheet(self, sheet_name: str = None) -> bool:
        if not self._initialized:
            if not self.initialize():
                return False
        
        sheet_name = sheet_name or GOOGLE_SHEET_NAME
        
        try:
            self.spreadsheet = self.client.open(sheet_name)
            logger.info(f"Opened existing spreadsheet: {sheet_name}")
        except gspread.SpreadsheetNotFound:
            logger.info(f"Spreadsheet '{sheet_name}' not found, creating new one...")
            self.spreadsheet = self.client.create(sheet_name)
            logger.info(f"Created new spreadsheet: {sheet_name}")
        
        return self._setup_worksheet()
    
    def _setup_worksheet(self, worksheet_name: str = None) -> bool:
        worksheet_name = worksheet_name or GOOGLE_WORKSHEET_NAME
        
        try:
            try:
                self.worksheet = self.spreadsheet.worksheet(worksheet_name)
                logger.info(f"Using existing worksheet: {worksheet_name}")
            except gspread.WorksheetNotFound:
                self.worksheet = self.spreadsheet.add_worksheet(
                    title=worksheet_name,
                    rows=1000,
                    cols=len(SHEET_HEADERS)
                )
                logger.info(f"Created new worksheet: {worksheet_name}")
            
            existing_headers = self.worksheet.row_values(1)
            if existing_headers != SHEET_HEADERS:
                self.worksheet.update("A1", [SHEET_HEADERS])
                logger.info("Updated worksheet headers")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to setup worksheet: {e}")
            return False
    
    def get_existing_data(self) -> Dict[str, int]:
        if not self.worksheet:
            return {}
        
        try:
            all_data = self.worksheet.get_all_values()
            existing = {}
            
            for idx, row in enumerate(all_data[1:], start=2):
                if row and row[0]:
                    existing[row[0]] = idx
            
            logger.info(f"Found {len(existing)} existing experiences in sheet")
            return existing
            
        except Exception as e:
            logger.error(f"Failed to get existing data: {e}")
            return {}
    
    def update_data(self, experiences: List[Dict[str, Any]], rows: List[List[Any]]) -> Dict[str, int]:
        if not self.worksheet:
            logger.error("Worksheet not initialized")
            return {"added": 0, "updated": 0, "errors": 0}
        
        stats = {"added": 0, "updated": 0, "errors": 0}
        existing = self.get_existing_data()
        
        updates = []
        new_rows = []
        
        for exp, row in zip(experiences, rows):
            exp_id = exp["experience_id"]
            
            if exp_id in existing:
                row_num = existing[exp_id]
                updates.append((row_num, row))
            else:
                new_rows.append(row)
        
        for row_num, row in updates:
            try:
                self.worksheet.update(f"A{row_num}", [row])
                stats["updated"] += 1
            except Exception as e:
                logger.error(f"Failed to update row {row_num}: {e}")
                stats["errors"] += 1
        
        if new_rows:
            try:
                self.worksheet.append_rows(new_rows)
                stats["added"] += len(new_rows)
                logger.info(f"Added {len(new_rows)} new experiences")
            except Exception as e:
                logger.error(f"Failed to append new rows: {e}")
                stats["errors"] += len(new_rows)
        
        logger.info(f"Update complete - Added: {stats['added']}, Updated: {stats['updated']}, Errors: {stats['errors']}")
        return stats
    
    def clear_and_replace(self, rows: List[List[Any]]) -> bool:
        if not self.worksheet:
            logger.error("Worksheet not initialized")
            return False
        
        try:
            self.worksheet.clear()
            self.worksheet.update("A1", [SHEET_HEADERS])
            
            if rows:
                self.worksheet.append_rows(rows)
            
            logger.info(f"Replaced all data with {len(rows)} rows")
            return True
            
        except Exception as e:
            logger.error(f"Failed to replace data: {e}")
            return False
    
    def get_spreadsheet_url(self) -> str:
        if self.spreadsheet:
            return self.spreadsheet.url
        return ""
