"""Fetch NASA GIBS WMS snapshots (no key) over the study area: MODIS Terra true colour and 8-day NDVI.
These are imagery references (SatelliteImage); pixel values are not used as measurements."""
import io
import sys

import matplotlib.image as mpimg

import requests

from common import RAW, USER_AGENT, save_raw

WMS = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi"
BBOX = "29.10,77.67,29.18,77.76"  # WMS 1.3.0 EPSG:4326 axis order lat,lon
OCT = [f"2026-10-{d:02d}" for d in (15, 12, 18, 9, 21, 6, 24, 3, 27, 30)]
LAYERS = [("MODIS_Terra_CorrectedReflectance_TrueColor", OCT),
          ("MODIS_Terra_NDVI_8Day", ["2026-10-16", "2026-10-08", "2026-10-24", "2026-10-15"])]


def url_for(layer, date):
    return (f"{WMS}?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS={layer}&STYLES=&CRS=EPSG:4326"
            f"&BBOX={BBOX}&WIDTH=512&HEIGHT=512&FORMAT=image/png&TIME={date}")


def main(refresh=False):
    for layer, dates in LAYERS:
        if not refresh and any(p.name.startswith(layer) and p.suffix == ".png" for p in (RAW / "gibs").glob("*")):
            print("skip (exists):", layer)
            continue
        for d in dates:
            u = url_for(layer, d)
            r = requests.get(u, headers={"User-Agent": USER_AGENT}, timeout=120)
            ok = r.status_code == 200 and r.headers.get("Content-Type", "").startswith("image/png") \
                and len(r.content) > 2000
            # true colour: skip cloud/haze-washed scenes (mean brightness > 0.75 on a 0-1 scale)
            if ok and "TrueColor" in layer:
                mean = float(mpimg.imread(io.BytesIO(r.content), format="png")[..., :3].mean())
                ok = mean < 0.75
                print(layer, d, "mean brightness", round(mean, 3))
            if ok:
                save_raw(f"gibs/{layer}_{d}.png", r.content, url=u, method="HTTP GET GIBS WMS GetMap",
                         extra={"layer": layer, "date": d, "bbox_latlon": BBOX})
                print("saved", layer, d, len(r.content))
                break
            print("no image", layer, d, r.status_code, r.headers.get("Content-Type"), len(r.content))


if __name__ == "__main__":
    main("--refresh" in sys.argv)
