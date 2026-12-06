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

    # Create a 2-panel figure: Top = 7-day timeline, Bottom = 7-day daily overlay
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 9.5), dpi=150)

    # --- PANEL 1: 7-Day Continuous Timeline ---
    ax1.plot(df["created_at"], df["field1"], color="#0d6efd", linewidth=1.4, label="Capacity (%)")
    ax1.fill_between(df["created_at"], df["field1"], color="#0d6efd", alpha=0.12)

    avg_cap = df["field1"].mean()
    ax1.axhline(avg_cap, color="#dc3545", linestyle="--", linewidth=1, label=f"Weekly Avg: {avg_cap:.1f}%")

    ax1.set_title(
        f"Hougang ActiveSG Gym Capacity - FW{fw_num:02d} ({year_num}) Weekly Summary",
        fontsize=14,
        fontweight="bold",
        pad=10
    )
    ax1.set_ylabel("Capacity (%)", fontsize=11)
    ax1.set_xlabel("Date / Day (SGT)", fontsize=10)
    ax1.set_ylim(0, 105)
    #ax1.grid(True, linestyle=":", alpha=0.6)
    #ax1.legend(loc="upper right")
    #ax1.xaxis.set_major_locator(mdates.DayLocator(tz=sgt))
    #ax1.xaxis.set_major_formatter(mdates.DateFormatter("%a %d %b", tz=sgt))

    from matplotlib.ticker import MultipleLocator

    ax1.xaxis.set_major_locator(mdates.DayLocator(tz=sgt))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%a %d %b", tz=sgt))
    ax1.xaxis.set_minor_locator(mdates.HourLocator(byhour=[6, 12, 18], tz=sgt))
    ax1.yaxis.set_major_locator(MultipleLocator(20))
    ax1.yaxis.set_minor_locator(MultipleLocator(5))

    ax1.grid(True, which="major", linestyle="-", linewidth=0.8, alpha=0.5)
    ax1.grid(True, which="minor", linestyle=":", linewidth=0.6, alpha=0.35)
    ax1.legend(loc="upper right")


    # --- PANEL 2: 7-Day Time-of-Day Overlay (Mon - Sun) ---
    df["date"] = df["created_at"].dt.date
    df["day_label"] = df["created_at"].dt.strftime("%a (%d %b)")
    # Normalize all timestamps onto a single dummy date so days overlap by time-of-day
    df["time_of_day"] = df["created_at"].apply(
        lambda t: datetime(2000, 1, 1, t.hour, t.minute, t.second)
    )

    day_colors = {
        0: "#1f77b4",  # Mon
        1: "#ff7f0e",  # Tue
        2: "#2ca02c",  # Wed
        3: "#d62728",  # Thu
        4: "#9467bd",  # Fri
        5: "#8c564b",  # Sat
        6: "#e377c2",  # Sun
    }

    for date_val, group in df.groupby("date"):
        group = group.sort_values("time_of_day")
        weekday = group["created_at"].iloc[0].weekday()
        label = group["day_label"].iloc[0]
        is_weekend = weekday in (5, 6)
        ax2.plot(
            group["time_of_day"],
            group["field1"],
            label=label,
            color=day_colors.get(weekday),
            linewidth=2.0 if is_weekend else 1.3,
            alpha=0.95 if is_weekend else 0.75
        )

    ax2.set_title("Daily Overlay Comparison by Time of Day (Mon – Sun)", fontsize=12, fontweight="bold", pad=8)
    ax2.set_ylabel("Capacity (%)", fontsize=11)
    ax2.set_xlabel("Time of Day (SGT)", fontsize=10)
    ax2.set_ylim(0, 105)
    ax2.set_xlim(datetime(2000, 1, 1, 6, 45), datetime(2000, 1, 1, 22, 15))
    #ax2.grid(True, linestyle=":", alpha=0.6)
    #ax2.xaxis.set_major_locator(mdates.HourLocator(interval=1))
    #ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    #ax2.legend(loc="upper left", ncol=4, fontsize=9, framealpha=0.9)
    
    ax2.xaxis.set_major_locator(mdates.HourLocator(interval=1))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax2.xaxis.set_minor_locator(mdates.MinuteLocator(byminute=[15, 30, 45]))
    ax2.yaxis.set_major_locator(MultipleLocator(20))
    ax2.yaxis.set_minor_locator(MultipleLocator(5))

    ax2.grid(True, which="major", linestyle="-", linewidth=0.8, alpha=0.5)
    ax2.grid(True, which="minor", linestyle=":", linewidth=0.6, alpha=0.35)
    ax2.legend(loc="upper left", ncol=4, fontsize=9, framealpha=0.9)

    
    # Save PNG inside 'reports/' folder
    os.makedirs("reports", exist_ok=True)
    png_path = f"reports/hougang_gym_FW{fw_num:02d}_{year_num}.png"
    plt.tight_layout()
    plt.savefig(png_path)
    plt.close(fig)

    print(f"Saved combined timeline + overlay plot to {png_path} successfully!")

if __name__ == "__main__":
    main()
