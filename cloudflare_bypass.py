#!/usr/bin/env python3
"""Alternative Cloudflare bypass using different methods."""

import time
import subprocess
import sys

def try_proxy_method():
    """Try using a proxy to bypass Cloudflare."""
    print("""
🌐 CLOUDFLARE BYPASS METHODS

Since the direct approach isn't working, let's try alternatives:

Method 1: Use VPN/Different IP
- Connect to a VPN (changes your IP)
- Try residential IP instead of datacenter IP
- Cloudflare often blocks datacenter IPs

Method 2: Use Different Browser Profile
- Open Chrome manually first
- Log into Sora normally
- Then run automation on same machine

Method 3: Wait Method
- Cloudflare has rate limiting
- Wait 10-15 minutes between attempts
- Try during off-peak hours

Method 4: Mobile User Agent
- Some report success with mobile UA
- Less likely to be flagged as bot

Would you like to try Method 2 (manual login first)?
""")

def manual_login_method():
    """Guide user through manual login method."""
    print("""
🔧 MANUAL LOGIN METHOD

1. Open Chrome manually (not automation)
2. Go to: https://sora.chatgpt.com/explore/images
3. Complete login + captcha successfully
4. Leave browser open
5. Run automation - it will connect to the same session

This bypasses Cloudflare by using your real browser session.

Ready to try this approach?
""")

    confirm = input("Type 'yes' to continue with manual method: ").lower().strip()
    if confirm == 'yes':
        print("\n✅ Open Chrome manually and login to Sora first!")
        print("Then run: python main.py")
        print("The system will detect your existing session.")

if __name__ == "__main__":
    try_proxy_method()
    manual_login_method()