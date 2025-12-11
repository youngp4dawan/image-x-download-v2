# X.com (Twitter) Media Downloader

A powerful standalone tool to download all images from any X.com (Twitter) account by date range.

## ✨ Features

- 🖼️ **Download all images** from any public X.com account
- 📅 **Date range filtering** - Download images from specific years (2006-2025)
- 🔄 **Auto-resume** - Continues from where you left off if interrupted
- 🎠 **Carousel support** - Detects and downloads all images from multi-image posts
- 💾 **Progress tracking** - Saves progress automatically every 50 images
- 📊 **Multiple sessions** - Manage and resume multiple download sessions
- 🚀 **Standalone EXE** - No installation required, works on any Windows PC

## 📋 Requirements

- Windows 10/11
- Google Chrome browser ([Download](https://www.google.com/chrome/))
- Internet connection
- 4GB RAM minimum

> **Note:** Python and ChromeDriver are NOT required - they're included in the EXE!

## 🚀 Quick Start

### 1. Download & Extract
- Download the latest release
- Extract all files to any folder

### 2. Get Twitter/X Cookies
You need to export your X.com login cookies:

**Method 1: Browser Console (Recommended)**
1. Login to [x.com](https://x.com) in Chrome
2. Press `F12` to open Developer Console
3. Go to **Console** tab
4. Paste this code and press Enter:

```javascript
var cookies = document.cookie.split(';').map(function(c) {
    var parts = c.trim().split('=');
    return {
        name: parts[0],
        value: parts.slice(1).join('='),
        domain: '.x.com',
        path: '/',
        secure: true,
        httpOnly: false,
        sameSite: 'None'
    };
});
console.log(JSON.stringify(cookies, null, 2));
```

5. Copy the output (starts with `[` and ends with `]`)
6. Save as `twitter_cookies.json` in the same folder as the EXE

**Method 2: Browser Extension**
- Use a cookie exporter extension (e.g., "Cookie Editor", "EditThisCookie")
- Export cookies from x.com
- Save as `twitter_cookies.json`

### 3. Run the Program
1. Double-click `TwitterDownloader.exe`
2. Wait for ChromeDriver to auto-download (first run only, ~10-20 MB)
3. Follow the prompts:
   - Enter Twitter username (without @)
   - Enter start year (e.g., 2020)
   - Enter end year (e.g., 2023)

### 4. Resume Previous Downloads
When you run the program again:
- It shows all unfinished download sessions
- Choose which one to resume, or start a new download

Example:
```
AVAILABLE SESSIONS:
1. @elonmusk (2020-2023, Last: June 2022, Run: 2025-12-10)
2. @username2 (2019-2021, Last: March 2020, Run: 2025-12-09)
0. Start new session

Enter your choice (0-2):
```

## 📁 Output Structure

```
twitter_downloads/
  @username/
    images/
      2020/
        1_img_xxxxx.jpg
        2_img_xxxxx.jpg
      2021/
        3_img_xxxxx.jpg
        ...
    progress_v2.json      # Resume data
    metadata_v2.json      # Download info
```

## ⚙️ Advanced Usage

### Private Accounts
- You must follow the private account first
- Then export cookies while logged in
- The downloader will use your authenticated session

### Large Downloads
For accounts with thousands of images:
- Split by year: Download 2020-2020, then 2021-2021, etc.
- Progress auto-saves every 50 images
- Safe to interrupt (Ctrl+C) and resume later

### Multiple Accounts
- Run the program
- Choose "0. Start new session" from the menu
- Enter new username and date range

## ⚠️ Common Issues

| Problem | Solution |
|---------|----------|
| "Windows protected your PC" | Click "More info" → "Run anyway" |
| Chrome not found | Install Google Chrome, then restart |
| ChromeDriver error | Delete `C:\Users\[USER]\.wdm` folder, run again |
| Cookies invalid | Export fresh cookies from x.com |
| Download slow | Wait 15-30 min (Twitter rate limit) |
| "No posts found" | Check username, try different years |
| Stuck/frozen | Wait 2-3 min, check "💓 Heartbeat" message |

## 🔧 Technical Details

- **Language:** Python 3.x (compiled to EXE via PyInstaller)
- **Browser:** Chrome automation with Selenium WebDriver
- **Downloads:** Multi-retry with timeout handling
- **Performance:** ~200-500MB RAM, low CPU usage
- **Privacy:** Runs 100% locally, no data sent anywhere

## 📝 Notes

- Don't close the browser window while downloading
- Keep your computer on until download completes
- For very large downloads, consider splitting by year
- The program respects Twitter's rate limits automatically

## 📄 License

This project is for personal use only. Respect Twitter's Terms of Service and don't abuse the API.

## 🤝 Contributing

Issues and pull requests are welcome! Please ensure:
- Code is clean and well-documented
- Test on Windows 10/11
- Follow existing code style

## ⭐ Support

If you find this tool useful, please give it a star! ⭐

---

**Version:** 2.0  
**Last Updated:** December 2025
