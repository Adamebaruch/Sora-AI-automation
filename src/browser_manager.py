"""Browser management for web automation."""
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import undetected_chromedriver as uc

from .config import Config
from .logger import setup_logger

logger = setup_logger()

class BrowserManager:
    """Manages browser sessions for web automation."""

    def __init__(self):
        self.driver = None
        self.wait = None

    def create_driver(self, service_name: str = "default"):
        """Create a Chrome driver with appropriate options."""
        try:
            options = Options()

            if not Config.HEADLESS_MODE:
                options.add_argument("--start-maximized")
            else:
                options.add_argument("--headless")

            # AGGRESSIVE anti-Cloudflare detection setup
            import tempfile
            temp_dir = tempfile.mkdtemp()
            options.add_argument(f"--user-data-dir={temp_dir}")

            # Maximum stealth options for Cloudflare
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

            # Hide automation completely
            options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
            options.add_experimental_option('useAutomationExtension', False)

            # Realistic browser fingerprint
            options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

            # Window size like real user
            options.add_argument("--window-size=1280,800")

            logger.info("🛡️ Maximum stealth mode enabled for Cloudflare bypass")

            # Set download directory
            download_dir = Config.OUTPUT_DIR / "temp_downloads"
            download_dir.mkdir(parents=True, exist_ok=True)

            prefs = {
                "download.default_directory": str(download_dir),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": True
            }
            options.add_experimental_option("prefs", prefs)

            # Use regular Chrome (what was working before)
            logger.info("🔧 Using regular ChromeDriver (back to working version)...")
            from selenium import webdriver
            from webdriver_manager.chrome import ChromeDriverManager
            from selenium.webdriver.chrome.service import Service

            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)

            # MAXIMUM anti-detection JavaScript injection
            stealth_js = """
                // Remove webdriver property
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});

                // Override plugins
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });

                // Override languages
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en']
                });

                // Override permissions
                Object.defineProperty(navigator, 'permissions', {
                    get: () => ({
                        query: () => Promise.resolve({state: 'granted'})
                    })
                });

                // Override platform
                Object.defineProperty(navigator, 'platform', {
                    get: () => 'MacIntel'
                });

                // Override hardwareConcurrency
                Object.defineProperty(navigator, 'hardwareConcurrency', {
                    get: () => 8
                });

                // Override deviceMemory
                Object.defineProperty(navigator, 'deviceMemory', {
                    get: () => 8
                });

                // Remove automation indicators
                window.chrome = {
                    runtime: {}
                };

                // Override screen properties
                Object.defineProperty(screen, 'availHeight', {get: () => 800});
                Object.defineProperty(screen, 'availWidth', {get: () => 1280});
            """

            self.driver.execute_script(stealth_js)
            self.driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                "userAgent": 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })

            logger.info("🎭 Advanced browser fingerprint spoofing applied")

            self.wait = WebDriverWait(self.driver, Config.BROWSER_TIMEOUT)

            logger.info(f"Browser created successfully for {service_name}")
            return True

        except Exception as e:
            logger.error(f"Failed to create browser: {e}")
            return False

    def navigate_to(self, url: str):
        """Navigate to a specific URL."""
        try:
            logger.info(f"Navigating to: {url}")
            self.driver.get(url)
            time.sleep(2)  # Allow page to load
            return True
        except Exception as e:
            logger.error(f"Failed to navigate to {url}: {e}")
            return False

    def wait_for_element(self, by, value, timeout=None):
        """Wait for an element to be present and return it."""
        try:
            timeout = timeout or Config.BROWSER_TIMEOUT
            wait = WebDriverWait(self.driver, timeout)
            element = wait.until(EC.presence_of_element_located((by, value)))
            return element
        except TimeoutException:
            logger.warning(f"Element not found: {by}={value}")
            return None

    def wait_for_clickable(self, by, value, timeout=None):
        """Wait for an element to be clickable and return it."""
        try:
            timeout = timeout or Config.BROWSER_TIMEOUT
            wait = WebDriverWait(self.driver, timeout)
            element = wait.until(EC.element_to_be_clickable((by, value)))
            return element
        except TimeoutException:
            logger.warning(f"Element not clickable: {by}={value}")
            return None

    def safe_click(self, element):
        """Safely click an element with error handling."""
        try:
            self.driver.execute_script("arguments[0].scrollIntoView();", element)
            time.sleep(1)
            element.click()
            return True
        except Exception as e:
            logger.warning(f"Failed to click element: {e}")
            try:
                # Fallback to JavaScript click
                self.driver.execute_script("arguments[0].click();", element)
                return True
            except Exception as e2:
                logger.error(f"JavaScript click also failed: {e2}")
                return False

    def safe_send_keys(self, element, text, clear_first=True):
        """Safely send keys to an element."""
        try:
            if clear_first:
                element.clear()
            element.send_keys(text)
            return True
        except Exception as e:
            logger.error(f"Failed to send keys: {e}")
            return False

    def take_screenshot(self, name: str):
        """Take a screenshot for debugging."""
        try:
            screenshot_dir = Config.LOG_DIR / "screenshots"
            screenshot_dir.mkdir(parents=True, exist_ok=True)

            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = screenshot_dir / f"{name}_{timestamp}.png"

            self.driver.save_screenshot(str(filename))
            logger.info(f"Screenshot saved: {filename}")
            return filename
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            return None

    def close(self):
        """Close the browser session."""
        try:
            if self.driver:
                self.driver.quit()
                logger.info("Browser session closed")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()