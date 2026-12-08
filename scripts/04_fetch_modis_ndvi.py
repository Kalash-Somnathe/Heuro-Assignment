"""Fetch MODIS MOD13Q1 (250 m, 16-day) NDVI at the study point from the NASA ORNL DAAC MODIS web service.

Stand-in for AppEEARS, which requires a NASA Earthdata login. Same NASA product; no key required.
"""
import json
import sys

import requests

from common import RAW, STUDY_LAT, STUDY_LON, USER_AGENT, save_raw

BASE = "https://modis.ornl.gov/rst/api/v1/MOD13Q1"


def main(refresh=False):
    name = "modis_ndvi/MOD13Q1_NDVI_A2026244_A2026335.json"
    if (RAW / name).exists() and not refresh:
        print("skip (exists):", name)
        return
    hdr = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    dates_url = f"{BASE}/dates?latitude={STUDY_LAT}&longitude={STUDY_LON}"
    dates = requests.get(dates_url, headers=hdr, timeout=120).json()["dates"]
    want = [d["modis_date"] for d in dates if "A2026244" <= d["modis_date"] <= "A2026335"]
    if not want:
        raise RuntimeError("no MOD13Q1 composites available for Sep-Nov 2026 yet")
    url = (f"{BASE}/subset?latitude={STUDY_LAT}&longitude={STUDY_LON}&band=250m_16_days_NDVI"
           f"&startDate={want[0]}&endDate={want[-1]}&kmAboveBelow=0&kmLeftRight=0")
    r = requests.get(url, headers=hdr, timeout=180)
    r.raise_for_status()
    json.loads(r.content)
    save_raw(name, r.content, url=url, method="HTTP GET ORNL DAAC MODIS web service",
             extra={"composites_requested": want})
    print("saved", name, want)


if __name__ == "__main__":
    main("--refresh" in sys.argv)
