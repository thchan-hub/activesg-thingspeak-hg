import os
import re
import requests
from seleniumbase import SB

API_KEY = os.environ["THINGSPEAK_API_KEY"].strip()
URL = "https://activesg.gov.sg"

def main():
    text = ""
    with SB(uc=True, headed=True, locale_code="en-SG") as sb:
        # Try up to 3 times if Cloudflare security verification appears
        for attempt in range(1, 4):
            print(f"Attempt {attempt}: Opening ActiveSG page...")
            sb.uc_open_with_reconnect(URL, reconnect_time=6)
            sb.sleep(5)

            page_source = sb.get_page_source().lower()
            if "security verification" in page_source or "just a moment" in page_source:
                print("Cloudflare challenge detected, clicking verification box...")
                try:
                    sb.uc_gui_click_captcha()
                except Exception as e:
                    print(f"Captcha click attempt note: {e}")
                sb.sleep(8)

            text = sb.get_text("body")
            if "hougang activesg gym" in text.lower():
                print("Page loaded successfully!")
                break
            print("Gym list not visible yet, retrying...")

    match = re.search(r"Hougang ActiveSG Gym[\s\S]{0,80}?(\d+%|Closed)", text, re.IGNORECASE)
    if not match:
        print("Page preview:\n", text[:1500])
        raise ValueError("Could not find Hougang ActiveSG Gym on the page.")

    status = match.group(1)
    if status.lower() == "closed":
        capacity = 0
        print("Hougang ActiveSG Gym is currently Closed (logging 0%).")
    else:
        capacity = int(status.replace("%", ""))
        print(f"Extracted Hougang ActiveSG Gym capacity: {capacity}%")

    resp = requests.post(
        "https://thingspeak.com",
        data={"api_key": API_KEY, "field1": capacity},
        timeout=15
    )
    print("Status Code:", resp.status_code)
    print("ThingSpeak Response:", resp.text)
    resp.raise_for_status()

if __name__ == "__main__":
    main()



