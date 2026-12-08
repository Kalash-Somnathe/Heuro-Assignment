import importlib
import pytest
import rdflib
from common import ONTOLOGY

pytestmark = pytest.mark.integration
PFX = """PREFIX ho: <https://example.org/heuro/ontology#>
PREFIX hd: <https://example.org/heuro/id/>
PREFIX prov: <http://www.w3.org/ns/prov#>
"""


@pytest.fixture(scope="module")
def g():
    importlib.import_module("30_build_kg").main()
    g = rdflib.Graph()
    g.parse(ONTOLOGY / "heuro.ttl")
    g.parse(ONTOLOGY / "kg.ttl")
    return g


@pytest.mark.parametrize("ask", [
    "hd:P_118661_798 ho:ownedBy ?o .",
    "hd:P_118661_798 ho:locatedIn hd:V_118661 .",
    "hd:V_118661 ho:locatedIn hd:T_00732 . hd:T_00732 ho:locatedIn hd:D_138 . hd:D_138 ho:locatedIn hd:S_09 .",
    "hd:P_118661_798 ho:near ?p . ?p ho:toAsset ?a . ?a ho:ref \"NH-334\" ; ho:alias \"NH-58\" . ?p ho:distanceMetres ?d .",
    "hd:P_118661_798 ho:hasClimateObservation hd:NASA_POWER_2026_10 .",
    "hd:P_118661_798 ho:observedIn ?s . ?s a ho:SatelliteObservation .",
    "hd:P_118661_798 ho:hasKhasra ?k . ?k ho:khasraNumber \"798\" .",
    "hd:P_118661_798 ho:recordedInKhata ?kh . hd:P_118661_800 ho:recordedInKhata ?kh .",
    "hd:KH_118661_155 ho:formerKhataNumber \"158\" .",
    "hd:NASA_POWER_2026_11 ho:solarFillDays 1 .",
    "hd:P_118661_798 ho:areaHectares ?a . ?a ho:value ?v ; prov:wasDerivedFrom hd:SRC_BHULEKH_798 .",
])
def test_kg_answers(g, ask):
    assert g.query(PFX + "ASK { " + ask + " }").askAnswer, ask


def test_transitive_located_in_reaches_state(g):
    # OWL TransitiveProperty declared; check with a SPARQL property path
    assert g.query(PFX + "ASK { hd:P_118661_798 ho:locatedIn+ hd:S_09 }").askAnswer
