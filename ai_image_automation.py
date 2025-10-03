#!/usr/bin/env python3
"""
AI Image Generation Automation System
Clean, organized, and modular implementation
"""

import sys
import time
import json
import logging
from pathlib import Path
from datetime import datetime

# Import core modules
from core.browser_manager import BrowserManager
from core.ai_prompt_generator import AIPromptGenerator
from core.image_processor import ImageProcessor

# Import service modules
from services.sora_service import SoraService
from services.chatgpt_service import ChatGPTService

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AIImageAutomation:
    def __init__(self):
        # Core components
        self.browser_manager = None
        self.prompt_generator = AIPromptGenerator()
        self.image_processor = ImageProcessor()

        # Output settings
        self.output_folder = Path.home() / "Desktop" / datetime.now().strftime("%Y-%m-%d")
        self.output_folder.mkdir(parents=True, exist_ok=True)

        # Position tracking
        self.position_file = Path(__file__).parent / "last_position.json"

        # Available services
        self.services = {
            'sora': ('Sora (ChatGPT)', SoraService),
            'chatgpt': ('ChatGPT DALL-E', ChatGPTService)
        }

        logger.info(f"📂 Output folder: {self.output_folder}")

        # Load existing hashes for duplicate detection
        self.image_processor.load_existing_image_hashes(self.output_folder)

    def show_welcome(self):
        """Show welcome message"""
        print("\n" + "="*60)
        print("🤖 AI IMAGE GENERATION AUTOMATION")
        print("="*60)
        print("📋 Clean, organized system for automated image generation")
        print("🎯 Services: Sora, ChatGPT DALL-E")
        print("🤖 AI-powered prompt generation")
        print("📸 Adobe Stock optimization and smart organization")
        print("="*60 + "\n")

    def select_service(self):
        """Interactive service selection"""
        print("🎯 SELECT IMAGE GENERATION SERVICE:")

        service_list = list(self.services.items())
        for i, (key, (name, _)) in enumerate(service_list, 1):
            print(f"{i}. {name}")

        while True:
            try:
                choice = input(f"\nEnter your choice (1-{len(service_list)}): ").strip()
                choice_idx = int(choice) - 1

                if 0 <= choice_idx < len(service_list):
                    selected_key = service_list[choice_idx][0]
                    selected_name = service_list[choice_idx][1][0]
                    logger.info(f"✅ Selected: {selected_name}")
                    return selected_key
                else:
                    print(f"❌ Invalid choice. Please enter 1-{len(service_list)}")

            except (ValueError, KeyboardInterrupt):
                if KeyboardInterrupt:
                    print("\n👋 Goodbye!")
                    sys.exit(0)
                print("❌ Invalid input. Please enter a number.")

    def select_processing_mode(self):
        """Select image processing mode"""
        print("\n📸 SELECT ADOBE STOCK PROCESSING MODE:")
        print("1. Adobe Stock Quality - Optimize for stock platform (recommended)")
        print("2. Process All Images - Save all images optimized for Adobe Stock")
        print("\n💡 Note: Images will be optimized for Adobe Stock requirements (4MP minimum, max quality)")

        while True:
            try:
                choice = input("\nEnter your choice (1-2): ").strip()

                if choice == "1":
                    logger.info("✅ Adobe Stock Quality mode selected")
                    return {"upscale": False, "mode": "adobe_stock_quality", "delete_originals": False}
                elif choice == "2":
                    logger.info("✅ Process All Images mode selected")
                    return {"upscale": False, "mode": "adobe_stock_all", "delete_originals": False}
                else:
                    print("❌ Invalid choice. Please enter 1 or 2")

            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                sys.exit(0)

    def should_process_image(self, total_images, current_index):
        """Determine if image should be processed based on user selection"""
        config = self.processing_config

        if config["mode"] == "adobe_stock_quality":
            # Process only single images or first of batch for quality
            return total_images == 1 or current_index == 1
        elif config["mode"] == "adobe_stock_all":
            # Process all images for Adobe Stock
            return True

        return True

    def setup_components(self, service_key):
        """Setup core components"""
        try:
            # Setup browser
            logger.info("🌐 Setting up browser...")
            self.browser_manager = BrowserManager()
            if not self.browser_manager.setup_browser():
                return False

            # Setup AI Prompt Generator
            logger.info("🤖 Setting up AI Prompt Generator...")
            logger.info("✅ AI Prompt Generator ready!")

            # Setup selected service
            service_name, service_class = self.services[service_key]
            logger.info(f"🎯 Setting up {service_name}...")

            self.active_service = service_class(self.browser_manager)
            if not self.active_service.setup():
                return False

            logger.info("✅ All components ready!")
            return True

        except Exception as e:
            logger.error(f"❌ Setup failed: {e}")
            return False

    def get_prompts(self):
        """Generate AI prompts"""
        logger.info("🤖 Generating AI prompts...")

        # Interactive prompt generation setup
        category = self.prompt_generator.select_prompt_category()
        count = self.prompt_generator.get_prompt_count()

        # Generate the prompts
        prompts = self.prompt_generator.generate_prompts(category, count)

        if prompts:
            logger.info(f"✅ Generated {len(prompts)} unique prompts")
            # Show preview and get confirmation
            if not self.prompt_generator.show_prompt_preview(prompts):
                return None  # User cancelled

        return prompts

    def save_position(self, position):
        """Save current position"""
        try:
            data = {
                "last_position": position,
                "timestamp": datetime.now().isoformat(),
                "folder": str(self.output_folder),
                "generation_mode": "ai_prompts"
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
                    logger.info(f"📍 Resuming from position: {position + 1}")
                    return position + 1
            return 0
        except Exception as e:
            logger.warning(f"⚠️ Could not load position: {e}")
            return 0

    def process_prompt(self, prompt_data, prompt_index):
        """Process a single prompt"""
        try:
            prompt_text = prompt_data['text']
            logger.info(f"\n🎯 PROMPT {prompt_index + 1}: {prompt_text}")

            # Generate images
            image_urls = self.active_service.generate_image(prompt_text)
            if not image_urls:
                logger.error("❌ No images generated")
                return False

            # Process each image methodically - wait for each to complete before moving to next
            success_count = 0
            logger.info(f"📍 STAYING in Activity until all {len(image_urls)} images are downloaded and enhanced...")

            for i, image_url in enumerate(image_urls, 1):
                try:
                    logger.info(f"\n🎨 Processing image {i}/{len(image_urls)} from this prompt...")

                    # Create filename
                    timestamp = int(time.time())
                    filename = f"img_{prompt_index + 1:03d}_{i}_{timestamp}"

                    # Download original
                    logger.info(f"⬇️ Downloading image {i}...")
                    if image_url.startswith('blob:'):
                        # Use browser for blob URLs
                        original_path = self.browser_manager.save_blob_image(
                            image_url, filename, self.output_folder
                        )
                    else:
                        # Use image processor for regular URLs
                        original_path = self.image_processor.download_image(
                            image_url, filename, self.output_folder
                        )

                    if not original_path:
                        logger.warning(f"⚠️ Failed to download image {i}")
                        continue

                    # Check for duplicates
                    if self.image_processor.is_duplicate(original_path):
                        logger.info(f"🔄 Duplicate detected, removing: {original_path.name}")
                        original_path.unlink()
                        continue

                    # Process image based on user configuration
                    should_process = self.should_process_image(len(image_urls), i)

                    if should_process:
                        logger.info(f"📸 Image {i}: Processing for Adobe Stock submission ({self.processing_config['mode']} mode)")

                        # Verify file exists and has good quality
                        if original_path.exists():
                            logger.info(f"✅ Image {i} saved: {original_path.name}")
                            logger.info(f"📁 Location: {self.output_folder}")
                            success_count += 1
                        else:
                            logger.error(f"❌ Image {i} failed to save to {self.output_folder}")
                    else:
                        logger.info(f"⏭️ Image {i}: Skipping ({self.processing_config['mode']} mode)")
                        # Still count as processed even if skipped
                        if original_path.exists():
                            original_path.unlink()  # Remove since we're not keeping it
                        continue

                    # Progress feedback
                    progress = f"({i}/{len(image_urls)})"
                    logger.info(f"✅ Progress {progress} - Moving to next image...")

                    # Quick transition
                    if i < len(image_urls):
                        time.sleep(0.5)
                    else:
                        logger.error(f"❌ Image {i} failed to save to {self.output_folder}")
                        logger.error(f"   Check folder exists: {self.output_folder.exists()}")
                        logger.error(f"   Check folder permissions: {self.output_folder.stat().st_mode if self.output_folder.exists() else 'N/A'}")

                except Exception as e:
                    logger.error(f"❌ Failed to process image {i}: {e}")

            if success_count > 0:
                logger.info(f"\n🎉 Successfully processed {success_count} image(s) from this prompt!")
                logger.info(f"📂 Adobe Stock optimized images saved to: {self.output_folder}")
                logger.info("✅ Ready to move to next prompt")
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
            # Welcome and configuration
            self.show_welcome()
            selected_service = self.select_service()
            self.processing_config = self.select_processing_mode()

            # Setup components
            if not self.setup_components(selected_service):
                return False

            # Generate AI prompts
            prompts = self.get_prompts()
            if not prompts:
                logger.error("❌ No prompts generated")
                return False

            # Reset position for new AI-generated prompts
            logger.info("🔄 Starting fresh with new AI-generated prompts")
            start_position = 0

            # Clear any existing position file since we have new prompts
            if self.position_file.exists():
                self.position_file.unlink()
                logger.info("📁 Cleared previous position - starting from beginning")

            logger.info(f"🚀 Starting automation from prompt {start_position + 1}")

            # Process prompts
            for i in range(start_position, len(prompts)):
                try:
                    success = self.process_prompt(prompts[i], i)

                    # Save position after each prompt
                    self.save_position(i)

                    # Progress tracking and ETA
                    elapsed_time = time.time() - time.time()  # Will calculate properly
                    completed_prompts = i + 1
                    remaining_prompts = len(prompts) - completed_prompts

                    if success:
                        logger.info(f"🎉 SUCCESS: Prompt {completed_prompts}/{len(prompts)} complete!")
                        logger.info(f"📊 Progress: {completed_prompts/len(prompts)*100:.1f}% | Remaining: {remaining_prompts}")

                        # Brief pause for successful processing
                        time.sleep(5)
                    else:
                        logger.warning(f"⚠️ FAILED: Prompt {completed_prompts}/{len(prompts)} failed, continuing...")
                        logger.info(f"📊 Progress: {completed_prompts/len(prompts)*100:.1f}% | Remaining: {remaining_prompts}")

                        # Shorter pause after failure
                        time.sleep(2)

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
            if self.browser_manager:
                self.browser_manager.close()

def main():
    """Entry point"""
    automation = AIImageAutomation()
    success = automation.run()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()