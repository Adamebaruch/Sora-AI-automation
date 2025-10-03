#!/usr/bin/env python3
"""
COMPLETE Sora Image Generation Automation
- Uses existing Google Sheets API setup
- Automates Sora prompt submission and image generation
- Downloads, upscales 1.5x, and saves to today's folder
"""

import sys
import time
import json
import shutil
from pathlib import Path
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import gspread
from google.oauth2.service_account import Credentials
from PIL import Image, ImageEnhance
import requests
import hashlib
import logging
import tempfile

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SoraImageAutomation:
    def __init__(self):
        self.driver = None
        self.sheets_client = None
        self.downloads_folder = Path.home() / "Downloads"
        self.todays_folder = Path.home() / "Desktop" / datetime.now().strftime("%Y-%m-%d")
        self.todays_folder.mkdir(exist_ok=True)
        self.position_file = Path(__file__).parent / "last_position.json"
        self.image_hashes = set()
        self.downloaded_urls = set()

        logger.info(f"📂 TODAY'S FOLDER: {self.todays_folder}")
        self.load_existing_image_hashes()

    def load_existing_image_hashes(self):
        """Load hashes of existing images to prevent duplicates"""
        try:
            existing_images = list(self.todays_folder.glob("*.jpg"))
            for img_path in existing_images:
                try:
                    img_hash = self.get_image_hash(img_path)
                    self.image_hashes.add(img_hash)
                except:
                    continue
            logger.info(f"🔍 Loaded {len(self.image_hashes)} existing image hashes")
        except Exception as e:
            logger.warning(f"⚠️ Could not load existing hashes: {e}")

    def get_image_hash(self, image_path):
        """Get hash of an image for duplicate detection"""
        try:
            with Image.open(image_path) as img:
                img = img.convert('L').resize((32, 32))
                img_bytes = img.tobytes()
                return hashlib.md5(img_bytes).hexdigest()
        except Exception as e:
            logger.warning(f"⚠️ Could not hash {image_path}: {e}")
            return str(time.time())

    def save_position(self, position):
        """Save current position"""
        try:
            data = {
                "last_position": position,
                "timestamp": datetime.now().isoformat(),
                "folder": str(self.todays_folder)
            }
            with open(self.position_file, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info(f"💾 Saved position: {position + 1}")
        except Exception as e:
            logger.warning(f"⚠️ Could not save position: {e}")

    def load_position(self):
        """Load last position"""
        try:
            if self.position_file.exists():
                with open(self.position_file, 'r') as f:
                    data = json.load(f)
                    position = data.get("last_position", 0)
                    logger.info(f"📍 Found saved position: {position + 1}")
                    return position + 1
            return 0
        except Exception as e:
            logger.warning(f"⚠️ Could not load position: {e}")
            return 0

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

            # Set download preferences
            download_dir = self.downloads_folder
            prefs = {
                "download.default_directory": str(download_dir),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": True
            }
            options.add_experimental_option("prefs", prefs)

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

            logger.info("✅ Browser setup complete with maximum stealth")
            return True

        except Exception as e:
            logger.error(f"❌ Browser setup failed: {e}")
            return False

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

    def navigate_to_sora(self):
        """Navigate to Sora and handle authentication"""
        try:
            sora_url = "https://sora.chatgpt.com/explore/images"
            logger.info(f"🌐 Navigating to Sora: {sora_url}")

            self.driver.get(sora_url)
            time.sleep(10)  # Wait for page load

            logger.info("🔐 Please complete the following in the browser:")
            logger.info("   1. Log in to your ChatGPT account")
            logger.info("   2. Complete any captcha challenges")
            logger.info("   3. Make sure you can see the Sora interface")
            logger.info("   4. Look for the prompt input field")

            input("Press Enter when you're logged in and can see the Sora interface...")

            # Verify we can see the interface
            time.sleep(5)
            self.driver.refresh()
            time.sleep(5)

            logger.info("✅ Sora interface ready!")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to navigate to Sora: {e}")
            return False

    def find_prompt_input(self):
        """Find the Sora prompt input field using multiple strategies"""
        input_selectors = [
            # Sora-specific selectors
            'textarea[placeholder*="describe"]',
            'textarea[placeholder*="Describe"]',
            'input[placeholder*="describe"]',
            'input[placeholder*="Describe"]',
            'textarea[placeholder*="prompt"]',
            'textarea[placeholder*="image"]',
            'textarea[placeholder*="generate"]',
            # Generic selectors
            'textarea',
            'input[type="text"]',
            '[contenteditable="true"]',
            'div[role="textbox"]'
        ]

        for selector in input_selectors:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for element in elements:
                    try:
                        if (element.is_displayed() and
                            element.is_enabled() and
                            element.size['width'] > 100 and
                            element.size['height'] > 20):
                            logger.info(f"✅ Found input field: {selector}")
                            return element
                    except:
                        continue
            except:
                continue

        logger.error("❌ Could not find prompt input field")
        return None

    def find_generate_button(self):
        """Find the generate/submit button"""
        button_selectors = [
            'button[type="submit"]',
            'button:contains("Generate")',
            'button:contains("Create")',
            'button:contains("Submit")',
            '[data-testid*="generate"]',
            '[data-testid*="submit"]',
            '.generate-btn',
            '.submit-btn'
        ]

        # Try text-based search first
        try:
            buttons = self.driver.find_elements(By.TAG_NAME, 'button')
            for button in buttons:
                button_text = button.text.lower()
                if any(word in button_text for word in ['generate', 'create', 'submit', 'send']):
                    if button.is_displayed() and button.is_enabled():
                        logger.info(f"✅ Found button by text: '{button.text}'")
                        return button
        except:
            pass

        # Try specific selectors
        for selector in button_selectors:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for element in elements:
                    if element.is_displayed() and element.is_enabled():
                        logger.info(f"✅ Found button: {selector}")
                        return element
            except:
                continue

        logger.warning("⚠️ Could not find generate button, will try Enter key")
        return None

    def submit_prompt(self, prompt_text):
        """Submit a prompt to Sora"""
        try:
            logger.info(f"🎯 Submitting prompt: {prompt_text[:60]}...")

            # Find input field
            input_field = self.find_prompt_input()
            if not input_field:
                return False

            # Clear and enter prompt
            try:
                input_field.clear()
                time.sleep(1)
                input_field.send_keys(prompt_text)
                time.sleep(2)
                logger.info("✅ Prompt entered")
            except Exception as e:
                logger.error(f"❌ Failed to enter prompt: {e}")
                return False

            # Try to submit
            generate_button = self.find_generate_button()
            if generate_button:
                try:
                    generate_button.click()
                    logger.info("✅ Generate button clicked")
                except:
                    # Fallback to Enter key
                    input_field.send_keys(Keys.ENTER)
                    logger.info("✅ Enter key used")
            else:
                # Use Enter key as fallback
                input_field.send_keys(Keys.ENTER)
                logger.info("✅ Enter key used (no button found)")

            return True

        except Exception as e:
            logger.error(f"❌ Failed to submit prompt: {e}")
            return False

    def wait_for_generation(self, timeout=180):
        """Wait for image generation to complete"""
        logger.info("⏳ Waiting for image generation...")
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                # Look for generated images
                image_selectors = [
                    'img[src*="blob:"]',
                    'img[src*="data:image"]',
                    'img[alt*="generated"]',
                    'img[alt*="Generated"]',
                    'img[src*="openai"]',
                    'img[src*="sora"]',
                    '.generated-image img',
                    '.result-image img',
                    '[data-testid*="image"] img'
                ]

                images_found = []
                for selector in image_selectors:
                    try:
                        images = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for img in images:
                            src = img.get_attribute('src')
                            if src and self.is_generated_image(img, src):
                                images_found.append(src)
                    except:
                        continue

                # Remove duplicates
                images_found = list(set(images_found))

                if images_found:
                    logger.info(f"✅ Found {len(images_found)} generated image(s)")
                    return images_found

                # Check for loading indicators
                loading_selectors = [
                    '.loading',
                    '.generating',
                    '.spinner',
                    '[data-testid*="loading"]',
                    '.progress'
                ]

                is_loading = False
                for selector in loading_selectors:
                    try:
                        elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for element in elements:
                            if element.is_displayed():
                                is_loading = True
                                break
                    except:
                        continue

                if is_loading:
                    logger.info("🔄 Still generating...")

                time.sleep(5)

            except Exception as e:
                logger.warning(f"⚠️ Error while waiting: {e}")
                time.sleep(3)

        logger.error("⏰ Timeout waiting for generation")
        return []

    def is_generated_image(self, img_element, src):
        """Check if image is likely a generated result"""
        try:
            # Check size (skip very small images)
            width = img_element.size.get('width', 0)
            height = img_element.size.get('height', 0)
            if width < 150 or height < 150:
                return False

            # Check src patterns
            if any(pattern in src for pattern in ['blob:', 'data:image', 'openai', 'sora']):
                return True

            # Check alt text
            alt = img_element.get_attribute('alt') or ""
            if any(word in alt.lower() for word in ['generated', 'result', 'created']):
                return True

            return True

        except:
            return True

    def download_image(self, image_url, filename):
        """Download image from URL"""
        try:
            if image_url.startswith('data:image'):
                return self.save_data_url_image(image_url, filename)
            elif image_url.startswith('blob:'):
                return self.save_blob_image(image_url, filename)
            else:
                # Regular HTTP URL
                response = requests.get(image_url, timeout=30, headers={
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
                })
                response.raise_for_status()

                filepath = self.todays_folder / f"{filename}.jpg"
                with open(filepath, 'wb') as f:
                    f.write(response.content)

                logger.info(f"✅ Downloaded: {filepath}")
                return filepath

        except Exception as e:
            logger.error(f"❌ Failed to download {image_url}: {e}")
            return None

    def save_data_url_image(self, data_url, filename):
        """Save data URL image"""
        try:
            import base64
            header, data = data_url.split(',', 1)
            image_data = base64.b64decode(data)

            filepath = self.todays_folder / f"{filename}.jpg"
            with open(filepath, 'wb') as f:
                f.write(image_data)

            logger.info(f"✅ Saved data URL image: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"❌ Failed to save data URL: {e}")
            return None

    def save_blob_image(self, blob_url, filename):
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
                return self.save_data_url_image(data_url, filename)

        except Exception as e:
            logger.error(f"❌ Failed to save blob image: {e}")

        return None

    def upscale_image(self, image_path, factor=1.5):
        """Upscale image by specified factor"""
        try:
            with Image.open(image_path) as img:
                # Convert to RGB if needed
                if img.mode != 'RGB':
                    img = img.convert('RGB')

                # Calculate new dimensions
                original_width, original_height = img.size
                new_width = int(original_width * factor)
                new_height = int(original_height * factor)

                # Upscale using Lanczos resampling
                upscaled = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

                # Apply slight sharpening
                enhancer = ImageEnhance.Sharpness(upscaled)
                upscaled = enhancer.enhance(1.1)

                # Save upscaled version
                upscaled_path = image_path.parent / f"{image_path.stem}_upscaled.jpg"
                upscaled.save(upscaled_path, format='JPEG', quality=95, optimize=True)

                logger.info(f"✅ Upscaled {original_width}x{original_height} → {new_width}x{new_height}")
                return upscaled_path

        except Exception as e:
            logger.error(f"❌ Failed to upscale {image_path}: {e}")
            return None

    def process_prompt(self, prompt_data, prompt_index):
        """Process a single prompt"""
        try:
            prompt_text = prompt_data['text']
            logger.info(f"\n🎯 PROMPT {prompt_index + 1}: {prompt_text}")

            # Submit prompt
            if not self.submit_prompt(prompt_text):
                logger.error("❌ Failed to submit prompt")
                return False

            # Wait for generation
            image_urls = self.wait_for_generation()
            if not image_urls:
                logger.error("❌ No images generated")
                return False

            # Download and process each image
            success_count = 0
            for i, image_url in enumerate(image_urls, 1):
                try:
                    # Create filename
                    timestamp = int(time.time())
                    filename = f"sora_{prompt_index + 1:03d}_{i}_{timestamp}"

                    # Download original
                    original_path = self.download_image(image_url, filename)
                    if not original_path:
                        continue

                    # Check for duplicates
                    img_hash = self.get_image_hash(original_path)
                    if img_hash in self.image_hashes:
                        logger.info(f"🔄 Duplicate image detected, skipping")
                        original_path.unlink()  # Delete duplicate
                        continue

                    self.image_hashes.add(img_hash)

                    # Upscale image
                    upscaled_path = self.upscale_image(original_path, factor=1.5)
                    if upscaled_path:
                        logger.info(f"✅ Saved: {original_path.name} + {upscaled_path.name}")
                        success_count += 1
                    else:
                        logger.info(f"✅ Saved: {original_path.name} (upscaling failed)")
                        success_count += 1

                except Exception as e:
                    logger.error(f"❌ Failed to process image {i}: {e}")

            if success_count > 0:
                logger.info(f"🎉 Successfully processed {success_count} image(s)")
                return True
            else:
                logger.error("❌ No images were successfully processed")
                return False

        except Exception as e:
            logger.error(f"❌ Failed to process prompt: {e}")
            return False

    def run(self):
        """Main automation run"""
        try:
            logger.info("🚀 Starting Sora Image Automation")

            # Setup
            if not self.setup_browser():
                return False

            if not self.setup_sheets():
                return False

            # Get prompts
            prompts = self.get_prompts()
            if not prompts:
                return False

            # Navigate to Sora
            if not self.navigate_to_sora():
                return False

            # Load starting position
            start_position = self.load_position()
            if start_position >= len(prompts):
                logger.info("✅ All prompts completed!")
                return True

            # Process prompts
            for i in range(start_position, len(prompts)):
                try:
                    success = self.process_prompt(prompts[i], i)

                    # Save position after each prompt
                    self.save_position(i)

                    if success:
                        logger.info(f"✅ Completed prompt {i + 1}/{len(prompts)}")
                    else:
                        logger.warning(f"⚠️ Failed prompt {i + 1}/{len(prompts)}, continuing...")

                    # Brief pause between prompts
                    time.sleep(10)

                except KeyboardInterrupt:
                    logger.info("⚠️ Interrupted by user")
                    break
                except Exception as e:
                    logger.error(f"❌ Error processing prompt {i + 1}: {e}")
                    continue

            logger.info("🎉 Automation completed!")
            return True

        except Exception as e:
            logger.error(f"❌ Automation failed: {e}")
            return False

        finally:
            if self.driver:
                self.driver.quit()

if __name__ == "__main__":
    automation = SoraImageAutomation()
    success = automation.run()
    sys.exit(0 if success else 1)