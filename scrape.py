import os
import re
import requests
from seleniumbase import SB

API_KEY = os.environ["THINGSPEAK_API_KEY"].strip()
URL = "https://activesg.gov.sg"

def main():
    text = ""
    current_url = ""

    # Use the exact original single-page open that extracted 36%
    with SB(uc=True, headed=True, locale_code="en-SG") as sb:
        for attempt in range(1, 4):
            sb.uc_open_with_reconnect(URL, reconnect_time=6)
            sb.sleep(6)

            source = sb.get_page_source().lower()
            if "security verification" in source or "just a moment" in source:
                print(f"Attempt {attempt}: Waiting for Cloudflare check...")
                sb.uc_gui_click_captcha()
                sb.sleep(8)

            text = sb.get_text("body")
            current_url = sb.get_current_url()

            if "hougang activesg gym" in text.lower():
                break

    match = re.search(r"Hougang ActiveSG Gym[\s\S]{0,80}?(\d+%|Closed)", text, re.IGNORECASE)
    if not match:
        print("Current URL:", current_url)
        print("Page preview:\n", text[:1500])
        raise ValueError("Could not find Hougang ActiveSG Gym on the page.")

    status = match.group(1)
    capacity = 0 if status.lower() == "closed" else int(status.replace("%", ""))
    print(f"Extracted Hougang ActiveSG Gym capacity: {capacity}%")

    # Post to ThingSpeak JSON endpoint
    resp = requests.post(
        "https://thingspeak.com",
        data={"api_key": API_KEY, "field1": capacity},
        timeout=15
    )
    print("ThingSpeak HTTP Status:", resp.status_code)
    print("ThingSpeak Response:", resp.text)
    resp.raise_for_status()

if __name__ == "__main__":
    main()





