name: Update ActiveSG Capacity to ThingSpeak

on:
  schedule:
    # Runs every 15 minutes (GitHub's fastest reliable cron interval)
    - cron: '*/15 * * * *'
  workflow_dispatch:  # Allows you to run it manually anytime to test

jobs:
  scrape-and-upload:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install playwright requests
          playwright install chromium
          playwright install-deps chromium

      - name: Run scraper and upload to ThingSpeak
        env:
          THINGSPEAK_API_KEY: ${{ secrets.THINGSPEAK_API_KEY }}
        run: python scrape.py
