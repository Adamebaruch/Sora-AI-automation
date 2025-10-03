"""ChatGPT DALL-E service (moved from src/services/)."""
import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

logger = logging.getLogger(__name__)

class ChatGPTService:
    def __init__(self, browser_manager):
        self.browser = browser_manager
        self.is_ready = False

    def setup(self):
        """Setup ChatGPT service"""
        try:
            url = "https://chat.openai.com"
            if not self.browser.navigate_to(url):
                return False

            logger.info("🔐 Please log in to ChatGPT manually in the browser...")
            input("Press Enter when you're logged in to ChatGPT...")

            if self._verify_login():
                self.is_ready = True
                logger.info("✅ ChatGPT service ready!")
                return True
            else:
                logger.error("❌ ChatGPT login verification failed")
                return False

        except Exception as e:
            logger.error(f"❌ Failed to setup ChatGPT: {e}")
            return False

    def _verify_login(self):
        """Verify ChatGPT login"""
        try:
            chat_input = self.browser.driver.find_elements(
                By.CSS_SELECTOR,
                'textarea[placeholder*="Message"], textarea[data-id="root"], #prompt-textarea'
            )
            return len(chat_input) > 0
        except:
            return False

    def generate_image(self, prompt_text):
        """Generate image with DALL-E via ChatGPT"""
        if not self.is_ready:
            logger.error("❌ ChatGPT service not ready")
            return []

        try:
            # Find chat input
            chat_input = self.browser.driver.find_element(
                By.CSS_SELECTOR,
                'textarea[placeholder*="Message"], textarea[data-id="root"], #prompt-textarea'
            )

            # Clear and send prompt
            chat_input.clear()
            time.sleep(1)
            dalle_prompt = f"Generate an image: {prompt_text}"
            chat_input.send_keys(dalle_prompt)
            time.sleep(1)
            chat_input.send_keys(Keys.ENTER)

            logger.info("📤 Prompt sent to ChatGPT, waiting for image...")

            # Wait for images (simplified version)
            time.sleep(30)  # Give time for generation

            # Look for generated images
            images = self.browser.driver.find_elements(
                By.CSS_SELECTOR,
                'img[src*="dall-e"], img[src*="oaidalleapiprodscus"], img[alt*="Generated"]'
            )

            image_urls = []
            for img in images:
                src = img.get_attribute('src')
                if src:
                    image_urls.append(src)

            return image_urls

        except Exception as e:
            logger.error(f"❌ Failed to generate with ChatGPT: {e}")
            return []