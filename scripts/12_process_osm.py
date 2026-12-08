"""Overpass JSON -> data/processed/infrastructure.geojson (one feature per canonical asset).

Merging (R-DUP): OSM ways sharing (asset_type, canonical ref or name) become one asset whose geometry is a
MultiLineString. Highways are canonicalised with R-HWY; the brief's NH-58 alias is attached to NH-334 with
confidence 'asserted_by_brief' unless OSM old_ref corroborates it.
"""
import json
import re
from collections import OrderedDict

import normalize as N
from common import PROCESSED, RAW, Prov, read_meta, write_csv

SRC = "SRC_OSM"
TYPE_MAP = {"motorway": "Road", "trunk": "Road", "primary": "Road", "secondary": "Road",
            "rail": "RailwayLine", "station": "RailwayStation", "halt": "RailwayStation",
            "canal": "Canal", "drain": "Drain", "ditch": "Drain", "river": "River"}
PLACES_KEPT = {"Daurala"}


def asset_key(e):
    t = e.get("tags", {})
    kind = t.get("highway") or t.get("railway") or t.get("waterway") or t.get("place")
    if t.get("place"):
        return ("Settlement", t.get("name")) if t.get("name") in PLACES_KEPT else None
    atype = TYPE_MAP.get(kind)
    if not atype:
        return None
    ref, rule = N.canon_highway(t.get("ref")) if atype == "Road" else (None, None)
    # roads merge on canonical ref; other assets on name first (OSM tags ref inconsistently)
    if atype == "Drain":
        kind = "drain/ditch"
    name = ref or t.get("name") or t.get("ref") or f"{kind} (unnamed in OSM)"
    return atype, name


def main():
    f = RAW / "osm" / "overpass_mataur_5km.json"
    meta = read_meta(f)
    elements = json.loads(f.read_text(encoding="utf-8"))["elements"]
    assets, prov = OrderedDict(), []
    for e in elements:
        k = asset_key(e)
        if not k:
            continue
        t = e.get("tags", {})
        a = assets.setdefault(k, {"asset_type": k[0], "canonical_name": k[1], "ref": None, "names": set(),
                                  "names_hi": set(), "refs_original": set(), "osm_ids": [], "lines": [], "points": []})
        a["osm_ids"].append(f"{e['type']}/{e['id']}")
        for key, bucket in (("name", "names"), ("name:hi", "names_hi"), ("ref", "refs_original"),
                            ("old_ref", "refs_original")):
            if t.get(key):
                a[bucket].add(t[key])
        if e["type"] == "way":
            a["lines"].append([[p["lon"], p["lat"]] for p in e["geometry"]])
        else:
            a["points"].append([e["lon"], e["lat"]])

    features = []
    for (atype, cname), a in assets.items():
        slug = re.sub(r"[^A-Za-z0-9]+", "_", cname).strip("_")
        aid = f"{atype}_{slug}"
        aliases = []
        for r in sorted(a["refs_original"]):
            c, rule = N.canon_highway(r)
            if c == cname and r != cname:
                aliases.append({"alias": r, "kind": "ref_spelling", "confidence": "verified"})
                prov.append(Prov("infrastructure", aid, "ref", SRC, r, cname, rule, "verified"))
        for n in sorted(a["names"] | a["names_hi"]):
            if n != cname:
                aliases.append({"alias": n, "kind": "name", "confidence": "verified"})
        if cname == "NH-334":
            corroborated = any(N.canon_highway(r)[0] == "NH-334" and N.canon_highway(r)[1] == "R-HWY-ALIAS"
                               for r in a["refs_original"])
            aliases.append({"alias": "NH-58", "kind": "former_designation",
                            "confidence": "verified" if corroborated else "asserted_by_brief"})
            prov.append(Prov("infrastructure", aid, "alias", "SRC_BRIEF", "NH-58 / NH-334", "NH-58 -> NH-334",
                             "R-HWY-ALIAS", "verified" if corroborated else "asserted_by_brief"))
        if a["lines"]:
            geom = {"type": "MultiLineString", "coordinates": a["lines"]}
        else:
            geom = {"type": "MultiPoint", "coordinates": a["points"]} if len(a["points"]) > 1 \
                else {"type": "Point", "coordinates": a["points"][0]}
        ref = cname if atype == "Road" and cname.startswith("NH-") else (sorted(a["refs_original"])[0] if a["refs_original"] else None)
        if atype == "RailwayStation":
            ref = next(iter(a["refs_original"]), None)
        features.append({"type": "Feature", "geometry": geom, "properties": {
            "asset_id": aid, "asset_type": atype, "canonical_name": cname if atype != "RailwayStation" else f"{cname} Railway Station",
            "ref": ref, "aliases": aliases, "osm_ids": a["osm_ids"], "segment_count": len(a["lines"]) or len(a["points"]),
            "name_confidence": "unknown" if "unnamed" in cname else "verified", "source_id": SRC}})
        prov.append(Prov("infrastructure", aid, "geometry", SRC, f"{len(a['osm_ids'])} OSM elements",
                         geom["type"], "R-DUP", "verified"))
    gj = {"type": "FeatureCollection", "features": features}
    (PROCESSED / "infrastructure.geojson").write_text(json.dumps(gj, ensure_ascii=False, indent=1), encoding="utf-8")
    write_csv(PROCESSED / "sources_osm.csv", [{"source_id": SRC, "name": "OpenStreetMap via Overpass API (5 km radius)",
              "url": meta["url"], "access_utc": meta["access_utc"], "raw_path": "data/raw/osm/" + f.name,
              "sha256": meta["sha256"], "method": meta["method"], "note": "© OpenStreetMap contributors, ODbL"}])
    write_csv(PROCESSED / "provenance_osm.csv", [p._asdict() for p in prov])
    for ft in features:
        p = ft["properties"]
        print(p["asset_id"], p["segment_count"], [x["alias"] for x in p["aliases"]])


if __name__ == "__main__":
    main()
