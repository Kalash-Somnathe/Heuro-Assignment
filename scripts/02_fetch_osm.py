"""Fetch OpenStreetMap features within 5 km of the study point via the Overpass API.

Retries with exponential backoff and falls back to a mirror. A response is only saved when it is
valid JSON containing 'elements' (the public server returns HTML pages when overloaded).
"""
import json
import sys
import time

import requests

from common import RAW, STUDY_LAT, STUDY_LON, USER_AGENT, save_raw

ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
             "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
RAW_NAME = "osm/overpass_mataur_5km.json"
R = 5000
QUERY = f"""[out:json][timeout:120];
(
  way(around:{R},{STUDY_LAT},{STUDY_LON})[highway~"^(motorway|trunk|primary|secondary)$"];
  way(around:{R},{STUDY_LAT},{STUDY_LON})[railway~"^(rail)$"];
  node(around:{R},{STUDY_LAT},{STUDY_LON})[railway~"^(station|halt)$"];
  way(around:{R},{STUDY_LAT},{STUDY_LON})[waterway~"^(canal|drain|ditch|river)$"];
  node(around:{R},{STUDY_LAT},{STUDY_LON})[place];
);
out geom tags;"""


def overpass_query(q, endpoints, tries=4):
    last = None
    for attempt in range(tries):
        url = endpoints[attempt % len(endpoints)]
        try:
            r = requests.post(url, data={"data": q}, headers={"User-Agent": USER_AGENT}, timeout=180)
            if r.status_code == 200:
                data = r.json()
                remark = data.get("remark", "") if isinstance(data, dict) else ""
                if "runtime error" in remark:
                    last = f"{url}: {remark}"
                elif isinstance(data, dict) and data.get("elements"):
                    return data, r.content, url
                else:
                    last = f"{url}: JSON without 'elements' (or empty)"
            else:
                last = f"{url}: HTTP {r.status_code}"
        except (requests.RequestException, ValueError) as e:
            last = f"{url}: {e!r}"
        if attempt < tries - 1:
            time.sleep(min(60, 5 * 2 ** attempt))
    raise RuntimeError(f"Overpass failed after {tries} tries; last error: {last}")


def main(refresh=False):
    if (RAW / RAW_NAME).exists() and not refresh:
        print("skip (exists):", RAW_NAME)
        return
    data, raw, url = overpass_query(QUERY, ENDPOINTS, tries=6)
    save_raw(RAW_NAME, raw, url=url, method="HTTP POST Overpass QL", extra={"query": QUERY})
    print("saved", RAW_NAME, len(data["elements"]), "elements")


if __name__ == "__main__":
    main("--refresh" in sys.argv)
