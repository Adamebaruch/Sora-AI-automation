"""Google Sheets integration for prompt management."""
import gspread
from google.oauth2.service_account import Credentials
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class GoogleSheetsManager:
    def __init__(self):
        self.sheets_client = None

    def setup_sheets(self):
        """Setup Google Sheets using existing midjourney credentials"""
        try:
            # Use the existing client_secret.json from midjourney project
            cred_file = Path("/Users/adambaruch/Desktop/midjourney-automation-focused/client_secret.json")
            if not cred_file.exists():
                logger.error(f"❌ Credentials file not found: {cred_file}")
                return False

            scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
            credentials = Credentials.from_service_account_file(str(cred_file), scopes=scope)
            self.sheets_client = gspread.authorize(credentials)
            logger.info("✅ Google Sheets connected successfully")
            return True
        except Exception as e:
            logger.error(f"❌ Sheets setup failed: {e}")
            return False

    def get_prompts(self):
        """Get prompts from the specific Google Sheet"""
        try:
            # Open the specific sheet by ID and get the correct worksheet
            sheet_id = "1AjxLNPodIC-VT8LN7bVqOwNezZ4KAkAPHD2QnW4z9Q4"
            spreadsheet = self.sheets_client.open_by_key(sheet_id)

            # Find the worksheet with gid=2032490620
            target_gid = 2032490620
            worksheet = None
            for ws in spreadsheet.worksheets():
                if ws.id == target_gid:
                    worksheet = ws
                    break

            if not worksheet:
                # Fallback to first worksheet if specific one not found
                worksheet = spreadsheet.get_worksheet(0)
                logger.warning(f"⚠️ Target worksheet not found, using first worksheet")
            else:
                logger.info(f"✅ Found target worksheet: {worksheet.title}")

            # Get all values and find the prompts
            all_values = worksheet.get_all_values()
            if not all_values:
                logger.error("❌ No data found in worksheet")
                return []

            prompts = []
            # Look through all columns for text that looks like prompts
            for row in all_values:
                for cell in row:
                    cell = cell.strip()
                    if cell and len(cell) > 10 and not cell.lower().startswith('prompt'):
                        # This looks like a prompt
                        if cell not in [p['text'] for p in prompts]:  # Avoid duplicates
                            prompts.append({'text': cell, 'row': len(prompts) + 1})

            logger.info(f"✅ Found {len(prompts)} prompts from Google Sheet")
            return prompts

        except Exception as e:
            logger.error(f"❌ Failed to get prompts: {e}")
            return []