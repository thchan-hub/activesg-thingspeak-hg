import os
from datetime import datetime, timedelta, timezone
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import requests

CHANNEL_ID = os.environ["THINGSPEAK_CHANNEL_ID"].strip()
READ_API_KEY = os.environ["THINGSPEAK_READ_API_KEY"].strip()

def main():
    sgt = timezone(timedelta(hours=8))
    now_sgt = datetime.now(sgt)
    fw_num = now_sgt.isocalendar().week
    year_num = now_sgt.isocalendar().year

    # Fetch last 7 days of data from ThingSpeak
    #url = f"https://thingspeak.com{CHANNEL_ID}/fields/1.json"
    #url = "https://thingspeak.com" + CHANNEL_ID + "/fields/1.json"
    base = "https://thingspeak.com"
    url = base + "/channels/" + CHANNEL_ID + "/fields/1.json"
    resp = requests.get(
        url,
        params={"api_key": READ_API_KEY, "days": 7, "results": 8000},
        timeout=20
    )
    resp.raise_for_status()
    feeds = resp.json().get("feeds", [])

    if not feeds:
        raise ValueError("No ThingSpeak data found for the past 7 days.")

    df = pd.DataFrame(feeds)
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True).dt.tz_convert("Asia/Singapore")
    df["field1"] = pd.to_numeric(df["field1"], errors="coerce")
    df = df.dropna(subset=["field1"])

    if df.empty:
        raise ValueError("No valid numeric readings found in field1.")

    # Build the weekly summary plot
    fig, ax = plt.subplots(figsize=(12, 5.5), dpi=150)
    ax.plot(df["created_at"], df["field1"], color="#0d6efd", linewidth=1.5, label="Capacity (%)")
    ax.fill_between(df["created_at"], df["field1"], color="#0d6efd", alpha=0.15)

    avg_cap = df["field1"].mean()
    ax.axhline(avg_cap, color="#dc3545", linestyle="--", linewidth=1, label=f"Weekly Avg: {avg_cap:.1f}%")

    title_text = f"Hougang ActiveSG Gym Capacity - FW{fw_num:02d} ({year_num}) Weekly Summary"
    ax.set_title(title_text, fontsize=14, fontweight="bold", pad=12)
    ax.set_ylabel("Capacity (%)", fontsize=11)
    ax.set_xlabel("Date / Day (SGT)", fontsize=11)
    ax.set_ylim(0, 105)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper right")

    ax.xaxis.set_major_locator(mdates.DayLocator(tz=sgt))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%a %d %b", tz=sgt))
    fig.autofmt_xdate()

    # Save PNG inside a 'reports/' folder
    os.makedirs("reports", exist_ok=True)
    png_path = f"reports/hougang_gym_FW{fw_num:02d}_{year_num}.png"
    plt.tight_layout()
    plt.savefig(png_path)
    plt.close(fig)

    print(f"Saved plot to {png_path} successfully!")

if __name__ == "__main__":
    main()
