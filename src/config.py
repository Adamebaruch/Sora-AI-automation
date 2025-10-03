"""Configuration management for AI Image Automation."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration settings for the application."""

    # Base directories
    BASE_DIR = Path(__file__).parent.parent
    CONFIG_DIR = BASE_DIR / "config"
    OUTPUT_DIR = BASE_DIR / os.getenv("OUTPUT_BASE_DIR", "outputs")
    LOG_DIR = BASE_DIR / "logs"

    # Google Sheets
    GOOGLE_CREDENTIALS_PATH = CONFIG_DIR / os.getenv("GOOGLE_SHEETS_CREDENTIALS_PATH", "credentials.json")
    SPREADSHEET_ID = os.getenv("SPREADSHEET_ID", "1AjxLNPodIC-VT8LN7bVqOwNezZ4KAkAPHD2QnW4z9Q4")
    WORKSHEET_NAME = os.getenv("WORKSHEET_NAME", "Prompts")

    # Browser settings
    HEADLESS_MODE = os.getenv("HEADLESS_MODE", "false").lower() == "true"
    BROWSER_TIMEOUT = int(os.getenv("BROWSER_TIMEOUT", "30"))
    DOWNLOAD_TIMEOUT = int(os.getenv("DOWNLOAD_TIMEOUT", "60"))

    # Image processing
    UPSCALE_FACTOR = int(os.getenv("UPSCALE_FACTOR", "2"))
    IMAGE_QUALITY = int(os.getenv("IMAGE_QUALITY", "95"))
    SUPPORTED_FORMATS = os.getenv("SUPPORTED_FORMATS", "jpg,png,webp").split(",")

    # Service URLs
    CHATGPT_URL = "https://sora.chatgpt.com/explore/images"
    GROK_URL = "https://x.com/i/grok"
    FIREFLY_URL = "https://firefly.adobe.com/generate/images"

    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    @classmethod
    def ensure_directories(cls):
        """Ensure all required directories exist."""
        for directory in [cls.OUTPUT_DIR, cls.LOG_DIR, cls.CONFIG_DIR]:
            directory.mkdir(parents=True, exist_ok=True)