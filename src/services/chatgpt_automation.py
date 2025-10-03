"""ChatGPT DALL-E automation module."""
import time
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException

from ..browser_manager import BrowserManager
from ..config import Config
from ..logger import setup_logger

logger = setup_logger()

class ChatGPTAutomation:
    """Handles ChatGPT DALL-E image generation automation."""

    def __init__(self, browser_manager: BrowserManager):
        self.browser = browser_manager
        self.is_logged_in = False

    def login_prompt(self):
        """Prompt user to log in manually."""
        logger.info("🔐 Please log in to ChatGPT manually in the browser window...")
        logger.info("📋 After logging in, press Enter to continue...")
        input("Press Enter when you're logged in to ChatGPT...")

        # Verify login by checking for chat interface
        if self._verify_login():
            self.is_logged_in = True
            logger.info("✅ Login verified successfully!")
            return True
        else:
            logger.error("❌ Login verification failed. Please try again.")
            return False

    def _verify_login(self):
        """Verify that user is logged in to Sora ChatGPT."""
        try:
            # Look for Sora image generation elements
            sora_elements = self.browser.driver.find_elements(
                By.CSS_SELECTOR,
                'input[placeholder*="prompt"], textarea[placeholder*="prompt"], button[type="submit"], .generate-button, input[type="text"]'
            )

            # Also check if we're on the right page
            current_url = self.browser.driver.current_url
            if "sora.chatgpt.com" in current_url or len(sora_elements) > 0:
                return True

            # Look for any prompt input
            prompt_inputs = self.browser.driver.find_elements(
                By.CSS_SELECTOR,
                'input[type="text"], textarea'
            )

            return len(prompt_inputs) > 0

        except Exception as e:
            logger.error(f"Login verification failed: {e}")
            return False

    def generate_image(self, prompt: str, max_retries: int = 3):
        """Generate an image using DALL-E via ChatGPT."""
        if not self.is_logged_in:
            logger.error("❌ Not logged in to ChatGPT")
            return None

        logger.info(f"🎨 Generating image with prompt: {prompt[:50]}...")

        for attempt in range(max_retries):
            try:
                # Find the chat input
                chat_input = self._find_chat_input()
                if not chat_input:
                    logger.error("❌ Could not find chat input")
                    continue

                # Clear any existing text and send the prompt
                chat_input.clear()
                time.sleep(1)

                # Format prompt for DALL-E
                dalle_prompt = f"Generate an image: {prompt}"
                chat_input.send_keys(dalle_prompt)
                time.sleep(1)

                # Send the message
                chat_input.send_keys(Keys.ENTER)
                logger.info("📤 Prompt sent, waiting for image generation...")

                # Wait for the image to be generated
                image_urls = self._wait_for_image_generation()

                if image_urls:
                    logger.info(f"✅ Generated {len(image_urls)} image(s)")
                    return image_urls
                else:
                    logger.warning(f"⚠️ Attempt {attempt + 1} failed, retrying...")
                    time.sleep(5)

            except Exception as e:
                logger.error(f"Error in attempt {attempt + 1}: {e}")
                time.sleep(3)

        logger.error(f"❌ Failed to generate image after {max_retries} attempts")
        return None

    def _find_chat_input(self):
        """Find the chat input element."""
        selectors = [
            'textarea[placeholder*="Message"]',
            'textarea[data-id="root"]',
            '#prompt-textarea',
            'textarea[placeholder*="Send a message"]',
            'div[contenteditable="true"]'
        ]

        for selector in selectors:
            try:
                element = self.browser.wait_for_element(By.CSS_SELECTOR, selector, timeout=5)
                if element:
                    return element
            except:
                continue

        return None

    def _wait_for_image_generation(self, timeout: int = 120):
        """Wait for DALL-E to generate the image and extract URLs."""
        logger.info("⏳ Waiting for image generation (up to 2 minutes)...")

        start_time = time.time()
        image_urls = []

        while time.time() - start_time < timeout:
            try:
                # Look for generated images
                images = self.browser.driver.find_elements(
                    By.CSS_SELECTOR,
                    'img[src*="dall-e"], img[src*="oaidalleapiprodscus"], img[alt*="Generated"], img[src*="blob:"]'
                )

                for img in images:
                    src = img.get_attribute('src')
                    if src and src not in image_urls:
                        # Skip small images (likely not generated content)
                        try:
                            width = img.get_attribute('width') or img.size.get('width', 0)
                            height = img.get_attribute('height') or img.size.get('height', 0)
                            if isinstance(width, str):
                                width = int(width) if width.isdigit() else 0
                            if isinstance(height, str):
                                height = int(height) if height.isdigit() else 0

                            if width > 200 and height > 200:  # Filter out small images
                                image_urls.append(src)
                        except:
                            image_urls.append(src)  # Add anyway if we can't determine size

                if image_urls:
                    logger.info(f"✅ Found {len(image_urls)} generated image(s)")
                    return image_urls

                # Check for error messages
                error_elements = self.browser.driver.find_elements(
                    By.CSS_SELECTOR,
                    'div[class*="error"], div[class*="warning"], .text-red'
                )

                for error in error_elements:
                    error_text = error.text.lower()
                    if any(word in error_text for word in ['error', 'failed', 'unable', 'sorry']):
                        logger.error(f"❌ Error detected: {error.text}")
                        return None

                time.sleep(3)

            except Exception as e:
                logger.warning(f"⚠️ Error while waiting for images: {e}")
                time.sleep(2)

        logger.error("⏰ Timeout waiting for image generation")
        return None

    def setup_session(self):
        """Set up ChatGPT session."""
        logger.info("🚀 Setting up ChatGPT session...")

        # Go directly to Sora page
        logger.info("🎨 Going directly to Sora image generation page...")
        if not self.browser.navigate_to(Config.CHATGPT_URL):
            return False

        time.sleep(15)  # Extra time for Cloudflare and Sora to load

        # Check if already logged in
        if self._verify_login():
            self.is_logged_in = True
            logger.info("✅ Already logged in to ChatGPT!")
            return True

        # Always prompt for manual login and captcha completion
        logger.info("🔐 Please complete the following steps in the browser window:")
        logger.info("   1. Log in to your ChatGPT account")
        logger.info("   2. ⚠️  CLOUDFLARE CAPTCHA TIP: If captcha keeps loading:")
        logger.info("      - Try refreshing the page (Cmd+R)")
        logger.info("      - Wait 30 seconds, then refresh again")
        logger.info("      - Sometimes it takes 2-3 refresh attempts")
        logger.info("   3. Navigate to the Sora image generation page")
        logger.info("   4. Make sure you can see the prompt input field")
        logger.info("📋 Take your time with the captcha - press Enter when ready...")

        input("Press Enter when login AND captcha are complete...")

        # Give extra time for page to fully load
        time.sleep(5)

        # Try to refresh the page to ensure it's fully loaded
        try:
            self.browser.driver.refresh()
            time.sleep(3)
            logger.info("🔄 Refreshed page to ensure full loading")
        except:
            pass

        # Verify login after user confirms
        if self._verify_login():
            self.is_logged_in = True
            logger.info("✅ Login and captcha verification successful!")
            return True
        else:
            logger.warning("⚠️ Could not detect Sora interface. Let's try anyway...")
            logger.info("🔄 If you can see the Sora prompt input, we can proceed...")

            # Give user another chance to confirm they're ready
            confirm = input("Can you see the Sora image prompt input? (y/n): ").lower().strip()
            if confirm in ['y', 'yes']:
                self.is_logged_in = True
                logger.info("✅ User confirmed Sora interface is ready!")
                return True
            else:
                logger.error("❌ Please complete login and captcha, then try again.")
                return False