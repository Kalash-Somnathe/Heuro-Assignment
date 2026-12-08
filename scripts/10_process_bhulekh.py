"""Parse the raw Bhulekh captures into normalized admin units, parcels, owners, ownership shares,
mutations and provenance rows (data/processed/*_bhulekh.csv etc.)."""
from __future__ import annotations

import hashlib
import json
import re

from bs4 import BeautifulSoup

import normalize as N
from common import PROCESSED, RAW, CENSUS_AREA_HA, STUDY_LAT, STUDY_LON, Prov, read_meta, write_csv

B = RAW / "bhulekh"
F798 = B / "khatauni_118661_khasra798_hi.html"
F800 = B / "khatauni_118661_khasra800_table.json"
FKHATA = B / "khata_00155_search_results.json"
FGEO = B / "geodashboard_138_00732_mataur.json"
BRIEF = "Heuro 'Data Normalization & Knowledge Graph Challenge' PDF v2, section 1 (Pre-Verified Study Area)"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def first_line_meta(p):
    """The 798 capture carries its provenance in a leading HTML comment."""
    line = p.read_text(encoding="utf-8").split("\n", 1)[0]
    m = re.search(r"captured_utc: (\S+)", line)
    return m.group(1) if m else None


def parcel_slug(khasra: str) -> str:
    """R-ID: IRI/ID-safe khasra token: '798/1' -> '798-1', '992मि' -> '992mi'."""
    return khasra.replace("/", "-").replace("मि", "mi")


def split_numbered(items):
    return [re.sub(r"^\d+(\.\d+)?\)\s*", "", N.norm_ws(x)) for x in items]


def cells_from_html(soup):
    t = soup.select("table.pdf-table")[0]
    tds = t.select("tbody > tr")[0].find_all("td", recursive=False)

    def divs(td):
        ds = [d.get_text(" ", strip=True) for d in td.find_all("div", recursive=False)]
        return ds or [td.get_text(" ", strip=True)]
    return [divs(td) for td in tds], t.select_one("thead td").get_text(" ", strip=True)


def header_fields(text):
    """Header block 'label : value | label : value' (the HTML capture also has '| ' after each colon)."""
    labels = {"जनपद": "district", "तहसील": "tehsil", "ग्राम": "village", "ग्राम कोड": "village_code",
              "कृषि वर्ष": "agri_year", "खाता संख्या": "khata"}
    text = re.sub(r"\s*:\s*\|\s*", " : ", text)
    f = {}
    for pair in text.split("|"):
        if ":" in pair:
            label, value = pair.split(":", 1)
            key = labels.get(N.norm_ws(label))
            if key:
                f[key] = N.norm_ws(value)
    return f


BHUNAKSHA = RAW / "bhunaksha"


def bhunaksha_bbox(khasra_no):
    """Plot bounding box from BhuNaksha getPlotByPlotNo (EPSG:32644), or None if not captured."""
    f = BHUNAKSHA / f"plot_118661_{khasra_no}_bbox.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text(encoding="utf-8"))
    return {k: d[k] for k in ("minx", "miny", "maxx", "maxy")} | {"raw": f.read_text(encoding="utf-8")}


