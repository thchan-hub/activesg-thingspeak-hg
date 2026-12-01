import os
import re
import requests
from seleniumbase import SB

API_KEY = os.environ["THINGSPEAK_API_KEY"].strip()
HOME_URL = "https://activesg.gov.sg"
CROWD_URL = "https://activesg.gov.sggym-pool-crowd"

def main():
    text = ""
    with SB(uc=True, headed=True, locale_code="en-SG") as sb:
        # Step 1: Open homepage to pass Cloudflare verification cleanly
        sb.uc_open_with_reconnect(HOME_URL, reconnect_time=6)
        sb.sleep(5)

        for attempt in range(1, 4):
            page_source = sb.get_page_source().lower()
            if "security verification" in page_source or "just a moment" in page_source:
                print(f"Attempt {attempt}: Cloudflare challenge detected, clicking verification box...")
                try:
                    sb.uc_gui_click_captcha()
                except Exception as e:
                    print(f"Captcha click note: {e}")
                sb.sleep(8)
            else:
                break

        # Step 2: Now that Cloudflare cookie is set, go directly to the crowd page
        print("Navigating to gym-pool-crowd page...")
        sb.open(CROWD_URL)
        sb.sleep(6)

        # If it still redirected back to home, try clicking any crowd link on the page
        if "gym-pool-crowd" not in sb.get_current_url():
            print("Redirected to:", sb.get_current_url(), "- trying direct JS navigation...")
            sb.execute_script(f"window.location.href = '{CROWD_URL}';")
            sb.sleep(6)

        text = sb.get_text("body")

    match = re.search(r"Hougang ActiveSG Gym[\s\S]{0,80}?(\d+%|Closed)", text, re.IGNORECASE)
    if not match:
        print("Current URL:", sb.get_current_url() if 'sb' in locals() else "closed")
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




