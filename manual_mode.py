#!/usr/bin/env python3
"""Manual browser mode - use your existing logged-in browser."""

print("""
🔧 MANUAL BROWSER MODE

Since captcha is blocking automated browser, let's use manual mode:

1. 🌐 Open Chrome manually
2. 🔐 Go to: https://sora.chatgpt.com/explore/images
3. ✅ Complete login and captcha
4. 📋 Leave browser open
5. 🚀 Run automation in "manual mode"

This will read your prompts and show you exactly what to paste into Sora!
""")

from src.google_sheets import GoogleSheetsManager
from src.config import Config

def manual_mode():
    """Run in manual mode - just fetch prompts for manual use."""
    Config.ensure_directories()

    # Get prompts from Google Sheets
    sheets_manager = GoogleSheetsManager()

    print("📊 Connecting to Google Sheets...")
    if not sheets_manager.authenticate():
        print("❌ Could not connect to Google Sheets")
        return

    prompts = sheets_manager.get_prompts()
    if not prompts:
        print("❌ No prompts found")
        return

    print(f"✅ Found {len(prompts)} prompts!")
    print("\n" + "="*60)
    print("📋 PROMPTS TO USE IN SORA:")
    print("="*60)

    # Show first 10 prompts for manual use
    for i, prompt_data in enumerate(prompts[:10], 1):
        # Find the prompt text
        prompt_text = None
        for key, value in prompt_data.items():
            if key in ['prompt', 'description', 'text'] or (value and len(str(value)) > 10):
                prompt_text = str(value)
                break

        if prompt_text and prompt_text not in ['No prompt text', 'Prompt 1']:
            print(f"\n{i}. {prompt_text}")
            print("-" * 40)

    print(f"\n💡 Copy these prompts into Sora manually!")
    print(f"📊 Total prompts available: {len(prompts)}")

if __name__ == "__main__":
    manual_mode()