import os
import re
import requests
from seleniumbase import SB

API_KEY = os.environ["THINGSPEAK_API_KEY"].strip()
URL = "https://activesg.gov.sg/gym-pool-crowd"

def main():
    text = ""
    current_url = ""

    with SB(uc=True, headed=True, locale_code="en-SG") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=6)
        sb.sleep(5)

        source = sb.get_page_source().lower()
        if "security verification" in source or "just a moment" in source:
            print("Waiting for Cloudflare check...")
            sb.uc_gui_click_captcha()
            for _ in range(15):
                sb.sleep(1)
                src = sb.get_page_source().lower()
                if "security verification" not in src and "just a moment" not in src:
                    print("Cloudflare verification completed!")
                    break
            sb.sleep(4)

        # If redirected to /home, open the Menu and click "Gym and pool crowd"
        if "gym-pool-crowd" not in sb.get_current_url():
            print(f"Landed on {sb.get_current_url()}, opening menu to reach Gym and pool crowd...")
            # Try clicking menu button if "Gym and pool crowd" is not immediately visible
            if not sb.is_text_visible("Gym and pool crowd"):
                for selector in ["button[aria-label*='menu' i]", "button[aria-label*='nav' i]", "header button", "nav button"]:
                    if sb.is_element_visible(selector):
                        sb.click(selector)
                        sb.sleep(2)
                        if sb.is_text_visible("Gym and pool crowd"):
                            break

            if sb.is_text_visible("Gym and pool crowd"):
                sb.click("a:contains('Gym and pool crowd'), button:contains('Gym and pool crowd'), *:contains('Gym and pool crowd')")
                sb.sleep(6)
            else:
                # Fallback: client-side route change
                sb.execute_script("window.history.pushState({}, '', '/gym-pool-crowd'); window.dispatchEvent(new PopStateEvent('popstate'));")
                sb.sleep(6)

        text = sb.get_text("body")
        current_url = sb.get_current_url()

    match = re.search(r"Hougang ActiveSG Gym[\s\S]{0,80}?(\d+%|Closed)", text, re.IGNORECASE)
    if not match:
        print("Current URL:", current_url)
        print("Page preview:\n", text[:1500])
        raise ValueError("Could not find Hougang ActiveSG Gym on the page.")

    status = match.group(1)
    capacity = 0 if status.lower() == "closed" else int(status.replace("%", ""))
    print(f"Extracted Hougang ActiveSG Gym capacity: {capacity}%")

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
