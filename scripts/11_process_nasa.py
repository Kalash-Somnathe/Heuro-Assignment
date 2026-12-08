"""NASA POWER raw JSON -> data/processed/climate_daily.csv (+ sources/provenance).
R-FILL: -999 -> NULL with *_is_fill flags. R-UNITS: ALLSKY_SFC_SW_DWN MJ/m2/day -> kWh/m2/day."""
import json

import normalize as N
from common import PROCESSED, RAW, Prov, read_meta, write_csv


def parse_power(doc, source_id):
    p = doc["properties"]["parameter"]
    rows = []
    for d in sorted(p["T2M"]):
        t, tf = N.fill_to_null(p["T2M"][d])
        pr, pf = N.fill_to_null(p["PRECTOTCORR"][d])
        s, sf = N.fill_to_null(p["ALLSKY_SFC_SW_DWN"][d])
        rows.append({"obs_id": f"POWER_{d}", "obs_date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "temp_c": t,
                     "precip_mm": pr, "solar_kwh_m2": round(N.mj_to_kwh(s), 4) if s is not None else None,
                     "temp_c_original": p["T2M"][d], "precip_mm_original": p["PRECTOTCORR"][d],
                     "solar_mj_m2_original": p["ALLSKY_SFC_SW_DWN"][d],
                     "temp_is_fill": tf, "precip_is_fill": pf, "solar_is_fill": sf, "source_id": source_id})
    return rows


def select_files(paths):
    """Latest pull per start date (power_daily_<start>_<end>.json): a later pull supersedes an earlier one."""
    best = {}
    for f in sorted(paths, key=lambda x: x.name):
        if not f.name.endswith(".meta.json"):
            best[f.name.split("_")[2]] = f
    return [best[k] for k in sorted(best)]


def main():
    rows, sources, prov = [], [], []
    for f in select_files((RAW / "nasa_power").glob("power_daily_*.json")):
        m = read_meta(f)
        sid = "SRC_POWER_OCT" if "20261001_20261031" in f.name else "SRC_POWER_NOV_DEC"
        doc = json.loads(f.read_text(encoding="utf-8"))
        sources.append({"source_id": sid, "name": f"NASA POWER daily point API ({f.stem})", "url": m["url"],
                        "access_utc": m["access_utc"], "raw_path": f"data/raw/nasa_power/{f.name}",
                        "sha256": m["sha256"], "method": m["method"],
                        "note": f"lat/lon {doc['geometry']['coordinates'][1]},{doc['geometry']['coordinates'][0]}; "
                                f"fill_value {doc.get('header', {}).get('fill_value')}"})
        for r in parse_power(doc, sid):
            rows.append(r)
            for fld, o, n, rule, fill in [("temp_c", r["temp_c_original"], r["temp_c"], "R-FILL", r["temp_is_fill"]),
                                          ("precip_mm", r["precip_mm_original"], r["precip_mm"], "R-FILL", r["precip_is_fill"]),
                                          ("solar_kwh_m2", r["solar_mj_m2_original"], r["solar_kwh_m2"], "R-UNITS+R-FILL", r["solar_is_fill"])]:
                prov.append(Prov("climate_observation", r["obs_id"], fld, sid, str(o), None if n is None else str(n),
                                 rule, "unknown" if fill else "verified"))
    write_csv(PROCESSED / "climate_daily.csv", rows)
    write_csv(PROCESSED / "sources_nasa.csv", sources)
    write_csv(PROCESSED / "provenance_nasa.csv", [p._asdict() for p in prov])
    print(f"days={len(rows)} fill_days={sum(r['temp_is_fill'] for r in rows)}")


if __name__ == "__main__":
    main()
