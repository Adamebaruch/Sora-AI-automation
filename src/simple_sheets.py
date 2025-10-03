"""Simple Google Sheets reader without API credentials."""
import requests
import csv
from io import StringIO
from typing import List, Dict
from urllib.parse import urlparse, parse_qs

from .logger import setup_logger

logger = setup_logger()

class SimpleGoogleSheetsReader:
    """Read Google Sheets using public CSV export (no API needed)."""

    def __init__(self, sheet_url: str):
        self.sheet_url = sheet_url
        self.csv_url = self._convert_to_csv_url(sheet_url)

    def _convert_to_csv_url(self, sheet_url: str) -> str:
        """Convert Google Sheets URL to CSV export URL."""
        try:
            # Extract spreadsheet ID from URL
            if '/d/' in sheet_url:
                spreadsheet_id = sheet_url.split('/d/')[1].split('/')[0]
            else:
                raise ValueError("Invalid Google Sheets URL")

            # Extract gid (sheet ID) if present
            gid = "0"  # Default to first sheet
            if 'gid=' in sheet_url:
                gid = sheet_url.split('gid=')[1].split('&')[0].split('#')[0]

            # Construct CSV export URL
            csv_url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=csv&gid={gid}"

            logger.info(f"📊 CSV URL: {csv_url}")
            return csv_url

        except Exception as e:
            logger.error(f"Failed to convert URL: {e}")
            return ""

    def get_prompts(self) -> List[Dict[str, str]]:
        """Get prompts from the Google Sheet."""
        try:
            logger.info("📋 Fetching prompts from Google Sheets (no API needed)...")

            # Download CSV data
            response = requests.get(self.csv_url, timeout=30)
            response.raise_for_status()

            # Parse CSV
            csv_content = StringIO(response.text)
            reader = csv.DictReader(csv_content)

            prompts = []
            for row_num, row in enumerate(reader, start=2):
                # Clean up row data
                cleaned_row = {}
                for key, value in row.items():
                    if key and value:  # Skip empty keys/values
                        cleaned_row[key.strip().lower()] = value.strip()

                if cleaned_row:  # Only add non-empty rows
                    cleaned_row['_row_number'] = row_num
                    prompts.append(cleaned_row)

            logger.info(f"✅ Found {len(prompts)} prompts")

            # Show sample data
            if prompts:
                logger.info(f"📄 Headers found: {list(prompts[0].keys())}")
                for i, prompt in enumerate(prompts[:3], 1):
                    # Look for prompt text in various column names
                    prompt_text = (
                        prompt.get('prompt') or
                        prompt.get('description') or
                        prompt.get('text') or
                        list(prompt.values())[0] if prompt else 'No text found'
                    )
                    logger.info(f"   {i}. {prompt_text[:60]}...")

            return prompts

        except requests.RequestException as e:
            logger.error(f"❌ Failed to fetch Google Sheet: {e}")
            logger.info("💡 Make sure the Google Sheet is shared publicly (Anyone with the link can view)")
            return []

        except Exception as e:
            logger.error(f"❌ Unexpected error reading sheet: {e}")
            return []

    def test_connection(self) -> bool:
        """Test if we can read the sheet."""
        try:
            prompts = self.get_prompts()
            if prompts:
                logger.info("✅ Google Sheets connection successful (no API needed)!")
                return True
            else:
                logger.warning("⚠️ Sheet accessible but no prompts found")
                return False
        except Exception as e:
            logger.error(f"❌ Connection test failed: {e}")
            return False