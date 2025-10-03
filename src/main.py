"""Main application entry point for AI Image Generation Automation."""
import sys
import time
from pathlib import Path
from typing import Dict, List

from .config import Config
from .logger import setup_logger
from .browser_manager import BrowserManager
from .google_sheets import GoogleSheetsManager
from .image_processor import ImageProcessor
from .file_organizer import FileOrganizer

from .services.chatgpt_automation import ChatGPTAutomation
from .services.grok_automation import GrokAutomation
from .services.firefly_automation import FireflyAutomation

logger = setup_logger()

class AIImageAutomation:
    """Main application class for AI image generation automation."""

    def __init__(self):
        self.sheets_manager = GoogleSheetsManager()
        self.image_processor = ImageProcessor()
        self.file_organizer = FileOrganizer()
        self.browser_sessions = {}
        self.automation_services = {}

        # Ensure directories exist
        Config.ensure_directories()

    def show_welcome(self):
        """Show welcome message and system info."""
        print("\n" + "="*60)
        print("🤖 AI IMAGE GENERATION AUTOMATION")
        print("="*60)
        print("📋 Automated workflow for generating Adobe Stock images")
        print("🎯 Services: ChatGPT DALL-E, Grok, Adobe Firefly")
        print("📊 Google Sheets integration for prompt management")
        print("🔍 2x upscaling and smart file organization")
        print("="*60 + "\n")

    def select_services(self) -> List[str]:
        """Interactive service selection."""
        print("🎯 SELECT IMAGE GENERATION SERVICES:")
        print("1. ChatGPT DALL-E")
        print("2. Grok (X.com)")
        print("3. Adobe Firefly")
        print("4. ALL SERVICES")
        print()

        while True:
            try:
                choice = input("Enter your choice (1-4): ").strip()

                if choice == '1':
                    return ['chatgpt']
                elif choice == '2':
                    return ['grok']
                elif choice == '3':
                    return ['firefly']
                elif choice == '4':
                    return ['chatgpt', 'grok', 'firefly']
                else:
                    print("❌ Invalid choice. Please enter 1, 2, 3, or 4.")

            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                sys.exit(0)

    def setup_google_sheets(self) -> bool:
        """Setup and test Google Sheets connection."""
        print("\n📊 SETTING UP GOOGLE SHEETS CONNECTION...")
        print("-" * 40)
        print("📋 Using existing Google Sheets API setup")

        if not self.sheets_manager.test_connection():
            print("\n❌ Google Sheets setup failed!")
            print("💡 Please copy your existing credentials:")
            print("   1. Find your working credentials.json from previous project")
            print("   2. Copy it to: ai-image-automation/config/credentials.json")
            print("   3. Or copy your token.json to: ai-image-automation/config/token.json")
            return False

        print("✅ Google Sheets connection successful!")
        return True

    def setup_browser_sessions(self, selected_services: List[str]) -> bool:
        """Setup browser sessions for selected services."""
        print(f"\n🌐 SETTING UP BROWSER SESSIONS FOR: {', '.join(selected_services).upper()}")
        print("-" * 60)

        service_map = {
            'chatgpt': ('ChatGPT DALL-E', ChatGPTAutomation),
            'grok': ('Grok', GrokAutomation),
            'firefly': ('Adobe Firefly', FireflyAutomation)
        }

        for service in selected_services:
            if service not in service_map:
                continue

            service_name, automation_class = service_map[service]

            try:
                print(f"\n🚀 Setting up {service_name}...")

                # Create browser session
                browser = BrowserManager()
                if not browser.create_driver(service):
                    logger.error(f"Failed to create browser for {service}")
                    continue

                # Create automation instance
                automation = automation_class(browser)

                # Setup service session (includes manual login)
                if automation.setup_session():
                    self.browser_sessions[service] = browser
                    self.automation_services[service] = automation
                    print(f"✅ {service_name} ready!")
                else:
                    print(f"❌ {service_name} setup failed")
                    browser.close()

            except Exception as e:
                logger.error(f"Failed to setup {service}: {e}")
                print(f"❌ {service_name} setup error: {e}")

        success_count = len(self.automation_services)
        print(f"\n🎯 Setup complete: {success_count}/{len(selected_services)} services ready")

        return success_count > 0

    def get_prompts_from_sheets(self) -> List[Dict]:
        """Get prompts from Google Sheets."""
        print("\n📋 FETCHING PROMPTS FROM GOOGLE SHEETS...")
        print("-" * 40)

        prompts = self.sheets_manager.get_prompts()

        if not prompts:
            print("❌ No prompts found in Google Sheets")
            return []

        print(f"✅ Found {len(prompts)} prompts")

        # Show sample prompts
        for i, prompt_data in enumerate(prompts[:3], 1):
            prompt_text = prompt_data.get('prompt', prompt_data.get('description', 'No prompt text'))
            print(f"   {i}. {prompt_text[:60]}...")

        if len(prompts) > 3:
            print(f"   ... and {len(prompts) - 3} more")

        return prompts

    def process_prompts(self, prompts: List[Dict]) -> Dict:
        """Process all prompts through selected services."""
        print(f"\n🎨 STARTING IMAGE GENERATION FOR {len(prompts)} PROMPTS...")
        print("=" * 60)

        session_results = {
            'start_time': time.time(),
            'total_prompts': len(prompts),
            'services_used': list(self.automation_services.keys()),
            'results': []
        }

        for prompt_idx, prompt_data in enumerate(prompts, 1):
            prompt_text = prompt_data.get('prompt', prompt_data.get('description', f'Prompt {prompt_idx}'))

            print(f"\n📝 PROMPT {prompt_idx}/{len(prompts)}: {prompt_text[:60]}...")
            print("-" * 60)

            prompt_result = {
                'prompt_index': prompt_idx,
                'prompt': prompt_text,
                'prompt_data': prompt_data,
                'service_results': {}
            }

            # Process through each service
            for service_name, automation in self.automation_services.items():
                try:
                    print(f"\n🎯 Generating with {service_name.upper()}...")

                    # Generate images
                    image_urls = automation.generate_image(prompt_text)

                    if image_urls:
                        print(f"✅ Generated {len(image_urls)} image(s)")

                        # Download and process images
                        processed_images = self.image_processor.batch_process_images(
                            image_urls,
                            base_filename=f"prompt_{prompt_idx:02d}",
                            output_dir=Config.OUTPUT_DIR / "temp_processing",
                            service_name=service_name
                        )

                        prompt_result['service_results'][service_name] = {
                            'status': 'success',
                            'image_urls': image_urls,
                            'processed_images': processed_images
                        }

                    else:
                        print(f"❌ No images generated")
                        prompt_result['service_results'][service_name] = {
                            'status': 'failed',
                            'error': 'No images generated'
                        }

                except Exception as e:
                    logger.error(f"Error processing prompt with {service_name}: {e}")
                    prompt_result['service_results'][service_name] = {
                        'status': 'error',
                        'error': str(e)
                    }

                # Small delay between services
                time.sleep(5)

            session_results['results'].append(prompt_result)

            # Progress update
            completed = sum(1 for result in session_results['results']
                          if any(sr.get('status') == 'success'
                               for sr in result['service_results'].values()))
            print(f"\n📊 Progress: {completed}/{len(prompts)} prompts completed successfully")

        session_results['end_time'] = time.time()
        session_results['duration'] = session_results['end_time'] - session_results['start_time']

        return session_results

    def finalize_session(self, session_results: Dict):
        """Organize files and generate final report."""
        print("\n📁 FINALIZING SESSION...")
        print("=" * 40)

        # Organize all files
        organization_summary = self.file_organizer.organize_session_results(session_results)

        # Cleanup temp files
        self.file_organizer.cleanup_temp_files()

        # Show final summary
        self.show_final_summary(organization_summary)

        return organization_summary

    def show_final_summary(self, summary: Dict):
        """Show final session summary."""
        print("\n🎉 SESSION COMPLETE!")
        print("=" * 60)
        print(f"📅 Date: {summary['session_date'][:10]}")
        print(f"📋 Prompts processed: {summary['total_prompts']}")
        print(f"✅ Successful: {summary['successful_generations']}")
        print(f"❌ Failed: {summary['failed_generations']}")
        print(f"🖼️  Total images: {summary['total_images']}")
        print(f"🔧 Services used: {', '.join(summary['services_used'])}")
        print(f"📁 Output folder: {summary['daily_folder']}")
        print("=" * 60)

        # Adobe Stock readiness info
        adobe_ready = sum(
            len([f for f in result.get('files', {}).get('by_service', {}).values()
                 for file_info in f.get('files', [])
                 if file_info.get('adobe_stock_ready')])
            for result in summary['organized_files']
        )

        if adobe_ready > 0:
            print(f"🎯 Adobe Stock ready: {adobe_ready} images")
            print("📋 Check upscaled/ folder for enhanced versions")

        print("\n💡 Next steps:")
        print("   1. Review generated images in output folder")
        print("   2. Check metadata files for Adobe Stock submission")
        print("   3. Upload upscaled versions to Adobe Stock")

    def cleanup(self):
        """Clean up browser sessions."""
        print("\n🧹 Cleaning up...")

        for service, browser in self.browser_sessions.items():
            try:
                browser.close()
            except:
                pass

        print("✅ Cleanup complete")

    def run(self):
        """Main application entry point."""
        try:
            # Welcome
            self.show_welcome()

            # Step 1: Select services
            selected_services = self.select_services()

            # Step 2: Setup Google Sheets
            if not self.setup_google_sheets():
                return False

            # Step 3: Setup browser sessions
            if not self.setup_browser_sessions(selected_services):
                print("❌ No services available. Exiting.")
                return False

            # Step 4: Get prompts
            prompts = self.get_prompts_from_sheets()
            if not prompts:
                return False

            # Step 5: Process prompts
            session_results = self.process_prompts(prompts)

            # Step 6: Finalize and organize
            self.finalize_session(session_results)

            return True

        except KeyboardInterrupt:
            print("\n\n⚠️ Process interrupted by user")
            return False

        except Exception as e:
            logger.error(f"Unexpected error in main application: {e}")
            print(f"\n❌ Unexpected error: {e}")
            return False

        finally:
            self.cleanup()


def main():
    """Entry point for command line execution."""
    try:
        app = AIImageAutomation()
        success = app.run()
        sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
        sys.exit(0)

    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"\n💥 Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()