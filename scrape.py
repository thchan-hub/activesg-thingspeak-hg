import time
import datetime
import os
import re
from playwright.sync_api import sync_playwright

TARGET_GYM = "Hougang ActiveSG Gym"
URL = "https://activesg.gov.sg/gym-pool-crowd"

def log_capacity():
    current_hour = datetime.datetime.now().hour
    # Skip tracking loops if the facility is closed overnight (10:00 PM to 7:00 AM)
    if current_hour < 7 or current_hour >= 22:
        print(f"[{datetime.datetime.now()}] Facility is currently closed. Skipping data run.")
        return

    # Launch automated background browser environment
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
            
            # Navigate to the page and wait for full client-side React hydration to complete
            page.goto(URL, timeout=30000)
            page.wait_for_timeout(5000) # Give it 5 seconds to load text parameters fully
            
            # Extract the raw rendered text content from the browser viewport
            body_text = page.locator("body").inner_text()
            browser.close()
            
            # Clean and compress the text array lines
            clean_text = ' '.join(body_text.split())
            
            # Match pattern searching for: "Hougang ActiveSG Gym [any text] XX%"
            pattern = re.compile(rf"{re.escape(TARGET_GYM)}[\s\S]*?(\d{{1,3}})\s*%", re.IGNORECASE)
            match = pattern.search(clean_text)
            
            capacity = "N/A"
            if match:
                capacity = f"{match.group(1)}%"
            else:
                # Broad fallback sweep if naming format orders shuffle sequences
                fallback_match = re.search(r"Hougang[\s\S]{1,100}?(\d{1,3})\s*%", clean_text, re.IGNORECASE)
                if fallback_match:
                    capacity = f"{fallback_match.group(1)}%"

            capacity = int(status.replace("%", ""))
            print(f"Extracted Hougang ActiveSG Gym capacity: {capacity}%")
            
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_entry = f"{timestamp},{capacity}\n"
            
            resp = requests.get(
                url = f"https://api.thingspeak.com/update?api_key={API_KEY}&field1={capacity}",
                #requests.get(url, timeout=15)
                timeout=15
            )
            resp.raise_for_status()
            print(f"ThingSpeak update successful! Entry ID: {resp.text}")

                     
            print(f"Logged successfully: {timestamp} -> {TARGET_GYM}: {capacity}")
            
        except Exception as e:
            print(f"Automated browser event error: {str(e)}")

#print(f"🚀 ActiveSG Fully-Hydrated Browser Tracker engaged for {TARGET_GYM}...")
while True:
    log_capacity()
    time.sleep(5 * 60) # Wait exactly 15 minutes before repeating the tracking loop

