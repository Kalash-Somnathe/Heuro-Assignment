"""Fetch NASA POWER daily point data (no API key).

Pull 1 is the exact URL given in the Heuro brief (Oct 2026). Pull 2 extends from 1 Nov 2026 to
yesterday, which includes days NASA has not yet published (returned as the -999 fill value).
"""
import datetime as dt
import pathlib
import sys

import requests

from common import RAW, STUDY_LAT, STUDY_LON, USER_AGENT, save_raw

BASE = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMS = "T2M,PRECTOTCORR,ALLSKY_SFC_SW_DWN"
BRIEF_URL = (f"{BASE}?parameters={PARAMS}&community=AG&longitude=77.7162&latitude=29.1378"
             "&start=20261001&end=20261031&format=JSON")


def url_for(start, end):
    return (f"{BASE}?parameters={PARAMS}&community=AG&longitude=77.7162&latitude=29.1378"
            f"&start={start}&end={end}&format=JSON")


def fetch(url, name, refresh, existing_glob=None):
    """Download unless already saved. existing_glob: any earlier pull of the same window counts as saved,
    so a run on a later day does not add a second, overlapping file."""
    have = sorted(p for p in (RAW / name).parent.glob(existing_glob or pathlib.Path(name).name)
                  if not p.name.endswith(".meta.json"))
    if have and not refresh:
        print("skip (exists):", have[-1].name)
        return
    r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=120)
    r.raise_for_status()
    r.json()  # validate
    save_raw(name, r.content, url=url, method="HTTP GET NASA POWER API")
    print("saved", name)


def main(refresh=False):
    fetch(BRIEF_URL, "nasa_power/power_daily_20261001_20261031.json", refresh)
    end = (dt.date.today() - dt.timedelta(days=1)).strftime("%Y%m%d")
    fetch(url_for("20261101", end), f"nasa_power/power_daily_20261101_{end}.json", refresh,
          existing_glob="power_daily_20261101_*.json")


if __name__ == "__main__":
    main("--refresh" in sys.argv)
