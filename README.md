# 🤖 AI Sora Automation for Adobe Stock

> **Automated AI-powered image generation system for Adobe Stock submissions**

## ✨ Features

- 🎨 **Dynamic AI Prompt Generation** - Creates unique, professional prompts automatically
- 📸 **Adobe Stock Optimization** - Ensures 4MP minimum resolution and maximum quality
- 🖼️ **Sora Integration** - Automated browser control for ChatGPT's Sora image generation
- 🎯 **Multiple Categories** - Portraits, Business, Technology, Lifestyle, and Abstract
- 🔄 **Position Tracking** - Resume from where you left off if interrupted
- 📁 **Smart Organization** - Daily folders with timestamped files

## 🚀 Quick Start

1. **Install Dependencies**
   ```bash
   pip install selenium pillow requests opencv-python
   ```

2. **Run the Automation**
   ```bash
   python ai_image_automation.py
   ```

3. **Select Options**
   - Choose image generation service (Sora recommended)
   - Select Adobe Stock processing mode
   - Pick prompt category or mixed
   - Set number of prompts to generate

## 📂 Project Structure

```
├── ai_image_automation.py      # Main automation script
├── core/
│   ├── browser_manager.py      # Browser automation
│   ├── ai_prompt_generator.py  # Dynamic prompt generation
│   └── image_processor.py      # Adobe Stock optimization
└── services/
    ├── sora_service.py         # Sora integration
    └── chatgpt_service.py      # ChatGPT DALL-E integration
```

## 🎨 AI Prompt Categories

- **Portraits** - Professional headshots and people photography
- **Business** - Corporate meetings, teamwork, office scenes
- **Technology** - Gadgets, devices, and tech concepts
- **Lifestyle** - Daily activities, hobbies, wellness
- **Abstract** - Concepts, patterns, artistic compositions

## 📸 Adobe Stock Features

- ✅ **Minimum 4MP Resolution** - Automatically upscales if needed
- ✅ **Maximum Quality JPEG** - Quality=100, no compression
- ✅ **Professional Optimization** - Perfect for stock submission
- ✅ **Unique File Naming** - Organized with timestamps

## 🔧 Technical Requirements

- Python 3.7+
- Chrome/Chromium browser
- Active ChatGPT Plus subscription (for Sora)

## ⚠️ Important Notes

- This tool is for educational and personal use
- Ensure you comply with ChatGPT's Terms of Service
- Review generated images before stock submission
- System designed for Adobe Stock quality standards

---

**Generated with ❤️ for Adobe Stock creators**
