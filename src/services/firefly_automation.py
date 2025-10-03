"""Adobe Firefly image generation automation module."""
import time
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException

from ..browser_manager import BrowserManager
from ..config import Config
from ..logger import setup_logger

logger = setup_logger()

class FireflyAutomation:
    """Handles Adobe Firefly image generation automation."""

    def __init__(self, browser_manager: BrowserManager):
        self.browser = browser_manager
        self.is_logged_in = False

    def login_prompt(self):
        """Prompt user to log in manually to Adobe Firefly."""
        logger.info("🔐 Please log in to Adobe Firefly manually in the browser window...")
        logger.info("📋 After logging in, navigate to the image generation page and press Enter...")
        input("Press Enter when you're logged in and ready to use Firefly...")

        # Verify login by checking for Firefly interface
        if self._verify_login():
            self.is_logged_in = True
            logger.info("✅ Adobe Firefly access verified successfully!")
            return True
        else:
            logger.error("❌ Firefly access verification failed. Please try again.")
            return False

    def _verify_login(self):
        """Verify that user has access to Adobe Firefly."""
        try:
            # Look for Firefly-specific elements
            firefly_elements = [
                'input[placeholder*="Describe"]',
                'textarea[placeholder*="Describe"]',
                '[data-cy="prompt-input"]',
                '.prompt-input',
                'input[aria-label*="prompt"]',
                'textarea[aria-label*="prompt"]'
            ]

            for selector in firefly_elements:
                elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    return True

            # Check URL
            current_url = self.browser.driver.current_url
            if "firefly.adobe.com" in current_url and "generate" in current_url:
                return True

            return False

        except Exception as e:
            logger.error(f"Firefly verification failed: {e}")
            return False

    def generate_image(self, prompt: str, max_retries: int = 3):
        """Generate an image using Adobe Firefly."""
        if not self.is_logged_in:
            logger.error("❌ Not logged in to Adobe Firefly")
            return None

        logger.info(f"🎨 Generating image with Firefly: {prompt[:50]}...")

        for attempt in range(max_retries):
            try:
                # Find the prompt input
                prompt_input = self._find_prompt_input()
                if not prompt_input:
                    logger.error("❌ Could not find Firefly prompt input")
                    continue

                # Clear and enter the prompt
                self.browser.safe_send_keys(prompt_input, prompt, clear_first=True)
                time.sleep(2)

                # Look for and click the generate button
                if not self._click_generate_button():
                    logger.warning("Could not find/click generate button, trying Enter key...")
                    prompt_input.send_keys(Keys.ENTER)

                logger.info("📤 Prompt sent to Firefly, waiting for image generation...")

                # Wait for the image to be generated
                image_urls = self._wait_for_image_generation()

                if image_urls:
                    logger.info(f"✅ Generated {len(image_urls)} image(s) with Firefly")
                    return image_urls
                else:
                    logger.warning(f"⚠️ Attempt {attempt + 1} failed, retrying...")
                    time.sleep(10)

            except Exception as e:
                logger.error(f"Error in Firefly attempt {attempt + 1}: {e}")
                time.sleep(5)

        logger.error(f"❌ Failed to generate image with Firefly after {max_retries} attempts")
        return None

    def _find_prompt_input(self):
        """Find the Firefly prompt input element."""
        selectors = [
            'input[placeholder*="Describe"]',
            'textarea[placeholder*="Describe"]',
            '[data-cy="prompt-input"]',
            '.prompt-input',
            'input[aria-label*="prompt"]',
            'textarea[aria-label*="prompt"]',
            'input[type="text"]',
            'textarea'
        ]

        for selector in selectors:
            try:
                element = self.browser.wait_for_element(By.CSS_SELECTOR, selector, timeout=5)
                if element and element.is_enabled():
                    return element
            except:
                continue

        return None

    def _click_generate_button(self):
        """Find and click the generate button."""
        button_selectors = [
            'button[data-cy="generate"]',
            'button[aria-label*="Generate"]',
            'button:contains("Generate")',
            '.generate-button',
            'button[type="submit"]',
            '[data-testid="generate"]'
        ]

        # Try text-based search first
        try:
            buttons = self.browser.driver.find_elements(By.TAG_NAME, 'button')
            for button in buttons:
                button_text = button.text.lower()
                if any(word in button_text for word in ['generate', 'create', 'make']):
                    if self.browser.safe_click(button):
                        return True
        except:
            pass

        # Try specific selectors
        for selector in button_selectors:
            try:
                button = self.browser.wait_for_clickable(By.CSS_SELECTOR, selector, timeout=5)
                if button and self.browser.safe_click(button):
                    return True
            except:
                continue

        return False

    def _wait_for_image_generation(self, timeout: int = 120):
        """Wait for Firefly to generate the image and extract URLs."""
        logger.info("⏳ Waiting for Firefly image generation (up to 2 minutes)...")

        start_time = time.time()
        image_urls = []
        last_image_count = 0

        while time.time() - start_time < timeout:
            try:
                # Look for generated images
                image_selectors = [
                    'img[src*="firefly"]',
                    'img[src*="adobe"]',
                    'img[alt*="Generated"]',
                    'img[alt*="Result"]',
                    '.generated-image img',
                    '.result-image img',
                    'img[src*="blob:"]',
                    'img[data-cy*="result"]'
                ]

                current_images = []
                for selector in image_selectors:
                    images = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                    for img in images:
                        src = img.get_attribute('src')
                        if src and self._is_generated_image(img, src):
                            current_images.append(src)

                # Remove duplicates
                current_images = list(set(current_images))

                # Check if we found new images
                if len(current_images) > last_image_count:
                    logger.info(f"🔍 Found {len(current_images)} image(s)")
                    image_urls = current_images
                    last_image_count = len(current_images)

                    # Wait a bit more to see if more images appear
                    time.sleep(15)
                    continue

                # If we have images and no new ones appeared, we're done
                if image_urls and len(current_images) == last_image_count:
                    logger.info(f"✅ Final count: {len(image_urls)} image(s) from Firefly")
                    return image_urls

                # Check for loading indicators
                if self._is_still_generating():
                    logger.info("🔄 Still generating...")
                    time.sleep(10)
                    continue

                # Check for error messages
                if self._check_for_errors():
                    logger.error("❌ Error detected in Firefly response")
                    return None

                time.sleep(5)

            except Exception as e:
                logger.warning(f"⚠️ Error while waiting for Firefly images: {e}")
                time.sleep(3)

        if image_urls:
            logger.info(f"⏰ Timeout reached, returning {len(image_urls)} image(s)")
            return image_urls

        logger.error("⏰ Timeout waiting for Firefly image generation")
        return None

    def _is_generated_image(self, img_element, src):
        """Check if the image is likely a generated image."""
        try:
            # Skip very small images (thumbnails, icons, etc.)
            width = img_element.size.get('width', 0)
            height = img_element.size.get('height', 0)

            if width < 150 or height < 150:
                return False

            # Check alt text for generated content indicators
            alt_text = img_element.get_attribute('alt') or ""
            if any(word in alt_text.lower() for word in ['generated', 'result', 'output']):
                return True

            # Skip UI elements
            if any(word in alt_text.lower() for word in ['icon', 'logo', 'avatar', 'button']):
                return False

            # Check if it's a reasonable image URL
            if src.startswith('data:image') or 'blob:' in src:
                return True

            if any(domain in src for domain in ['firefly', 'adobe']):
                return True

            return True

        except:
            return True  # Default to including if we can't determine

    def _is_still_generating(self):
        """Check if Firefly is still generating images."""
        try:
            loading_selectors = [
                '.loading',
                '.generating',
                '.spinner',
                '[data-cy*="loading"]',
                '[aria-label*="loading"]',
                '[aria-label*="generating"]'
            ]

            for selector in loading_selectors:
                elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                for element in elements:
                    if element.is_displayed():
                        return True

            # Check for progress bars
            progress_bars = self.browser.driver.find_elements(By.CSS_SELECTOR, 'progress, .progress')
            for progress in progress_bars:
                if progress.is_displayed():
                    return True

            return False

        except:
            return False

    def _check_for_errors(self):
        """Check for error messages in the Firefly interface."""
        try:
            error_selectors = [
                '.error',
                '.alert',
                '[role="alert"]',
                '.notification--error',
                '[data-cy*="error"]'
            ]

            for selector in error_selectors:
                errors = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                for error in errors:
                    if error.is_displayed() and error.text:
                        error_text = error.text.lower()
                        if any(word in error_text for word in ['error', 'failed', 'unable', 'sorry', 'limit', 'quota']):
                            return True

            return False

        except:
            return False

    def setup_session(self):
        """Set up Adobe Firefly session."""
        logger.info("🚀 Setting up Adobe Firefly session...")

        if not self.browser.navigate_to(Config.FIREFLY_URL):
            return False

        time.sleep(5)

        # Check if already logged in
        if self._verify_login():
            self.is_logged_in = True
            logger.info("✅ Already have Adobe Firefly access!")
            return True

        # Prompt for manual login
        return self.login_prompt()