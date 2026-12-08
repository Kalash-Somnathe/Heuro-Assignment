import importlib
import re
import pytest
from common import OUTPUTS

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def md():
    importlib.import_module("40_answer").main()
    return (OUTPUTS / "answers.md").read_text(encoding="utf-8")


def test_six_sections(md):
    for i in range(1, 7):
        assert re.search(rf"^## Q{i}\b", md, re.M), f"Q{i} missing"


def test_q1_owners_from_db(md):
    q1 = md.split("## Q2")[0]
    assert q1.count("| O_") == 16 and "अनुराधा चौहान" in q1 and "62/250" in q1


def test_q2_area(md):
    q2 = md.split("## Q2")[1].split("## Q3")[0]
    assert "0.025" in q2 and "hectare" in q2 and "250" in q2  # 250 m² equivalent


def test_q3_codes(md):
    q3 = md.split("## Q3")[1].split("## Q4")[0]
    for code in ("118661", "00732", "138", "09"):
        assert code in q3


def test_q4_infrastructure_with_caveat(md):
    q4 = md.split("## Q4")[1].split("## Q5")[0]
    assert "NH-334" in q4 and "NH-58" in q4 and "DRLA" in q4 and "BhuNaksha" in q4 and "verified_bbox" in q4


def test_q5_climate_and_fill_days(md):
    q5 = md.split("## Q5")[1].split("## Q6")[0]
    assert "2026-10" in q5 and "fill" in q5.lower() and "NDVI" in q5


def test_q6_graph_from_sparql(md):
    q6 = md.split("## Q6")[1]
    assert "SELECT" in q6 and "kg_parcel_798.png" in q6 and "ownedBy" in q6


def test_q5_counts_fill_days_per_variable(md):
    q5 = md.split("## Q5")[1].split("## Q6")[0]
    assert "solar_fill_days" in q5 and "precip_fill_days" in q5
    nov = next(l for l in q5.splitlines() if l.startswith("| 2026-11"))
    hdr = next(l for l in q5.splitlines() if l.startswith("| month"))
    cols = [c.strip() for c in hdr.strip("|").split("|")]
    vals = [c.strip() for c in nov.strip("|").split("|")]
    assert vals[cols.index("solar_fill_days")] == "1"
