"""Google Sheets integration for prompt management."""
import json
from pathlib import Path
from typing import List, Dict, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from google.auth.exceptions import RefreshError
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .config import Config
from .logger import setup_logger

logger = setup_logger()

class GoogleSheetsManager:
    """Manages Google Sheets integration for prompt data."""

    SCOPES = ['https://www.googleapis.com/auth/spreadsheets.readonly']

    def __init__(self):
        self.service = None
        self.credentials = None

    def authenticate(self):
        """Authenticate with Google Sheets API."""
        logger.info("🔐 Authenticating with Google Sheets...")

        # Check if credentials file exists
        if not Config.GOOGLE_CREDENTIALS_PATH.exists():
            logger.error(f"❌ Google credentials file not found: {Config.GOOGLE_CREDENTIALS_PATH}")
            return False

        try:
            # Try to load as service account first (what you have)
            with open(Config.GOOGLE_CREDENTIALS_PATH, 'r') as f:
                cred_data = json.load(f)

            if cred_data.get('type') == 'service_account':
                logger.info("🤖 Using service account authentication")
                creds = ServiceAccountCredentials.from_service_account_file(
                    str(Config.GOOGLE_CREDENTIALS_PATH), scopes=self.SCOPES
                )

                self.service = build('sheets', 'v4', credentials=creds)
                self.credentials = creds
                logger.info("✅ Service account authentication successful")
                return True

            else:
                # Fall back to OAuth flow for user credentials
                logger.info("👤 Using OAuth user authentication")

                creds = None
                token_path = Config.CONFIG_DIR / "token.json"

                # Check for existing token
                if token_path.exists():
                    try:
                        creds = Credentials.from_authorized_user_file(str(token_path), self.SCOPES)
                    except Exception as e:
                        logger.warning(f"Failed to load existing token: {e}")

                # Refresh or get new credentials
                if not creds or not creds.valid:
                    if creds and creds.expired and creds.refresh_token:
                        try:
                            creds.refresh(Request())
                            logger.info("✅ Refreshed existing credentials")
                        except RefreshError as e:
                            logger.error(f"Failed to refresh credentials: {e}")
                            creds = None

                    if not creds:
                        try:
                            flow = InstalledAppFlow.from_client_secrets_file(
                                str(Config.GOOGLE_CREDENTIALS_PATH), self.SCOPES
                            )
                            creds = flow.run_local_server(port=0)
                            logger.info("✅ New OAuth credentials obtained")
                        except Exception as e:
                            logger.error(f"Failed to obtain OAuth credentials: {e}")
                            return False

                    # Save token for future use
                    try:
                        with open(token_path, 'w') as token:
                            token.write(creds.to_json())
                        logger.info("💾 Token saved for future use")
                    except Exception as e:
                        logger.warning(f"Could not save token: {e}")

                self.service = build('sheets', 'v4', credentials=creds)
                self.credentials = creds
                logger.info("✅ OAuth authentication successful")
                return True

        except Exception as e:
            logger.error(f"Failed to authenticate: {e}")
            return False

    def get_prompts(self) -> List[Dict[str, str]]:
        """Get prompts from the Google Sheet."""
        if not self.service:
            logger.error("❌ Google Sheets service not initialized")
            return []

        try:
            logger.info(f"📋 Fetching prompts from spreadsheet: {Config.SPREADSHEET_ID}")

            # First, get sheet metadata to find the actual sheet names
            sheet_metadata = self.service.spreadsheets().get(spreadsheetId=Config.SPREADSHEET_ID).execute()
            sheets = sheet_metadata.get('sheets', [])

            # Find the sheet with gid=2032490620
            worksheet_name = Config.WORKSHEET_NAME
            target_gid = 2032490620  # Your specific sheet tab

            for sheet in sheets:
                sheet_props = sheet['properties']
                if sheet_props.get('sheetId') == target_gid:
                    worksheet_name = sheet_props['title']
                    logger.info(f"📄 Found target sheet: '{worksheet_name}' (gid={target_gid})")
                    break
            else:
                # Fallback to first sheet if target not found
                if sheets:
                    worksheet_name = sheets[0]['properties']['title']
                    logger.warning(f"⚠️ Target sheet gid={target_gid} not found, using: '{worksheet_name}'")

            # Call the Sheets API with the correct sheet name
            sheet = self.service.spreadsheets()
            result = sheet.values().get(
                spreadsheetId=Config.SPREADSHEET_ID,
                range=f"'{worksheet_name}'!A:Z"  # Get all columns, with quotes for sheet names with spaces
            ).execute()

            values = result.get('values', [])

            if not values:
                logger.warning("⚠️ No data found in spreadsheet")
                return []

            # Assume first row contains headers
            headers = values[0] if values else []
            data_rows = values[1:] if len(values) > 1 else []

            logger.info(f"📊 Found {len(data_rows)} rows with headers: {headers}")

            # Convert to list of dictionaries
            prompts = []
            for i, row in enumerate(data_rows, start=2):  # Start at 2 for Excel row numbers
                # Pad row with empty strings if it's shorter than headers
                row_data = row + [''] * (len(headers) - len(row))

                prompt_data = {}
                for j, header in enumerate(headers):
                    value = row_data[j] if j < len(row_data) else ''
                    prompt_data[header.strip().lower()] = value.strip()

                # Add row number for tracking
                prompt_data['_row_number'] = i
                prompt_data['_original_row'] = row

                prompts.append(prompt_data)

            logger.info(f"✅ Successfully loaded {len(prompts)} prompts")
            return prompts

        except HttpError as e:
            error_details = e.error_details[0] if e.error_details and hasattr(e, 'error_details') else {}

            if isinstance(error_details, dict):
                error_message = error_details.get('message', str(e))
            else:
                error_message = str(e)

            if 'not found' in error_message.lower():
                logger.error(f"❌ Spreadsheet not found. Check SPREADSHEET_ID: {Config.SPREADSHEET_ID}")
            elif 'permission' in error_message.lower():
                logger.error("❌ Permission denied. Make sure the service account has access to the spreadsheet")
                logger.info("💡 Share your Google Sheet with: midjourney-automation@youtube-454021.iam.gserviceaccount.com")
            else:
                logger.error(f"❌ Google Sheets API error: {error_message}")

            return []

        except Exception as e:
            logger.error(f"❌ Unexpected error fetching prompts: {e}")
            return []

    def validate_sheet_structure(self) -> bool:
        """Validate that the sheet has the expected structure."""
        if not self.service:
            return False

        try:
            # Get sheet metadata first
            sheet_metadata = self.service.spreadsheets().get(spreadsheetId=Config.SPREADSHEET_ID).execute()
            sheets = sheet_metadata.get('sheets', [])

            worksheet_name = Config.WORKSHEET_NAME
            if sheets:
                worksheet_name = sheets[0]['properties']['title']

            sheet = self.service.spreadsheets()
            result = sheet.values().get(
                spreadsheetId=Config.SPREADSHEET_ID,
                range=f"'{worksheet_name}'!1:1"  # First row only
            ).execute()

            headers = result.get('values', [[]])[0]
            headers = [h.strip().lower() for h in headers]

            # Check for essential columns
            required_columns = ['prompt', 'description']  # Flexible requirements
            found_columns = []

            for req in required_columns:
                found = any(req in header for header in headers)
                if found:
                    found_columns.append(req)

            logger.info(f"📋 Sheet headers: {headers}")
            logger.info(f"✅ Found required columns: {found_columns}")

            return len(found_columns) > 0  # At least one required column found

        except Exception as e:
            logger.error(f"Failed to validate sheet structure: {e}")
            return False

    def test_connection(self) -> bool:
        """Test the connection to Google Sheets."""
        logger.info("🧪 Testing Google Sheets connection...")

        if not self.authenticate():
            return False

        if not self.validate_sheet_structure():
            logger.warning("⚠️ Sheet structure validation failed, but connection works")

        # Try to get a small sample
        try:
            prompts = self.get_prompts()
            if prompts:
                logger.info(f"✅ Connection test successful! Found {len(prompts)} prompts")
                logger.info(f"📄 Sample prompt keys: {list(prompts[0].keys()) if prompts else 'None'}")
                return True
            else:
                logger.warning("⚠️ Connection works but no prompts found")
                return True  # Connection works, just no data
        except Exception as e:
            logger.error(f"❌ Connection test failed: {e}")
            return False