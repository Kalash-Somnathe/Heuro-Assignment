import importlib
import pytest
from common import PROCESSED, read_csv

bh = importlib.import_module("10_process_bhulekh")
na = importlib.import_module("11_process_nasa")


@pytest.fixture(scope="module")
def out():
    bh.main()
    return {n: read_csv(PROCESSED / f"{n}.csv") for n in
            ("parcels", "owners", "parcel_owners", "owner_matches", "mutations", "provenance_bhulekh", "admin_units")}


def test_798_has_16_owner_links_and_shares_sum(out):
    links = [r for r in out["parcel_owners"] if r["parcel_id"] == "P_118661_798"]
    assert len(links) == 16
    assert sum(float(r["share"]) for r in links) == pytest.approx(1.0)
    assert sum(float(r["share_area_ha"]) for r in links) == pytest.approx(0.025, abs=1e-6)


def test_800_has_18_owner_links(out):
    assert len([r for r in out["parcel_owners"] if r["parcel_id"] == "P_118661_800"]) == 18


def test_khata_old_and_new(out):
    p = next(r for r in out["parcels"] if r["parcel_id"] == "P_118661_798")
    assert p["khata_no"] == "155" and p["khata_original"] == "00155" and p["khata_old"] == "158"
    assert p["gata_code"] == "1186610798000012" and float(p["area_ha"]) == pytest.approx(0.025)
    assert p["is_primary"] == "True" and p["geom_quality"] == "verified_bbox"
    assert p["bbox_crs"] == "EPSG:32644" and float(p["bbox_minx"]) == pytest.approx(179996.135, abs=1e-3)


def test_part_plot_992_listed(out):
    p = next(r for r in out["parcels"] if r["parcel_id"] == "P_118661_992mi")
    assert p["is_part"] == "True" and p["area_ha"] == ""


def test_shared_owners_deduplicated_and_shanti_flagged(out):
    ids798 = {r["owner_id"] for r in out["parcel_owners"] if r["parcel_id"] == "P_118661_798"}
    ids800 = {r["owner_id"] for r in out["parcel_owners"] if r["parcel_id"] == "P_118661_800"}
    assert len(ids798 & ids800) >= 13
    assert any("शान्ति" in r["owner_a_name"] and "शान्ति" in r["owner_b_name"] for r in out["owner_matches"])


def test_every_parcel_area_has_provenance(out):
    prov = {(r["entity_id"], r["field"]) for r in out["provenance_bhulekh"]}
    for p in out["parcels"]:
        if p["area_ha"]:
            assert (p["parcel_id"], "area_ha") in prov


def test_admin_codes(out):
    codes = {(r["level"], r["code"]) for r in out["admin_units"]}
    assert {("state", "09"), ("district", "138"), ("tehsil", "00732"), ("village", "118661")} <= codes


def test_nasa_fill_becomes_null():
    rows = na.parse_power({"properties": {"parameter": {
        "T2M": {"20261202": -999.0, "20261201": 18.61},
        "PRECTOTCORR": {"20261202": -999.0, "20261201": 0.0},
        "ALLSKY_SFC_SW_DWN": {"20261202": -999.0, "20261201": 18.0}}}}, "SRC_X")
    d = {r["obs_date"]: r for r in rows}
    assert d["2026-12-02"]["temp_c"] is None and d["2026-12-02"]["temp_is_fill"] is True
    assert d["2026-12-01"]["solar_kwh_m2"] == pytest.approx(5.0)


def test_osm_assets_merged_and_alias_labelled():
    import json
    importlib.import_module("12_process_osm").main()
    feats = {f["properties"]["asset_id"]: f["properties"]
             for f in json.loads((PROCESSED / "infrastructure.geojson").read_text(encoding="utf-8"))["features"]}
    nh = feats["Road_NH_334"]
    assert {"alias": "NH-58", "kind": "former_designation", "confidence": "asserted_by_brief"} in nh["aliases"]
    assert len([k for k in feats if "Freight" in k or "EDFC" in k]) == 1
    assert feats["RailwayStation_Daurala"]["ref"] == "DRLA"


def test_admin_codes_verified_by_geodashboard(out):
    conf = {(r["level"], r["code"]): r["code_confidence"] for r in out["admin_units"]}
    assert conf[("district", "138")] == "verified" and conf[("tehsil", "00732")] == "verified"
    assert conf[("village", "118661")] == "verified"


@pytest.mark.parametrize("pid,area", [("P_118661_798", 0.025), ("P_118661_800", 0.127)])
def test_shares_sum_per_parcel(out, pid, area):
    links = [r for r in out["parcel_owners"] if r["parcel_id"] == pid]
    assert sum(float(r["share"]) for r in links) == pytest.approx(1.0)
    assert sum(float(r["share_area_ha"]) for r in links) == pytest.approx(area, abs=1e-6)


def test_check_shares_rejects_bad_sum():
    parcels = [{"parcel_id": "P", "area_ha": 0.1}]
    links = [{"parcel_id": "P", "share": 0.5, "share_area_ha": 0.05}]
    with pytest.raises(ValueError):
        bh.check_shares(parcels, links)


def test_khata_old_provenance_cites_798_only(out):
    rows = [r for r in out["provenance_bhulekh"] if r["field"] == "khata_old"]
    assert rows and all(r["source_id"] == "SRC_BHULEKH_798" for r in rows)
    assert all("158" in r["original_value"] for r in rows)
