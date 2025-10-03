"""Browser management with maximum stealth configuration."""
import tempfile
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import logging

logger = logging.getLogger(__name__)

class BrowserManager:
    def __init__(self):
        self.driver = None
        self.wait = None

    def setup_browser(self):
        """Setup Chrome browser with maximum stealth"""
        try:
            options = Options()

            # Create temp directory for user data
            temp_dir = tempfile.mkdtemp()
            options.add_argument(f"--user-data-dir={temp_dir}")

            # Maximum stealth options
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-gpu")
            options.add_argument("--disable-extensions-file-access-check")
            options.add_argument("--disable-extensions-except")
            options.add_argument("--disable-plugins-discovery")
            options.add_argument("--disable-preconnect")
            options.add_argument("--disable-sync")
            options.add_argument("--disable-translate")
            options.add_argument("--hide-scrollbars")
            options.add_argument("--metrics-recording-only")
            options.add_argument("--mute-audio")
            options.add_argument("--no-first-run")
            options.add_argument("--safebrowsing-disable-auto-update")
            options.add_argument("--disable-ipc-flooding-protection")
            options.add_argument("--start-maximized")
            options.add_argument("--window-size=1280,800")

            # Hide automation completely
            options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
            options.add_experimental_option('useAutomationExtension', False)

            # Realistic user agent
            options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)

            # Advanced stealth JavaScript
            stealth_js = """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
                Object.defineProperty(navigator, 'permissions', {
                    get: () => ({query: () => Promise.resolve({state: 'granted'})})
                });
                Object.defineProperty(navigator, 'platform', {get: () => 'MacIntel'});
                Object.defineProperty(navigator, 'hardwareConcurrency', {get: () => 8});
                window.chrome = {runtime: {}};
            """
            self.driver.execute_script(stealth_js)
            self.driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                "userAgent": 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })

            self.wait = WebDriverWait(self.driver, 30)
            logger.info("✅ Browser setup complete with maximum stealth")
            return True

        except Exception as e:
            logger.error(f"❌ Browser setup failed: {e}")
            return False

    def navigate_to(self, url):
        """Navigate to URL"""
        try:
            logger.info(f"🌐 Navigating to: {url}")
            self.driver.get(url)
            time.sleep(5)
            return True
        except Exception as e:
            logger.error(f"❌ Navigation failed: {e}")
            return False

    def save_blob_image(self, blob_url, filename, output_dir):
        """Save blob URL image using JavaScript"""
        try:
            # Use JavaScript to convert blob to data URL
            script = f"""
                return new Promise((resolve) => {{
                    fetch('{blob_url}')
                        .then(response => response.blob())
                        .then(blob => {{
                            const reader = new FileReader();
                            reader.onloadend = () => resolve(reader.result);
                            reader.readAsDataURL(blob);
                        }})
                        .catch(() => resolve(null));
                }});
            """

            data_url = self.driver.execute_async_script(script)
            if data_url:
                # Import here to avoid circular imports
                from .image_processor import ImageProcessor
                processor = ImageProcessor()
                return processor.save_data_url_image(data_url, filename, output_dir)

            return None

        except Exception as e:
            logger.error(f"❌ Failed to save blob image: {e}")
            return None

    def close(self):
        """Close browser"""
        try:
            if self.driver:
                self.driver.quit()
                logger.info("✅ Browser closed")
        except Exception as e:
            logger.warning(f"⚠️ Error closing browser: {e}")