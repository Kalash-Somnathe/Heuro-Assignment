"""MODIS NDVI subset + GIBS image references -> data/processed/satellite_obs.csv.
NDVI: raw integer * 0.0001 (scale from the response); -3000 is the MOD13Q1 fill value -> NULL (R-FILL)."""
import json

import normalize as N
from common import PROCESSED, RAW, STUDY_LAT, STUDY_LON, Prov, read_meta, write_csv


def main():
    rows, sources, prov = [], [], []
    f = RAW / "modis_ndvi" / "MOD13Q1_NDVI_A2026244_A2026335.json"
    if f.exists():
        m, d = read_meta(f), json.loads(f.read_text(encoding="utf-8"))
        scale = float(d["scale"])
        sources.append({"source_id": "SRC_MODIS_ORNL", "name": "NASA MODIS MOD13Q1 v6.1 NDVI via ORNL DAAC web service",
                        "url": m["url"], "access_utc": m["access_utc"], "raw_path": "data/raw/modis_ndvi/" + f.name,
                        "sha256": m["sha256"], "method": m["method"],
                        "note": "stand-in for AppEEARS (Earthdata login required); 250 m pixel containing the point"})
        for s in d["subset"]:
            v, fill = N.fill_to_null(s["data"][0], fills=(-3000,))
            ndvi = round(v * scale, 4) if v is not None else None
            oid = f"MODIS_NDVI_{s['modis_date']}"
            rows.append({"obs_id": oid, "source_id": "SRC_MODIS_ORNL", "product": "MOD13Q1 250m_16_days_NDVI",
                         "obs_date": s["calendar_date"], "ndvi": ndvi, "ndvi_original": s["data"][0],
                         "is_fill": fill, "image_url": None, "layer": None, "lat": STUDY_LAT, "lon": STUDY_LON})
            prov.append(Prov("satellite_observation", oid, "ndvi", "SRC_MODIS_ORNL", str(s["data"][0]),
                             None if ndvi is None else str(ndvi), "R-SCALE(0.0001)+R-FILL",
                             "unknown" if fill else "verified"))
    for g in sorted((RAW / "gibs").glob("*.png")):
        m = read_meta(g)
        sid = "SRC_GIBS_" + ("TRUECOLOR" if "TrueColor" in g.name else "NDVI8DAY")
        sources.append({"source_id": sid, "name": f"NASA GIBS WMS {m['layer']}", "url": m["url"],
                        "access_utc": m["access_utc"], "raw_path": "data/raw/gibs/" + g.name, "sha256": m["sha256"],
                        "method": m["method"], "note": f"bbox lat/lon {m['bbox_latlon']}; visual reference only"})
        rows.append({"obs_id": f"GIBS_{m['layer']}_{m['date']}", "source_id": sid, "product": m["layer"],
                     "obs_date": m["date"], "ndvi": None, "ndvi_original": None, "is_fill": False,
                     "image_url": m["url"], "layer": m["layer"], "lat": STUDY_LAT, "lon": STUDY_LON})
    write_csv(PROCESSED / "satellite_obs.csv", rows)
    write_csv(PROCESSED / "sources_eo.csv", sources)
    write_csv(PROCESSED / "provenance_eo.csv", [p._asdict() for p in prov])
    print(f"satellite rows={len(rows)}")


if __name__ == "__main__":
    main()
