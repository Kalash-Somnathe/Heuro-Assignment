import importlib
import pytest
from common import db_connect

pytestmark = pytest.mark.integration
loader = importlib.import_module("20_load_db")


def counts():
    with db_connect() as c:
        q = lambda s: c.execute(s).fetchone()[0]
        return (q("select count(*) from heuro.parcel_owner where parcel_id='P_118661_798'"),
                q("select count(*) from heuro.provenance"),
                q("select count(*) from heuro.infrastructure"))


def test_load_is_idempotent():
    loader.main()
    first = counts()
    loader.main()
    assert counts() == first
    assert first[0] == 16 and first[1] > 100 and first[2] >= 5


def test_parcel_has_bhunaksha_bbox_geometry():
    loader.main()
    with db_connect() as c:
        row = c.execute("select geom_quality, geom_uncertainty_m, GeometryType(geom::geometry), "
                        "ST_Y(ST_Centroid(geom::geometry)), ST_X(ST_Centroid(geom::geometry)), "
                        "ST_Distance(geom, ST_Point(77.716220, 29.137756, 4326)::geography) "
                        "from heuro.parcel where parcel_id='P_118661_798'").fetchone()
    assert row[0] == "verified_bbox" and float(row[1]) == pytest.approx(20.8, abs=0.2)
    assert row[2] == "POLYGON"
    assert 29.12 < row[3] < 29.16 and 77.69 < row[4] < 77.74   # inside Mataur
    assert row[5] < 1500                                       # within the village radius of the brief's centroid
