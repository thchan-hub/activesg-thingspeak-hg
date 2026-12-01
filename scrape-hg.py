import os
import re
import requests
from playwright.sync_api import sync_playwright

API_KEY = os.environ["THINGSPEAK_API_KEY"]
URL = "https://activesg.gov.sg"

def main():
    with sync_playwright() as p:
        # Launch Chromium with realistic browser settings to avoid 403 blocks
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"]
        )
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        page = context.new_page()
        page.goto(URL, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(5000)  # Wait 5s for dynamic crowd numbers to render

        text = page.inner_text("body")
        browser.close()

    # Search for Hougang ActiveSG Gym followed by percentage
    match = re.search(r"Hougang ActiveSG Gym[\s\S]{0,100}?(\d+)%", text, re.IGNORECASE)
    if not match:
        print("Could not find Hougang ActiveSG Gym capacity. Page preview:")
        print(text[:1000])
        raise ValueError("Capacity percentage not found on page.")

    capacity = int(match.group(1))
    print(f"Extracted Hougang ActiveSG Gym capacity: {capacity}%")

    # Upload to Field 1 of your existing ThingSpeak channel
    resp = requests.get(
        "https://thingspeak.com",
        params={"api_key": API_KEY, "field1": capacity},
        timeout=15
    )
    resp.raise_for_status()
    print(f"ThingSpeak update successful! Entry ID: {resp.text}")

if __name__ == "__main__":
    main()
