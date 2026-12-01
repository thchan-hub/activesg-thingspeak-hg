import os
import re
import requests
from playwright.sync_api import sync_playwright

API_KEY = os.environ["THINGSPEAK_API_KEY"]
URL = "https://activesg.gov.sg/gym-pool-crowd"

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"]
        )
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
            locale="en-SG",
            timezone_id="Asia/Singapore"
        )
        page = context.new_page()

        # Use 'domcontentloaded' instead of 'networkidle' so background scripts don't hang
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(6000)

        # If redirected to homepage, navigate directly to the crowd page
        if "gym-pool-crowd" not in page.url:
            print(f"Redirected to {page.url}, navigating to crowd page...")
            page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(6000)

        text = page.inner_text("body")
        browser.close()

    # Check if Hougang ActiveSG Gym shows a percentage or "Closed"
    match = re.search(r"Hougang ActiveSG Gym[\s\S]{0,80}?(\d+%|Closed)", text, re.IGNORECASE)
    if not match:
        print("Current URL:", page.url)
        print("Page preview:\n", text[:1500])
        raise ValueError("Could not find Hougang ActiveSG Gym on the page.")

    status = match.group(1)
    if status.lower() == "closed":
        capacity = 0
        print("Hougang ActiveSG Gym is currently Closed (logging 0%).")
    else:
        capacity = int(status.replace("%", ""))
        print(f"Extracted Hougang ActiveSG Gym capacity: {capacity}%")

    resp = requests.get(
        "https://thingspeak.com",
        params={"api_key": API_KEY, "field1": capacity},
        timeout=15
    )
    resp.raise_for_status()
    print(f"ThingSpeak update successful! Entry ID: {resp.text}")

if __name__ == "__main__":
    main()

