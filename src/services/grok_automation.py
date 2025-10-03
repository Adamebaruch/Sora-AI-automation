"""Grok image generation automation module."""
import time
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException

from ..browser_manager import BrowserManager
from ..config import Config
from ..logger import setup_logger

logger = setup_logger()

class GrokAutomation:
    """Handles Grok image generation automation on X.com."""

    def __init__(self, browser_manager: BrowserManager):
        self.browser = browser_manager
        self.is_logged_in = False

    def login_prompt(self):
        """Prompt user to log in manually to X.com."""
        logger.info("🔐 Please log in to X.com (Twitter) manually in the browser window...")
        logger.info("📋 After logging in, navigate to Grok and press Enter to continue...")
        input("Press Enter when you're logged in and ready to use Grok...")

        # Verify login by checking for Grok interface
        if self._verify_login():
            self.is_logged_in = True
            logger.info("✅ Grok access verified successfully!")
            return True
        else:
            logger.error("❌ Grok access verification failed. Please try again.")
            return False

    def _verify_login(self):
        """Verify that user has access to Grok."""
        try:
            # Look for Grok-specific elements
            grok_elements = self.browser.driver.find_elements(
                By.CSS_SELECTOR,
                '[data-testid="grok"], [aria-label*="Grok"], [placeholder*="Ask Grok"], textarea[placeholder*="message"]'
            )

            # Also check if we're on the right page
            current_url = self.browser.driver.current_url
            if "grok" in current_url.lower() or len(grok_elements) > 0:
                return True

            # Try to find any input that might be Grok's chat interface
            chat_inputs = self.browser.driver.find_elements(
                By.CSS_SELECTOR,
                'textarea, input[type="text"], div[contenteditable="true"]'
            )

            return len(chat_inputs) > 0

        except Exception as e:
            logger.error(f"Grok verification failed: {e}")
            return False

    def generate_image(self, prompt: str, max_retries: int = 3):
        """Generate an image using Grok."""
        if not self.is_logged_in:
            logger.error("❌ Not logged in to Grok")
            return None

        logger.info(f"🎨 Generating image with Grok: {prompt[:50]}...")

        for attempt in range(max_retries):
            try:
                # Find the chat input
                chat_input = self._find_chat_input()
                if not chat_input:
                    logger.error("❌ Could not find Grok chat input")
                    continue

                # Clear any existing text and send the prompt
                self.browser.safe_send_keys(chat_input, "", clear_first=True)
                time.sleep(1)

                # Format prompt for image generation
                image_prompt = f"Generate an image of: {prompt}"
                self.browser.safe_send_keys(chat_input, image_prompt, clear_first=False)
                time.sleep(1)

                # Send the message (try Enter or look for send button)
                if not self._send_message(chat_input):
                    logger.warning("Could not send message, trying again...")
                    continue

                logger.info("📤 Prompt sent to Grok, waiting for image generation...")

                # Wait for the image to be generated
                image_urls = self._wait_for_image_generation()

                if image_urls:
                    logger.info(f"✅ Generated {len(image_urls)} image(s) with Grok")
                    return image_urls
                else:
                    logger.warning(f"⚠️ Attempt {attempt + 1} failed, retrying...")
                    time.sleep(10)

            except Exception as e:
                logger.error(f"Error in Grok attempt {attempt + 1}: {e}")
                time.sleep(5)

        logger.error(f"❌ Failed to generate image with Grok after {max_retries} attempts")
        return None

    def _find_chat_input(self):
        """Find the Grok chat input element."""
        selectors = [
            'textarea[placeholder*="Ask Grok"]',
            'textarea[placeholder*="message"]',
            'textarea[placeholder*="chat"]',
            'div[contenteditable="true"]',
            'textarea',
            'input[type="text"]'
        ]

        for selector in selectors:
            try:
                element = self.browser.wait_for_element(By.CSS_SELECTOR, selector, timeout=5)
                if element and element.is_enabled():
                    return element
            except:
                continue

        return None

    def _send_message(self, chat_input):
        """Send the message using various methods."""
        try:
            # Method 1: Enter key
            chat_input.send_keys(Keys.ENTER)
            time.sleep(2)
            return True
        except:
            pass

        try:
            # Method 2: Look for send button
            send_buttons = self.browser.driver.find_elements(
                By.CSS_SELECTOR,
                '[data-testid="send"], button[aria-label*="Send"], button[type="submit"], svg[data-testid="send"]'
            )

            for button in send_buttons:
                if self.browser.safe_click(button):
                    time.sleep(2)
                    return True
        except:
            pass

        try:
            # Method 3: Try Ctrl+Enter
            chat_input.send_keys(Keys.CONTROL + Keys.ENTER)
            time.sleep(2)
            return True
        except:
            pass

        return False

    def _wait_for_image_generation(self, timeout: int = 180):
        """Wait for Grok to generate the image and extract URLs."""
        logger.info("⏳ Waiting for Grok image generation (up to 3 minutes)...")

        start_time = time.time()
        image_urls = []
        last_image_count = 0

        while time.time() - start_time < timeout:
            try:
                # Look for generated images with various selectors
                image_selectors = [
                    'img[src*="pbs.twimg.com"]',
                    'img[src*="x.com"]',
                    'img[alt*="Generated"]',
                    'img[alt*="Image"]',
                    'img[src*="blob:"]',
                    'img[src*="data:image"]'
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
                    time.sleep(10)
                    continue

                # If we have images and no new ones appeared, we're done
                if image_urls and len(current_images) == last_image_count:
                    logger.info(f"✅ Final count: {len(image_urls)} image(s) from Grok")
                    return image_urls

                # Check for error messages
                if self._check_for_errors():
                    logger.error("❌ Error detected in Grok response")
                    return None

                time.sleep(5)

            except Exception as e:
                logger.warning(f"⚠️ Error while waiting for Grok images: {e}")
                time.sleep(3)

        if image_urls:
            logger.info(f"⏰ Timeout reached, returning {len(image_urls)} image(s)")
            return image_urls

        logger.error("⏰ Timeout waiting for Grok image generation")
        return None

    def _is_generated_image(self, img_element, src):
        """Check if the image is likely a generated image."""
        try:
            # Skip very small images
            width = img_element.size.get('width', 0)
            height = img_element.size.get('height', 0)

            if width < 100 or height < 100:
                return False

            # Skip profile pictures and icons
            alt_text = img_element.get_attribute('alt') or ""
            if any(word in alt_text.lower() for word in ['profile', 'avatar', 'icon', 'logo']):
                return False

            # Check if it's a reasonable image URL
            if src.startswith('data:image') or 'blob:' in src:
                return True

            if any(domain in src for domain in ['pbs.twimg.com', 'x.com', 'twitter.com']):
                return True

            return True

        except:
            return True  # Default to including if we can't determine

    def _check_for_errors(self):
        """Check for error messages in the Grok interface."""
        try:
            error_selectors = [
                '[data-testid="error"]',
                '.error',
                '[role="alert"]',
                '.text-red',
                '[aria-label*="error"]'
            ]

            for selector in error_selectors:
                errors = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                for error in errors:
                    if error.is_displayed() and error.text:
                        error_text = error.text.lower()
                        if any(word in error_text for word in ['error', 'failed', 'unable', 'sorry', 'limit']):
                            return True

            return False

        except:
            return False

    def setup_session(self):
        """Set up Grok session."""
        logger.info("🚀 Setting up Grok session...")

        if not self.browser.navigate_to(Config.GROK_URL):
            return False

        time.sleep(5)

        # Check if already logged in
        if self._verify_login():
            self.is_logged_in = True
            logger.info("✅ Already have Grok access!")
            return True

        # Prompt for manual login
        return self.login_prompt()