def build_parcel(cells, category, header, source_id, prov, khata_old, khata_old_evidence=None):
    khasra = N.parse_khasra(cells[0][0])
    pid = f"P_118661_{parcel_slug(khasra['khasra_no'])}"
    gata = re.search(r"\((\d+)\)", cells[4][0]).group(1)
    area = N.parse_area(cells[5][0], default_unit="hectare")  # column (6) header: क्षेत्रफल(हे०)
    cat = re.match(r"श्रेणी\s*:\s*([^/]+)/(.*)", category)
    p = {"parcel_id": pid, "khasra_no": khasra["khasra_no"], "khasra_original": khasra["original"],
         "is_part": khasra["is_part"], "gata_code": gata,
         "khata_no": N.norm_khata(header["khata"]), "khata_original": header["khata"], "khata_old": khata_old,
         "village_code": header["village_code"], "area_ha": area["area_ha"], "area_unit_original": "हे० (hectare)",
         "land_category_code": N.norm_ws(cat.group(1)) if cat else None,
         "land_category_desc": N.norm_ws(cat.group(2)) if cat else None,
         "fasli_year": N.norm_ws(cells[3][0]), "land_revenue_rs": float(cells[8][0]) if cells[8][0] else None,
         "agri_year": header.get("agri_year"), "is_primary": pid == "P_118661_798",
         "geom_quality": "estimated_village_centroid", "source_id": source_id}
    bb = bhunaksha_bbox(khasra["khasra_no"])
    if bb:
        p.update(geom_quality="verified_bbox", bbox_crs="EPSG:32644",
                 **{f"bbox_{k}": bb[k] for k in ("minx", "miny", "maxx", "maxy")})
        prov.append(Prov("parcel", pid, "geom", "SRC_BHUNAKSHA", bb["raw"],
                         "ST_MakeEnvelope(minx,miny,maxx,maxy,32644) -> EPSG:4326", "R-GEOM-BBOX", "verified"))
    for fld, orig, rule, conf in [
        ("khasra_no", khasra["original"], "R-WS", "verified"),
        ("gata_code", cells[4][0], "R-ID", "verified"),
        ("khata_no", header["khata"], "R-ID", "verified"),
        ("area_ha", cells[5][0] + " हे०", "R-AREA", area["confidence"]),
        ("land_category_code", category, "R-WS", "verified"),
        ("land_revenue_rs", cells[8][0], "R-WS", "verified"),
    ] + ([] if bb else [("geom", "BhuNaksha plot not captured", "R-GEOM-FALLBACK", "estimated")]):
        prov.append(Prov("parcel", pid, fld, source_id, orig, str(p.get(fld, "village centroid")), rule, conf))
    if khata_old:
        ev_src, ev_text = khata_old_evidence
        prov.append(Prov("parcel", pid, "khata_old", ev_src, ev_text, khata_old,
                         "R-ID", "verified"))
    return p


def owners_and_links(cells, pid, source_id, owners, links, prov):
    names = cells[1]
    shares = split_numbered(cells[6])
    share_areas = split_numbered(cells[7])
    assert len(names) == len(shares) == len(share_areas), pid
    for raw_name, sh, sa in zip(names, shares, share_areas):
        o = N.parse_owner(raw_name)
        oid = "O_" + hashlib.sha1(o["dedup_key"].encode("utf-8")).hexdigest()[:8]
        if oid not in owners:
            owners[oid] = {"owner_id": oid, **{k: o[k] for k in (
                "name_core", "name_latin", "name_script", "honorific", "relation_name", "relation_latin",
                "relation_kind", "relation_deceased", "guardian", "is_minor", "age", "owner_type",
                "address_original", "address_norm", "dedup_key")}, "name_variants": o["name_original"]}
            prov.append(Prov("owner", oid, "name_core", source_id, o["name_original"], o["name_core"], "R-WS", "verified"))
            prov.append(Prov("owner", oid, "name_latin", source_id, o["name_core"], o["name_latin"], "R-SCRIPT",
                             "estimated"))
            prov.append(Prov("owner", oid, "address_norm", source_id, o["address_original"], o["address_norm"],
                             "R-ADDR", "estimated"))
        elif o["name_original"] not in owners[oid]["name_variants"].split(" || "):
            owners[oid]["name_variants"] += " || " + o["name_original"]
            prov.append(Prov("owner", oid, "dedup", source_id, o["name_original"], oid, "R-DUP", "verified"))
        num, den = (int(x) for x in sh.split("/"))
        links.append({"parcel_id": pid, "owner_id": oid, "share_num": num, "share_den": den,
                      "share": round(num / den, 8), "share_area_ha": float(sa), "source_id": source_id})
        prov.append(Prov("parcel_owner", f"{pid}|{oid}", "share", source_id, sh, f"{num / den:.8f}", "R-SHARE",
                         "verified"))


