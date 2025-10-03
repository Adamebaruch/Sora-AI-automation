"""Sora image generation service."""
import time
import logging
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

logger = logging.getLogger(__name__)

class SoraService:
    def __init__(self, browser_manager):
        self.browser = browser_manager
        self.is_ready = False

    def setup(self):
        """Setup Sora service"""
        try:
            sora_url = "https://sora.chatgpt.com/explore/images"

            if not self.browser.navigate_to(sora_url):
                return False

            logger.info("🔐 Please complete the following in the browser:")
            logger.info("   1. Log in to your ChatGPT account")
            logger.info("   2. Complete any captcha challenges")
            logger.info("   3. Make sure you can see the Sora interface")
            logger.info("   4. Look for the prompt input field")

            input("Press Enter when you're logged in and can see the Sora interface...")

            # Verify we can see the interface
            time.sleep(5)
            self.browser.driver.refresh()
            time.sleep(5)

            self.is_ready = True
            logger.info("✅ Sora service ready!")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to setup Sora: {e}")
            return False

    def find_prompt_input(self):
        """Find the Sora prompt input field"""
        input_selectors = [
            'textarea[placeholder*="describe"]',
            'textarea[placeholder*="Describe"]',
            'input[placeholder*="describe"]',
            'input[placeholder*="Describe"]',
            'textarea[placeholder*="prompt"]',
            'textarea[placeholder*="image"]',
            'textarea[placeholder*="generate"]',
            'textarea',
            'input[type="text"]',
            '[contenteditable="true"]',
            'div[role="textbox"]'
        ]

        for selector in input_selectors:
            try:
                elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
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
        """Find the generate button"""
        # Try text-based search first
        try:
            buttons = self.browser.driver.find_elements(By.TAG_NAME, 'button')
            for button in buttons:
                button_text = button.text.lower()
                if any(word in button_text for word in ['generate', 'create', 'submit', 'send']):
                    if button.is_displayed() and button.is_enabled():
                        logger.info(f"✅ Found button by text: '{button.text}'")
                        return button
        except:
            pass

        button_selectors = [
            'button[type="submit"]',
            '[data-testid*="generate"]',
            '[data-testid*="submit"]',
            '.generate-btn',
            '.submit-btn'
        ]

        for selector in button_selectors:
            try:
                elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                for element in elements:
                    if element.is_displayed() and element.is_enabled():
                        logger.info(f"✅ Found button: {selector}")
                        return element
            except:
                continue

        logger.warning("⚠️ Could not find generate button, will try Enter key")
        return None

    def submit_prompt(self, prompt_text):
        """Submit prompt to Sora"""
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
                    input_field.send_keys(Keys.ENTER)
                    logger.info("✅ Enter key used")
            else:
                input_field.send_keys(Keys.ENTER)
                logger.info("✅ Enter key used (no button found)")

            return True

        except Exception as e:
            logger.error(f"❌ Failed to submit prompt: {e}")
            return False

    def wait_for_generation(self, timeout=180):
        """Wait for NEW image generation after prompt submission"""
        logger.info("⏳ Waiting for NEW image generation...")

        # First, take snapshot of existing images BEFORE generation
        existing_images = self.get_current_image_urls()
        logger.info(f"📸 Found {len(existing_images)} existing images on page")

        start_time = time.time()
        generation_started = False

        while time.time() - start_time < timeout:
            try:
                # Check for loading/generating indicators first
                loading_selectors = [
                    '.loading', '.generating', '.spinner',
                    '[data-testid*="loading"]', '.progress',
                    '[aria-label*="generating"]', '[aria-label*="Loading"]',
                    '.animate-spin', '[data-loading="true"]'
                ]

                is_loading = False
                for selector in loading_selectors:
                    try:
                        elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                        for element in elements:
                            if element.is_displayed():
                                is_loading = True
                                generation_started = True
                                logger.info("🔄 Generation in progress...")
                                break
                    except:
                        continue

                # If we were loading but now we're not, check for new images
                if generation_started and not is_loading:
                    current_images = self.get_current_image_urls()
                    new_images = [img for img in current_images if img not in existing_images]

                    if new_images:
                        logger.info(f"✅ Found {len(new_images)} newly generated image(s)")
                        return new_images

                # Also check for new images even if no loading indicator
                if time.time() - start_time > 10:  # Give some time for generation to start
                    current_images = self.get_current_image_urls()
                    new_images = [img for img in current_images if img not in existing_images]

                    if new_images:
                        logger.info(f"✅ Found {len(new_images)} newly generated image(s)")
                        return new_images

                time.sleep(3)

            except Exception as e:
                logger.warning(f"⚠️ Error while waiting: {e}")
                time.sleep(3)

        logger.error("⏰ Timeout waiting for generation")
        return []

    def get_current_image_urls(self):
        """Get all current image URLs on the page"""
        image_urls = []
        image_selectors = [
            'img[src*="blob:"]',
            'img[src*="data:image"]',
            'img[src*="openai"]',
            'img[src*="sora"]',
            'img[alt*="generated"]',
            'img[alt*="Generated"]',
            '.generated-image img',
            '.result-image img',
            '[data-testid*="image"] img',
            '[data-testid*="result"] img'
        ]

        for selector in image_selectors:
            try:
                images = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                for img in images:
                    src = img.get_attribute('src')
                    if src and self.is_valid_generated_image(img, src):
                        image_urls.append(src)
            except:
                continue

        return list(set(image_urls))  # Remove duplicates

    def is_valid_generated_image(self, img_element, src):
        """Check if image is a valid generated result (more strict)"""
        try:
            # Check if image is displayed and has reasonable size
            if not img_element.is_displayed():
                return False

            # Check size (skip very small images like icons)
            width = img_element.size.get('width', 0)
            height = img_element.size.get('height', 0)
            if width < 200 or height < 200:
                return False

            # Check src patterns for generated content
            if any(pattern in src for pattern in ['blob:', 'data:image', 'openai', 'sora']):
                return True

            # Check alt text for generated content indicators
            alt = img_element.get_attribute('alt') or ""
            if any(word in alt.lower() for word in ['generated', 'result', 'created', 'sora']):
                return True

            # Check parent elements for generation context
            parent = img_element.find_element(By.XPATH, '..')
            parent_class = parent.get_attribute('class') or ""
            if any(word in parent_class.lower() for word in ['result', 'generated', 'output']):
                return True

            return False

        except:
            return False

    def is_generated_image(self, img_element, src):
        """Legacy method - use is_valid_generated_image instead"""
        return self.is_valid_generated_image(img_element, src)

    def generate_image(self, prompt_text):
        """Streamlined Sora generation - single reliable workflow"""
        if not self.is_ready:
            logger.error("❌ Sora service not ready")
            return []

        logger.info(f"🎨 Starting generation: {prompt_text[:50]}...")

        # Navigate to clean Sora page
        if not self.browser.navigate_to("https://sora.chatgpt.com/explore/images"):
            return []
        time.sleep(2)

        # Submit prompt and wait for generation
        if not self.submit_prompt(prompt_text):
            return []

        # Single reliable completion detection
        if not self.wait_for_generation_simple():
            return []

        # Get images directly from Activity page
        return self.get_generated_images_direct()

    def wait_for_generation_completion(self, timeout=600):
        """Wait for generation to complete - extended version"""
        logger.info("⏳ Waiting for generation to complete...")

        start_time = time.time()
        last_activity_check = 0

        # Wait for generation to complete
        while time.time() - start_time < timeout:
            try:
                # Check for loading/generating indicators
                loading_selectors = [
                    '.loading', '.generating', '.spinner',
                    '[data-testid*="loading"]', '.progress',
                    '[aria-label*="generating"]', '[aria-label*="Loading"]',
                    '.animate-spin', '[data-loading="true"]',
                    'button[disabled]'
                ]

                is_loading = False
                for selector in loading_selectors:
                    try:
                        elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                        for element in elements:
                            if element.is_displayed():
                                is_loading = True
                                logger.info("🔄 Generation in progress...")
                                break
                    except:
                        continue

                # If no loading indicators for 30+ seconds, assume done
                if not is_loading:
                    if time.time() - start_time > 60:  # Give more time
                        logger.info("✅ Generation appears complete (no loading indicators)")
                        return True

                # Every 2 minutes, check Activity page as fallback
                current_time = time.time()
                if current_time - last_activity_check > 120:  # Every 2 minutes
                    logger.info("🔍 Checking Activity page for completed generation...")

                    # Save current URL
                    current_url = self.browser.driver.current_url

                    # Quickly check Activity page
                    try:
                        self.browser.driver.get("https://sora.chatgpt.com/activity")
                        time.sleep(3)

                        # Look for any recent images
                        recent_images = self.browser.driver.find_elements(
                            By.CSS_SELECTOR,
                            'img[src*="blob:"], img[src*="openai"]'
                        )[:3]  # First 3 images

                        if recent_images:
                            logger.info(f"✅ Found {len(recent_images)} recent images in Activity - generation likely complete!")
                            return True

                        # Go back to generation page
                        self.browser.driver.get(current_url)
                        time.sleep(3)

                    except:
                        # If Activity check fails, go back to generation page
                        try:
                            self.browser.driver.get(current_url)
                            time.sleep(3)
                        except:
                            pass

                    last_activity_check = current_time

                time.sleep(15)  # Check every 15 seconds

            except Exception as e:
                logger.warning(f"⚠️ Error while waiting: {e}")
                time.sleep(10)

        logger.error("⏰ Generation timeout after 10 minutes")
        return False

    def access_activity_for_downloads(self):
        """Navigate to Activity page and STAY until all images are processed"""
        try:
            logger.info("🎯 Accessing Activity page and staying until all images are processed...")

            # Try direct navigation to Activity page first
            activity_urls = [
                "https://sora.chatgpt.com/activity",
                "https://chat.openai.com/activity",
                "https://chatgpt.com/activity"
            ]

            activity_accessed = False
            for url in activity_urls:
                try:
                    self.browser.driver.get(url)
                    time.sleep(5)

                    # Check if we're on Activity page
                    if "activity" in self.browser.driver.current_url.lower():
                        logger.info(f"✅ Navigated directly to Activity: {url}")
                        activity_accessed = True
                        break
                except:
                    continue

            # If direct navigation failed, try clicking Activity button
            if not activity_accessed:
                logger.info("🔍 Direct navigation failed, looking for Activity button...")

                # Comprehensive Activity button search
                activity_selectors = [
                    'a[href*="activity"]',
                    'button[aria-label*="Activity"]',
                    'button[title*="Activity"]',
                    'nav a[href*="activity"]',
                    '[data-testid*="activity"]',
                    '.activity-link',
                    '.nav-activity'
                ]

                for selector in activity_selectors:
                    try:
                        elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                        for element in elements:
                            if element.is_displayed() and element.is_enabled():
                                element.click()
                                logger.info(f"✅ Clicked Activity button: {selector}")
                                time.sleep(5)
                                activity_accessed = True
                                break
                        if activity_accessed:
                            break
                    except:
                        continue

                # Try text-based search as last resort
                if not activity_accessed:
                    try:
                        clickable_elements = self.browser.driver.find_elements(
                            By.XPATH,
                            "//a[contains(text(), 'Activity')] | //button[contains(text(), 'Activity')]"
                        )
                        for element in clickable_elements:
                            if element.is_displayed() and element.is_enabled():
                                element.click()
                                logger.info("✅ Clicked Activity by text search")
                                time.sleep(5)
                                activity_accessed = True
                                break
                    except:
                        pass

            if not activity_accessed:
                logger.error("❌ Could not access Activity page")
                return []

            # Stay in Activity and wait for each image to generate individually
            logger.info("📍 STAYING in Activity page, waiting for each image to generate...")
            return self.wait_and_process_images_one_by_one()

        except Exception as e:
            logger.error(f"❌ Failed to access Activity: {e}")
            return []

    def get_recent_activity_images(self):
        """Get only recently generated images from Activity page"""
        try:
            logger.info("🔍 Looking for recent images in Activity...")

            # Wait for Activity page to fully load
            time.sleep(5)

            # Look specifically for recent/today's generated images
            recent_selectors = [
                # Recent activity items
                '.activity-item:first-child img',
                '.recent-generation img',
                '.today img',
                '.activity-row:first-child img',

                # Recent images with good src
                'img[src*="blob:"]',
                'img[src*="openai.com"]',
                'img[src*="oaidalleapiprodscus"]',

                # Activity specific image containers
                '[data-testid*="activity"] img',
                '[data-testid*="recent"] img',
                '.generation-result img'
            ]

            images_found = []

            # Only get the first few images (most recent)
            for selector in recent_selectors:
                try:
                    images = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)[:3]  # Only first 3
                    for img in images:
                        src = img.get_attribute('src')
                        if src and self.is_recent_generated_image(img, src):
                            images_found.append(src)
                            logger.info(f"📸 Found recent image: {src[:60]}...")
                except:
                    continue

            # Remove duplicates and limit to prevent downloading too many
            images_found = list(set(images_found))[:5]  # Max 5 images

            if images_found:
                logger.info(f"✅ Found {len(images_found)} recent image(s) from Activity")
            else:
                logger.warning("⚠️ No recent images found in Activity")

            return images_found

        except Exception as e:
            logger.error(f"❌ Failed to get Activity images: {e}")
            return []

    def is_recent_generated_image(self, img_element, src):
        """Check if image is a recent generated result (very strict)"""
        try:
            # Check if image is displayed and has reasonable size
            if not img_element.is_displayed():
                return False

            # Check size (skip very small images like icons/thumbnails)
            width = img_element.size.get('width', 0)
            height = img_element.size.get('height', 0)
            if width < 150 or height < 150:
                return False

            # Must have valid src patterns for generated content
            valid_patterns = ['blob:', 'openai.com', 'oaidalleapiprodscus', 'data:image']
            if not any(pattern in src for pattern in valid_patterns):
                return False

            # Check if it's in a recent activity context
            parent = img_element.find_element(By.XPATH, '..')
            parent_class = parent.get_attribute('class') or ""
            parent_text = parent.text.lower()

            # Look for recent/today indicators
            recent_indicators = ['recent', 'today', 'activity', 'generated', 'new']
            has_recent_context = any(indicator in parent_class.lower() or indicator in parent_text for indicator in recent_indicators)

            return has_recent_context

        except:
            return False

    def wait_and_process_images_one_by_one(self, max_expected_images=4):
        """Wait for each image to generate individually and process immediately"""
        try:
            logger.info("🎯 Waiting for images to generate one by one...")

            processed_urls = []
            last_image_count = 0
            consecutive_no_new = 0
            max_wait_per_image = 300  # 5 minutes per image

            # Keep checking for new images until we get the expected number or timeout
            while len(processed_urls) < max_expected_images and consecutive_no_new < 10:
                # Wait for Activity page to load/refresh
                time.sleep(10)

                # Get current images in Activity
                current_images = self.get_current_activity_images()
                new_image_count = len(current_images)

                logger.info(f"📊 Activity check: {new_image_count} images found (processed: {len(processed_urls)})")

                # Check if we have new images since last check
                if new_image_count > last_image_count:
                    logger.info(f"🆕 New image detected! (was {last_image_count}, now {new_image_count})")

                    # Process only the newest images we haven't processed yet
                    new_images = current_images[last_image_count:]

                    for i, img_src in enumerate(new_images, last_image_count + 1):
                        logger.info(f"⚡ IMMEDIATELY processing newly generated image {i}...")

                        if img_src not in processed_urls:
                            processed_urls.append(img_src)
                            logger.info(f"✅ Image {i} ready for download: {img_src[:60]}...")

                    last_image_count = new_image_count
                    consecutive_no_new = 0  # Reset counter

                    # If we have some images, don't wait too long for more
                    if len(processed_urls) >= 1:
                        logger.info(f"💡 Have {len(processed_urls)} image(s), will wait briefly for more...")
                        time.sleep(20)  # Brief wait for additional images
                else:
                    consecutive_no_new += 1
                    logger.info(f"⏳ No new images yet... (check {consecutive_no_new}/10)")

                    # If we have at least one image and haven't seen new ones for a while, proceed
                    if len(processed_urls) >= 1 and consecutive_no_new >= 5:
                        logger.info(f"✅ Proceeding with {len(processed_urls)} image(s) - no new images detected")
                        break

            if processed_urls:
                logger.info(f"🎉 Found {len(processed_urls)} image(s) ready for processing")
            else:
                logger.warning("⚠️ No images found in Activity")

            return processed_urls

        except Exception as e:
            logger.error(f"❌ Failed to wait for images: {e}")
            return []

    def get_current_activity_images(self):
        """Get current images from Activity page with less strict filtering"""
        try:
            # Don't refresh immediately - wait a bit first
            time.sleep(5)

            # Then refresh to get latest images
            logger.info("🔄 Refreshing Activity page to check for images...")
            self.browser.driver.refresh()
            time.sleep(5)

            # More comprehensive selectors
            recent_selectors = [
                'img',  # All images first
                'img[src*="blob:"]',
                'img[src*="openai.com"]',
                'img[src*="oaidalleapiprodscus"]',
                'img[src*="dalle"]',
                '.activity-item img',
                '.recent-generation img',
                '[data-testid*="activity"] img',
                '[data-testid*="image"] img',
                'div img',
                'figure img'
            ]

            all_found_images = []
            for selector in recent_selectors:
                try:
                    images = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                    logger.info(f"🔍 Selector '{selector}' found {len(images)} images")

                    for i, img in enumerate(images[:10]):  # Check more images
                        try:
                            src = img.get_attribute('src')
                            if src:
                                # Log what we find for debugging
                                logger.info(f"📸 Image {i+1}: {src[:80]}...")

                                # Less strict filtering - just check basic validity
                                if self.is_valid_activity_image(img, src):
                                    if src not in all_found_images:
                                        all_found_images.append(src)
                                        logger.info(f"✅ Added valid image {i+1}")
                                else:
                                    logger.info(f"❌ Filtered out image {i+1} (failed validity check)")
                        except Exception as img_error:
                            logger.warning(f"⚠️ Error checking image {i+1}: {img_error}")
                            continue

                except Exception as selector_error:
                    logger.warning(f"⚠️ Error with selector '{selector}': {selector_error}")
                    continue

            logger.info(f"📊 Total images found across all selectors: {len(all_found_images)}")

            # If we found no images with strict filtering, try again with no filtering
            if not all_found_images:
                logger.warning("⚠️ No images found with filtering, trying without filters...")

                # Try the most basic approach - just get any img with a src
                try:
                    all_images = self.browser.driver.find_elements(By.CSS_SELECTOR, 'img')
                    logger.info(f"🔍 Found {len(all_images)} total images on page")

                    fallback_images = []
                    for i, img in enumerate(all_images[:20]):  # Check first 20
                        try:
                            src = img.get_attribute('src')
                            if src and len(src) > 20:  # Very basic check
                                fallback_images.append(src)
                                logger.info(f"📸 Fallback image {i+1}: {src[:60]}...")
                                if len(fallback_images) >= 3:  # Get max 3 images
                                    break
                        except:
                            continue

                    if fallback_images:
                        logger.info(f"✅ Found {len(fallback_images)} images with fallback method")
                        return fallback_images

                except Exception as fallback_error:
                    logger.error(f"❌ Fallback method failed: {fallback_error}")

            return all_found_images[:5]  # Max 5 images

        except Exception as e:
            logger.error(f"❌ Failed to get current Activity images: {e}")
            return []

    def is_valid_activity_image(self, img_element, src):
        """Less strict validation for Activity images"""
        try:
            # Basic checks only
            if not src or len(src) < 10:
                return False

            # Skip data URLs and very small images
            if src.startswith('data:image') and len(src) < 1000:
                return False

            # Check if image has reasonable dimensions
            try:
                width = img_element.size.get('width', 0)
                height = img_element.size.get('height', 0)
                if width < 50 or height < 50:
                    return False
            except:
                pass  # If we can't get size, still allow it

            # Allow blob URLs and openai URLs
            if any(pattern in src for pattern in ['blob:', 'openai.com', 'dalle', 'oaidalleapiprodscus']):
                return True

            # Allow if it's displayed and seems like a content image
            try:
                if img_element.is_displayed():
                    return True
            except:
                pass

            return False

        except Exception as e:
            logger.warning(f"⚠️ Error validating image: {e}")
            return False

    def verify_image_element(self, img_element):
        """Verify image element is still valid and accessible"""
        try:
            # Check if element is still displayed
            if not img_element.is_displayed():
                return False

            # Check if src is still valid
            src = img_element.get_attribute('src')
            if not src or len(src) < 10:
                return False

            # Check size is reasonable
            width = img_element.size.get('width', 0)
            height = img_element.size.get('height', 0)
            if width < 100 or height < 100:
                return False

            return True

        except:
            return False

    def wait_for_generation_simple(self, timeout=300):
        """Single, simple generation completion detection"""
        logger.info("⏳ Waiting for generation...")

        start_time = time.time()
        button_was_disabled = False

        while time.time() - start_time < timeout:
            try:
                # Check if generate button is disabled (generation in progress)
                generate_buttons = self.browser.driver.find_elements(By.XPATH, "//button[contains(text(), 'Create') or contains(text(), 'Generate')]")

                for button in generate_buttons:
                    if not button.is_enabled():
                        button_was_disabled = True
                        logger.info("🔄 Generation in progress...")
                        time.sleep(10)
                        break
                    elif button_was_disabled and button.is_enabled():
                        # Button was disabled, now enabled - generation complete
                        logger.info("✅ Generation complete!")
                        time.sleep(5)  # Wait for images to appear
                        return True

                # If we haven't seen disabled button yet, keep checking
                if not button_was_disabled:
                    time.sleep(5)
                    continue

            except Exception as e:
                logger.warning(f"⚠️ Generation check error: {e}")
                time.sleep(5)

        logger.warning("⚠️ Generation timeout, checking Activity anyway")
        return True  # Proceed to check Activity even if uncertain

    def get_generated_images_direct(self):
        """Get images directly from Activity page - no complex navigation"""
        try:
            logger.info("📋 Checking Activity for generated images...")

            # Go directly to Activity page
            self.browser.driver.get("https://sora.chatgpt.com/activity")
            time.sleep(5)

            # Get images from the most recent activity item
            image_selectors = [
                '.activity-item:first-child img',
                'img[src*="blob:"]',
                'img[src*="openai.com"]',
                'img[src*="dalle"]',
                'img'  # Fallback
            ]

            found_images = []
            for selector in image_selectors:
                try:
                    images = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)[:3]  # Max 3

                    for img in images:
                        src = img.get_attribute('src')
                        if src and len(src) > 20:
                            # Basic validation
                            if any(pattern in src for pattern in ['blob:', 'openai.com', 'dalle']) or len(found_images) == 0:
                                if src not in found_images:
                                    found_images.append(src)
                                    logger.info(f"✅ Found image: {src[:60]}...")
                except:
                    continue

                if found_images:  # If we found images, stop looking
                    break

            if found_images:
                logger.info(f"🎉 Found {len(found_images)} images from generation")
            else:
                logger.warning("⚠️ No images found in Activity")

            return found_images

        except Exception as e:
            logger.error(f"❌ Failed to get images from Activity: {e}")
            return []

    def wait_for_real_generation_completion(self, timeout=600):
        """Wait for the actual generation to complete, not just prompt submission"""
        logger.info("⏳ Waiting for REAL generation to finish...")

        start_time = time.time()

        # Wait for generation to actually complete
        while time.time() - start_time < timeout:
            try:
                # Check if generation is still in progress
                loading_selectors = [
                    '.loading', '.generating', '.spinner', '.animate-spin',
                    '[data-testid*="loading"]', '[aria-label*="generating"]',
                    'button[disabled]', '[data-loading="true"]'
                ]

                is_loading = False
                for selector in loading_selectors:
                    try:
                        elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                        for element in elements:
                            if element.is_displayed():
                                is_loading = True
                                break
                    except:
                        continue

                if is_loading:
                    logger.info("🔄 Still generating... waiting longer...")
                    time.sleep(15)  # Check less frequently for real completion
                    continue

                # If no loading indicators for extended time, check Activity
                if time.time() - start_time > 60:  # After 1 minute
                    logger.info("🔍 Checking if generation appeared in Activity...")

                    # Quick check of Activity page
                    current_url = self.browser.driver.current_url
                    try:
                        self.browser.driver.get("https://sora.chatgpt.com/activity")
                        time.sleep(3)

                        # Look for any recent activity items
                        activity_items = self.browser.driver.find_elements(
                            By.CSS_SELECTOR,
                            '.activity-item, [data-testid*="activity"], .generation-result'
                        )

                        if len(activity_items) > 0:
                            logger.info(f"✅ Found {len(activity_items)} activity items - generation complete!")
                            return True

                        # Go back to original page
                        self.browser.driver.get(current_url)
                        time.sleep(3)

                    except:
                        try:
                            self.browser.driver.get(current_url)
                            time.sleep(3)
                        except:
                            pass

                time.sleep(10)

            except Exception as e:
                logger.warning(f"⚠️ Error while waiting: {e}")
                time.sleep(10)

        logger.error("⏰ Real generation timeout")
        return False

    def clear_old_images_from_output_folder(self):
        """Delete old images from output folder before processing new ones"""
        try:
            from pathlib import Path
            import os

            # Get today's output folder
            from datetime import datetime
            today_folder = Path.home() / "Desktop" / datetime.now().strftime("%Y-%m-%d")

            if not today_folder.exists():
                logger.info("📁 Output folder doesn't exist yet, nothing to clear")
                return

            # Get all image files
            image_files = list(today_folder.glob("*.jpg")) + list(today_folder.glob("*.png"))

            if image_files:
                logger.info(f"🗑️ Deleting {len(image_files)} old images from {today_folder}")

                for img_file in image_files:
                    try:
                        os.remove(img_file)
                        logger.info(f"✅ Deleted: {img_file.name}")
                    except Exception as e:
                        logger.warning(f"⚠️ Failed to delete {img_file.name}: {e}")

                logger.info("🗑️ Old images cleared!")
            else:
                logger.info("📁 No old images to clear")

        except Exception as e:
            logger.error(f"❌ Failed to clear old images: {e}")

    def access_specific_generation_folder(self):
        """Navigate to Activity and click on the most recent generation folder"""
        try:
            logger.info("🎯 Accessing Activity and finding the latest generation...")

            # Navigate to Activity page
            self.browser.driver.get("https://sora.chatgpt.com/activity")
            time.sleep(5)

            # Look for the most recent generation (first item)
            activity_selectors = [
                '.activity-item:first-child',
                '[data-testid*="activity"]:first-child',
                '.generation-result:first-child',
                'div[role="button"]:first-child'
            ]

            clicked_folder = False
            for selector in activity_selectors:
                try:
                    elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                    for element in elements:
                        if element.is_displayed() and element.is_enabled():
                            element.click()
                            logger.info(f"✅ Clicked on latest generation folder: {selector}")
                            clicked_folder = True
                            time.sleep(3)
                            break
                    if clicked_folder:
                        break
                except:
                    continue

            if not clicked_folder:
                logger.warning("⚠️ Could not click on specific generation folder, trying to get images from Activity page")

            # Now get images from within this specific generation
            return self.get_images_from_current_generation()

        except Exception as e:
            logger.error(f"❌ Failed to access specific generation folder: {e}")
            return []

    def get_images_from_current_generation(self):
        """Get images from the currently opened generation"""
        try:
            logger.info("🔍 Getting images from current generation...")

            # Wait for content to load
            time.sleep(5)

            # Look for images in the current view
            image_selectors = [
                'img[src*="blob:"]',
                'img[src*="openai.com"]',
                'img[src*="dalle"]',
                '.generation-image img',
                '.result-image img',
                'img'
            ]

            found_images = []
            for selector in image_selectors:
                try:
                    images = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                    logger.info(f"🔍 Selector '{selector}' found {len(images)} images")

                    for i, img in enumerate(images[:5]):  # Max 5
                        try:
                            src = img.get_attribute('src')
                            if src and len(src) > 20:
                                # Check if this looks like a generated image
                                if any(pattern in src for pattern in ['blob:', 'openai.com', 'dalle']):
                                    if src not in found_images:
                                        found_images.append(src)
                                        logger.info(f"✅ Found generation image {len(found_images)}: {src[:60]}...")
                        except:
                            continue
                except:
                    continue

            if found_images:
                logger.info(f"🎉 Found {len(found_images)} images from this generation!")
            else:
                logger.warning("⚠️ No images found in current generation")

            return found_images

        except Exception as e:
            logger.error(f"❌ Failed to get images from current generation: {e}")
            return []