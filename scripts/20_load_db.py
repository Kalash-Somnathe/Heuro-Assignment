"""Load data/processed/* into PostGIS (schema 'heuro'). Idempotent: re-applies the schema in one transaction."""
import json

from common import (CENTROID_UNCERTAINTY_M, PROCESSED, SQL, STUDY_LAT, STUDY_LON, db_connect, read_csv)


def nz(v):
    return None if v in ("", None) else v


def b(v):
    return None if v in ("", None) else v == "True"


def main():
    with db_connect() as conn, conn.cursor() as cur:
        cur.execute((SQL / "00_schema.sql").read_text(encoding="utf-8"))
        cur.execute((SQL / "10_views.sql").read_text(encoding="utf-8"))
        cur.execute("SET search_path = heuro, public")

        for f in sorted(PROCESSED.glob("sources_*.csv")):
            for r in read_csv(f):
                cur.execute("INSERT INTO source VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                            [nz(r.get(k)) for k in ("source_id", "name", "url", "access_utc", "raw_path", "sha256",
                                                    "method", "note")])

        admin = read_csv(PROCESSED / "admin_units.csv")
        for r in admin:
            lvl = r["level"]
            if lvl == "state":
                cur.execute("INSERT INTO state VALUES (%s,%s,%s,%s)", (r["code"], r["name"], r["name_hi"], r["source_id"]))
            elif lvl == "district":
                cur.execute("INSERT INTO district VALUES (%s,%s,%s,%s,%s)",
                            (r["code"], r["name"], r["name_hi"], r["parent_code"], r["source_id"]))
            elif lvl == "tehsil":
                cur.execute("INSERT INTO tehsil VALUES (%s,%s,%s,%s,%s)",
                            (r["code"], r["name"], r["name_hi"], r["parent_code"], r["source_id"]))
        for r in admin:
            if r["level"] == "village":
                cur.execute("""INSERT INTO village VALUES (%s,%s,%s,%s,%s,
                               CASE WHEN %s::float IS NULL THEN NULL ELSE ST_Point(%s::float, %s::float, 4326)::geography END,
                               %s,%s,%s,%s)""",
                            (r["code"], r["name"], r["name_hi"], r["parent_code"], nz(r["census_area_ha"]),
                             nz(r["centroid_lon"]), nz(r["centroid_lon"]), nz(r["centroid_lat"]),
                             nz(r["gram_panchayat"]), nz(r["block"]), nz(r["note"]), r["source_id"]))

        parcels = read_csv(PROCESSED / "parcels.csv")
        khatas = {}
        for p in parcels:  # one row per khata; keep a known former number from any parcel on it
            k = khatas.setdefault((p["village_code"], p["khata_no"]), dict(p))
            k["khata_old"] = nz(k["khata_old"]) or nz(p["khata_old"])
        for r in khatas.values():
            cur.execute("INSERT INTO khata VALUES (%s,%s,%s,%s)",
                        (r["village_code"], r["khata_no"], r["khata_original"], r["khata_old"]))
        for p in parcels:
            est = p["geom_quality"] == "estimated_village_centroid"
            bbox = p["geom_quality"] == "verified_bbox"
            bb = [float(p[f"bbox_{k}"]) if bbox else None for k in ("minx", "miny", "maxx", "maxy")]
            # bbox uncertainty: half the box diagonal (the parcel lies inside the box)
            unc = (round(((bb[2] - bb[0]) ** 2 + (bb[3] - bb[1]) ** 2) ** 0.5 / 2, 1) if bbox
                   else CENTROID_UNCERTAINTY_M if est else None)
            cur.execute("""INSERT INTO parcel VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                           CASE WHEN %s THEN ST_Transform(ST_MakeEnvelope(%s, %s, %s, %s, 32644), 4326)::geography
                                WHEN %s THEN ST_Point(%s, %s, 4326)::geography END, %s, %s, %s)""",
                        (p["parcel_id"], p["khasra_no"], p["khasra_original"], b(p["is_part"]), p["gata_code"],
                         p["village_code"], p["khata_no"], nz(p["area_ha"]), nz(p["area_unit_original"]),
                         nz(p.get("land_category_code")), nz(p.get("land_category_desc")), nz(p.get("fasli_year")),
                         nz(p.get("land_revenue_rs")), nz(p.get("agri_year")), b(p["is_primary"]),
                         bbox, *bb, est, STUDY_LON, STUDY_LAT, p["geom_quality"], unc, p["source_id"]))

        cols = ["owner_id", "name_core", "name_latin", "name_script", "honorific", "relation_name", "relation_latin",
                "relation_kind", "relation_deceased", "guardian", "is_minor", "age", "owner_type", "address_original",
                "address_norm", "dedup_key", "name_variants"]
        for o in read_csv(PROCESSED / "owners.csv"):
            vals = [b(o[c]) if c in ("relation_deceased", "is_minor") else nz(o[c]) for c in cols]
            cur.execute(f"INSERT INTO owner ({','.join(cols)}) VALUES ({','.join(['%s'] * len(cols))})", vals)
        for r in read_csv(PROCESSED / "parcel_owners.csv"):
            cur.execute("INSERT INTO parcel_owner VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        [r[k] for k in ("parcel_id", "owner_id", "share_num", "share_den", "share", "share_area_ha",
                                        "source_id")])
        for r in read_csv(PROCESSED / "owner_matches.csv"):
            cur.execute("INSERT INTO owner_match VALUES (%s,%s,%s,%s)",
                        (r["owner_a"], r["owner_b"], r["match_type"], r["reason"]))
        for r in read_csv(PROCESSED / "mutations.csv"):
            cur.execute("""INSERT INTO mutation (parcel_id, order_text, basis_type, order_ref, order_date, basis,
                           removed, added, source_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                        [nz(r[k]) for k in ("parcel_id", "order_text", "basis_type", "order_ref", "order_date", "basis",
                                            "removed", "added", "source_id")])

        gj = json.loads((PROCESSED / "infrastructure.geojson").read_text(encoding="utf-8"))
        for f in gj["features"]:
            p = f["properties"]
            cur.execute("""INSERT INTO infrastructure VALUES (%s,%s,%s,%s,%s,%s,%s,
                           ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)::geography, %s)""",
                        (p["asset_id"], p["asset_type"], p["canonical_name"], p["ref"], p["name_confidence"],
                         p["osm_ids"], p["segment_count"], json.dumps(f["geometry"]), p["source_id"]))
            for a in p["aliases"]:
                cur.execute("INSERT INTO infrastructure_alias VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                            (p["asset_id"], a["alias"], a["kind"], a["confidence"]))

        for r in read_csv(PROCESSED / "climate_daily.csv"):
            cur.execute("""INSERT INTO climate_observation VALUES (%s,%s, ST_Point(%s,%s,4326)::geography,
                           %s,%s,%s,%s,%s,%s,%s,%s)""",
                        (r["obs_id"], r["source_id"], 77.7162, 29.1378, r["obs_date"], nz(r["temp_c"]),
                         nz(r["precip_mm"]), nz(r["solar_kwh_m2"]), nz(r["solar_mj_m2_original"]),
                         b(r["temp_is_fill"]), b(r["precip_is_fill"]), b(r["solar_is_fill"])))
        for r in read_csv(PROCESSED / "satellite_obs.csv"):
            cur.execute("""INSERT INTO satellite_observation VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,
                           ST_Point(%s,%s,4326)::geography)""",
                        (r["obs_id"], r["source_id"], r["product"], r["obs_date"], nz(r["ndvi"]),
                         nz(r["ndvi_original"]), b(r["is_fill"]), nz(r["image_url"]), nz(r["layer"]),
                         float(r["lon"]), float(r["lat"])))

        for f in sorted(PROCESSED.glob("provenance_*.csv")):
            with cur.copy("COPY provenance (entity_table, entity_id, field, source_id, original_value, "
                          "normalized_value, rule_id, confidence) FROM STDIN") as cp:
                for r in read_csv(f):
                    cp.write_row([nz(r[k]) for k in ("entity_table", "entity_id", "field", "source_id",
                                                     "original_value", "normalized_value", "rule_id", "confidence")])
        conn.commit()
        n = {t: cur.execute(f"select count(*) from {t}").fetchone()[0] for t in
             ("parcel", "owner", "parcel_owner", "infrastructure", "climate_observation", "satellite_observation",
              "provenance", "source")}
        print("loaded:", n)


if __name__ == "__main__":
    main()
