import os
import re
import requests
from seleniumbase import SB

API_KEY = os.environ["THINGSPEAK_API_KEY"]
#TARGET_GYM = "Hougang ActiveSG Gym"
TARGET_GYM = "Houg"
URL = "https://activesg.gov.sg/gym-pool-crowd"

def main():
    # uc=True uses Undetected Chromedriver to pass Cloudflare's security check
    with SB(uc=True, headed=True, locale_code="en-SG") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=6)
        sb.sleep(5)

        # If Cloudflare challenge checkbox appears, attempt automatic click
        if "security verification" in sb.get_page_source().lower():
            print("Cloudflare challenge detected, attempting verification...")
            sb.uc_gui_click_captcha()
            sb.sleep(6)

        text = sb.get_text("body")

    pattern = re.compile(rf"{re.escape(TARGET_GYM)}[\s\S]{{0,80}}?(?:(\d{{1,3}})\s*%|(Closed))", re.IGNORECASE)
    match = pattern.search(text)

    if match:
        capacity = int(match.group(1)) if match.group(1) else 0
    
    #match = re.search(r"Hougang ActiveSG Gym[\s\S]{0,80}?(\d+%|Closed)", text, re.IGNORECASE)
    #match = re.search(r"Hougang[\s\S]{0,80}?(\d+%|Closed)", text, re.IGNORECASE)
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

    resp = requests.get(
        url = f"https://api.thingspeak.com/update?api_key={API_KEY}&field1={capacity}",
        #requests.get(url, timeout=15)
        timeout=15
    )
    resp.raise_for_status()
    print(f"ThingSpeak update successful! Entry ID: {resp.text}")

if __name__ == "__main__":
    main()