def mutations_from_html(soup, pid, source_id):
    rows = []
    t = soup.select("table.pdf-table")[1]
    for tr in t.select("tbody > tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) >= 5:
            order = N.norm_ws(tds[0].get_text(" ", strip=True))
            parts = [N.norm_ws(x) for x in re.sub(r"^\d+\)\s*", "", order).split("/")]
            rows.append({"parcel_id": pid, "order_text": order, "basis_type": parts[0],
                         "order_ref": parts[1] if len(parts) > 1 else None,
                         "order_date": parts[2] if len(parts) > 2 else None,
                         "basis": parts[3] if len(parts) > 3 else None,
                         "removed": " || ".join(split_numbered([d.get_text(" ", strip=True) for d in tds[1].find_all("div")])),
                         "added": " || ".join(split_numbered([d.get_text(" ", strip=True) for d in tds[4].find_all("div")])),
                         "source_id": source_id})
        elif len(tds) == 1:
            rows.append({"parcel_id": pid, "order_text": N.norm_ws(tds[0].get_text(" ", strip=True)),
                         "basis_type": "पुनर्स्थापना (restoration/stay order)", "source_id": source_id})
    return rows


def check_shares(parcels, links, tol=1e-6):
    """R-SHARE: per parcel, shares must sum to 1 and share areas to the parcel area."""
    for p in parcels:
        mine = [l for l in links if l["parcel_id"] == p["parcel_id"]]
        if not mine:
            continue
        s = sum(float(l["share"]) for l in mine)
        a = sum(float(l["share_area_ha"]) for l in mine)
        if abs(s - 1) > tol or (p.get("area_ha") not in (None, "") and abs(a - float(p["area_ha"])) > tol):
            raise ValueError(f"{p['parcel_id']}: shares sum {s}, share areas {a} vs area {p.get('area_ha')}")
        print(f"share check {p['parcel_id']}: shares={s:.6f} share_area_ha={a:.6f} OK")


def main():
    prov, owners, links = [], {}, []
    m800, mk = read_meta_json(F800), read_meta_json(FKHATA)
    sources = [
        {"source_id": "SRC_BHULEKH_798", "name": "UP Bhulekh khatauni extract, khasra 798",
         "url": "https://upbhulekh.gov.in/#/udran_khatauni", "access_utc": first_line_meta(F798),
         "raw_path": "data/raw/bhulekh/" + F798.name, "sha256": sha(F798),
         "method": "manual capture of the rendered page in a web browser; see README"},
        {"source_id": "SRC_BHULEKH_800", "name": "UP Bhulekh khatauni extract, khasra 800 (main table)",
         "url": m800["source_url"], "access_utc": m800["captured_utc"], "raw_path": "data/raw/bhulekh/" + F800.name,
         "sha256": sha(F800), "method": m800["method"]},
        {"source_id": "SRC_BHULEKH_KHATA155", "name": "UP Bhulekh search by khata 155",
         "url": mk["source_url"], "access_utc": mk["captured_utc"], "raw_path": "data/raw/bhulekh/" + FKHATA.name,
         "sha256": sha(FKHATA), "method": mk["method"]},
        {"source_id": "SRC_BRIEF", "name": BRIEF, "url": None, "access_utc": "2026-12-07T00:00:00Z",
         "raw_path": None, "sha256": None, "method": "values copied from the assignment brief"},
    ]

    # --- khasra 798 (full page)
    soup = BeautifulSoup(F798.read_text(encoding="utf-8"), "html.parser")
    header = header_fields(soup.select_one(".pdf-table").get_text(" | ", strip=True))
    cells, category = cells_from_html(soup)
    page_text = soup.get_text(" ", strip=True)
    m = re.search(r"खाता सं0\s*(\d+)\s*\(नया खाता सं0\s*(\d+)\)", page_text)
    khata_old = m.group(1) if m and m.group(2).lstrip("0") == N.norm_khata(header["khata"]) else None
    khata_old_ev = ("SRC_BHULEKH_798", m.group(0)) if khata_old else None
    parcels = [build_parcel(cells, category, header, "SRC_BHULEKH_798", prov, khata_old, khata_old_ev)]
    owners_and_links(cells, parcels[0]["parcel_id"], "SRC_BHULEKH_798", owners, links, prov)
    mutations = mutations_from_html(soup, parcels[0]["parcel_id"], "SRC_BHULEKH_798")

    # --- khasra 800 (main table JSON)
    j = json.loads(F800.read_text(encoding="utf-8"))
    h800 = header_fields(j["header"])
    p800 = build_parcel(j["cells"], j["category"], h800, "SRC_BHULEKH_800", prov, khata_old, khata_old_ev)
    parcels.append(p800)
    owners_and_links(j["cells"], p800["parcel_id"], "SRC_BHULEKH_800", owners, links, prov)

    # --- other khasras listed on the same khata (area/owners not captured -> unknown)
    known = {p["khasra_no"] for p in parcels}
    for line in json.loads(FKHATA.read_text(encoding="utf-8"))["results"]:
        khata, khasra, gata = [N.norm_ws(x) for x in line.split(":")]
        k = N.parse_khasra(khasra)
        if k["khasra_no"] in known:
            continue
        pid = f"P_118661_{parcel_slug(k['khasra_no'])}"
        parcels.append({"parcel_id": pid, "khasra_no": k["khasra_no"], "khasra_original": khasra,
                        "is_part": k["is_part"], "gata_code": gata, "khata_no": N.norm_khata(khata),
                        "khata_original": khata, "khata_old": None, "village_code": "118661", "area_ha": None,
                        "area_unit_original": None, "is_primary": False, "geom_quality": "unknown",
                        "source_id": "SRC_BHULEKH_KHATA155"})
        prov.append(Prov("parcel", pid, "area_ha", "SRC_BHULEKH_KHATA155", None, None, "NOT-CAPTURED", "unknown"))

    # --- probable duplicate owners (flag, never merge)
    olist = list(owners.values())
    matches = []
    for i, a in enumerate(olist):
        for b in olist[i + 1:]:
            if N.probable_match(a, b):
                matches.append({"owner_a": a["owner_id"], "owner_b": b["owner_id"], "owner_a_name": a["name_core"],
                                "owner_b_name": b["name_core"], "match_type": "probable_same_person",
                                "reason": "same relation name; one name is a leading-token subset of the other"})

    # --- admin units
    admin = [
        {"level": "state", "code": "09", "name": "Uttar Pradesh", "name_hi": "उत्तर प्रदेश", "parent_code": None,
         "source_id": "SRC_BRIEF", "code_confidence": "asserted_by_brief"},
        {"level": "district", "code": "138", "name": N.translit(header["district"]), "name_hi": header["district"],
         "parent_code": "09", "source_id": "SRC_BHULEKH_798", "code_confidence": "asserted_by_brief"},
        {"level": "tehsil", "code": "00732", "name": N.translit(header["tehsil"]), "name_hi": header["tehsil"],
         "parent_code": "138", "source_id": "SRC_BHULEKH_798", "code_confidence": "asserted_by_brief"},
        {"level": "village", "code": header["village_code"], "name": N.translit(header["village"]),
         "name_hi": header["village"], "parent_code": "00732", "source_id": "SRC_BHULEKH_798",
         "code_confidence": "verified", "census_area_ha": CENSUS_AREA_HA, "centroid_lat": STUDY_LAT,
         "centroid_lon": STUDY_LON, "gram_panchayat": "Mataur", "block": "Daurala"},
        {"level": "village", "code": "118656", "name": "Nangli Majra Mataur", "name_hi": "नंगली मजरा मटौर",
         "parent_code": "00732", "source_id": "SRC_BHULEKH_KHATA155", "code_confidence": "verified",
         "note": "distinct village with a similar name; never matched to Mataur by name"},
    ]
    bn = sorted(BHUNAKSHA.glob("plot_*_bbox.json"))
    if bn:
        bm = read_meta(bn[0])
        sources.append({"source_id": "SRC_BHUNAKSHA", "name": "UP BhuNaksha plot bounding boxes (getPlotByPlotNo), Mataur",
                        "url": bm["url"], "access_utc": bm["access_utc"],
                        "raw_path": "; ".join("data/raw/bhunaksha/" + f.name for f in bn),
                        "sha256": "; ".join(read_meta(f)["sha256"] for f in bn),
                        "method": "manual, in a web browser; site TLS certificate expired 2026-12-01"})
    if FGEO.exists():  # official GeoDashboard report confirms district/tehsil/village codes
        geo = json.loads(FGEO.read_text(encoding="utf-8"))
        gm = read_meta(FGEO)
        sources.append({"source_id": "SRC_GEODASHBOARD", "name": "UP Bhulekh GeoDashboard public report (Meerut/Sardhana)",
                        "url": gm["url"], "access_utc": geo["_provenance"]["captured_utc"],
                        "raw_path": "data/raw/bhulekh/" + FGEO.name, "sha256": gm["sha256"],
                        "method": geo["_provenance"]["method"]})
        evidence = " ".join(d["selected"] for d in geo["selected_dropdowns"]) + " " + " ".join(geo["matching_rows"])
        for a in admin:
            if a["level"] in ("district", "tehsil", "village") and f"{a['code']}" in evidence:
                a["code_confidence"], a["code_source_id"] = "verified", "SRC_GEODASHBOARD"
    for a in admin:
        prov.append(Prov("admin_unit", f"{a['level']}:{a['code']}", "code", a.get("code_source_id", a["source_id"]), a["code"], a["code"],
                         "R-ID", a["code_confidence"]))
        prov.append(Prov("admin_unit", f"{a['level']}:{a['code']}", "name", a["source_id"], a["name_hi"], a["name"],
                         "R-SCRIPT", "verified" if a["name_hi"] in N.ADMIN_NAMES else "estimated"))
    for fld, val in [("census_area_ha", CENSUS_AREA_HA), ("centroid", f"{STUDY_LAT},{STUDY_LON}")]:
        prov.append(Prov("admin_unit", "village:118661", fld, "SRC_BRIEF", str(val), str(val), "AS-GIVEN",
                         "asserted_by_brief"))

    write_csv(PROCESSED / "admin_units.csv", admin, ["level", "code", "name", "name_hi", "parent_code", "source_id",
              "code_confidence", "code_source_id", "census_area_ha", "centroid_lat", "centroid_lon", "gram_panchayat", "block", "note"])
    write_csv(PROCESSED / "parcels.csv", parcels, list(parcels[0].keys()))
    write_csv(PROCESSED / "owners.csv", list(owners.values()))
    check_shares(parcels, links)
    write_csv(PROCESSED / "parcel_owners.csv", links)
    write_csv(PROCESSED / "owner_matches.csv", matches, ["owner_a", "owner_b", "owner_a_name", "owner_b_name",
                                                         "match_type", "reason"])
    write_csv(PROCESSED / "mutations.csv", mutations, ["parcel_id", "order_text", "basis_type", "order_ref",
              "order_date", "basis", "removed", "added", "source_id"])
    write_csv(PROCESSED / "sources_bhulekh.csv", sources)
    write_csv(PROCESSED / "provenance_bhulekh.csv", [p._asdict() for p in prov])
    print(f"parcels={len(parcels)} owners={len(owners)} links={len(links)} matches={len(matches)} "
          f"mutations={len(mutations)} prov={len(prov)}")


def read_meta_json(p):
    return json.loads(p.read_text(encoding="utf-8"))["_provenance"]


if __name__ == "__main__":
    main()
