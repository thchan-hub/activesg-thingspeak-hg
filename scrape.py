name: Update ActiveSG Capacity to ThingSpeak

on:
  schedule:
    - cron: '*/15 * * * *'
  workflow_dispatch:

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
          pip install seleniumbase requests

      - name: Run scraper and upload to ThingSpeak
        env:
          THINGSPEAK_API_KEY: ${{ secrets.THINGSPEAK_API_KEY }}
        run: xvfb-run --auto-servernum python scrape.py


