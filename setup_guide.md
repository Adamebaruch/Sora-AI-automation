# AI Image Generation Automation - Setup Guide

## 🚀 Quick Start

### 1. Install Dependencies
```bash
cd ai-image-automation
pip install -r requirements.txt
```

### 2. Set Up Google Sheets API
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Google Sheets API
4. Create credentials (OAuth 2.0 Client ID)
5. Download credentials.json and place in `config/` folder

### 3. Configure Environment
```bash
cp config/.env.example .env
# Edit .env with your settings
```

### 4. Prepare Your Google Sheet
Create a spreadsheet with columns like:
- `prompt` or `description`: Your image generation prompts
- Any other columns you want (they'll be included in metadata)

### 5. Run the Application
```bash
python main.py
```

## 📋 How It Works

### Step 1: Service Selection
Choose which AI services to use:
- **ChatGPT DALL-E**: Free tier with manual login
- **Grok**: X.com account required
- **Adobe Firefly**: Free tier with Adobe account
- **ALL**: Use all services for each prompt

### Step 2: Manual Login
- Browser windows will open for each service
- Log in manually to each service
- Press Enter to continue when ready

### Step 3: Automated Processing
- Reads prompts from your Google Sheet
- Generates images through selected services
- Downloads and validates all images
- Applies 2x upscaling to enhance quality
- Organizes files into daily folders

## 📁 Output Structure

```
outputs/YYYY-MM-DD/
├── originals/          # Original downloaded images
├── upscaled/           # 2x upscaled versions (Adobe Stock ready)
├── by_service/         # Organized by generation service
│   ├── chatgpt/
│   ├── grok/
│   └── firefly/
├── metadata/           # JSON files with generation details
└── session_summary.json # Overall session statistics
```

## 🎯 Adobe Stock Preparation

The system automatically:
- ✅ Upscales images to higher resolution
- ✅ Generates Adobe Stock metadata (titles, keywords, categories)
- ✅ Creates proper filenames
- ✅ Organizes files for easy submission

## ⚙️ Configuration

### Environment Variables (.env)
```bash
# Google Sheets
GOOGLE_SHEETS_CREDENTIALS_PATH=config/credentials.json
SPREADSHEET_ID=your_sheet_id_here
WORKSHEET_NAME=Prompts

# Output Settings
OUTPUT_BASE_DIR=outputs
UPSCALE_FACTOR=2
IMAGE_QUALITY=95

# Browser Settings
HEADLESS_MODE=false
BROWSER_TIMEOUT=30
```

### Google Sheet Format
| prompt | category | style | notes |
|--------|----------|-------|--------|
| A beautiful sunset over mountains | Nature | Realistic | For Adobe Stock |
| Modern office workspace | Business | Clean | High resolution needed |

## 🔧 Troubleshooting

### Google Sheets Issues
- Ensure credentials.json is in config/ folder
- Check spreadsheet ID in .env file
- Verify sheet is shared or accessible to your account

### Browser Issues
- Update Chrome to latest version
- Try running with `HEADLESS_MODE=false` for debugging
- Check browser logs in logs/ folder

### Image Generation Issues
- Services may have rate limits
- Some services require premium accounts for API access
- Manual login sessions may expire

### Common Errors
```bash
# Chrome driver issues
pip install --upgrade selenium webdriver-manager

# Google API issues
pip install --upgrade google-auth google-auth-oauthlib

# Image processing issues
pip install --upgrade Pillow
```

## 🛠️ Advanced Usage

### Custom Upscaling
Modify `UPSCALE_FACTOR` in .env:
- `2` = 2x upscaling (recommended)
- `3` = 3x upscaling (larger files)
- `4` = 4x upscaling (very large files)

### Batch Processing
The system supports unlimited prompts from your Google Sheet.

### Session Recovery
If interrupted, previous images remain in daily folders.

## 📞 Support

For issues:
1. Check logs in `logs/` folder
2. Review this setup guide
3. Ensure all dependencies are installed
4. Verify manual login works for each service

## 🎉 Success Metrics

Target results:
- ✅ 100% prompt processing
- ✅ 2x image enhancement
- ✅ Adobe Stock ready files
- ✅ Automated daily organization