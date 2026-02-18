"""
Download static assets needed to build the dashboard.
Run this once before running build.py.

Usage:
    python download_assets.py
"""

import os
import urllib.request

GEOJSON_URL = (
    "https://raw.githubusercontent.com/codeforamerica/click_that_hood/"
    "master/public/data/brazil-states.geojson"
)
GEOJSON_PATH = "assets/brazil-states.geojson"


def download_geojson():
    if os.path.exists(GEOJSON_PATH):
        print(f"  [skip] {GEOJSON_PATH} already exists.")
        return

    os.makedirs("assets", exist_ok=True)
    print(f"  Downloading Brazil states GeoJSON...")
    urllib.request.urlretrieve(GEOJSON_URL, GEOJSON_PATH)
    size_kb = os.path.getsize(GEOJSON_PATH) / 1024
    print(f"  Saved to {GEOJSON_PATH} ({size_kb:.0f} KB)")


if __name__ == "__main__":
    print("Downloading dashboard assets...\n")
    download_geojson()
    print("\nDone. You can now run: python build.py")
