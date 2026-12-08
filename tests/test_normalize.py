import pytest
import normalize as N


# --- R-AREA ---------------------------------------------------------------
def test_area_hectare_devanagari_unit():
    r = N.parse_area("0.4500 हेक्टेयर")
    assert r["area_ha"] == pytest.approx(0.45) and r["unit_original"] == "hectare" and r["confidence"] == "verified"


def test_area_default_unit_from_header():
    r = N.parse_area("0.025000", default_unit="hectare")
    assert r["area_ha"] == pytest.approx(0.025) and r["confidence"] == "verified"


def test_area_bigha_is_estimated():
    r = N.parse_area("2 बीघा")
    assert r["area_ha"] == pytest.approx(0.505858) and r["confidence"] == "estimated"


def test_area_square_metres():
    assert N.parse_area("1000 sq m")["area_ha"] == pytest.approx(0.1)


def test_area_bhulekh_abbreviation():
    assert N.parse_area("0.0250है0")["area_ha"] == pytest.approx(0.025)


# --- R-HWY ----------------------------------------------------------------
@pytest.mark.parametrize("s", ["NH 334", "NH334", "NH-334", "National Highway 334", "nh-334"])
def test_highway_canonical(s):
    assert N.canon_highway(s)[0] == "NH-334"


def test_highway_alias_old_number():
    assert N.canon_highway("NH-58") == ("NH-334", "R-HWY-ALIAS")


def test_highway_non_highway():
    assert N.canon_highway("Daurala Road") == (None, None)


# --- R-FILL / R-UNITS -----------------------------------------------------
def test_fill_to_null():
    assert N.fill_to_null(-999.0) == (None, True)
    assert N.fill_to_null(-999) == (None, True)
    assert N.fill_to_null(25.38) == (25.38, False)


def test_mj_to_kwh():
    assert N.mj_to_kwh(19.67) == pytest.approx(5.4639, abs=1e-4)


# --- R-WS / R-ID ----------------------------------------------------------
def test_norm_ws_khasra_separator():
    assert N.norm_ws("798 / 1") == "798/1"
    assert N.norm_ws("  मटौर   ") == "मटौर"


def test_parse_khasra_part_plot():
    k = N.parse_khasra("992मि")
    assert k["base_no"] == "992" and k["is_part"] is True and k["khasra_no"] == "992मि"
    assert N.parse_khasra(" 798 ")["is_part"] is False


def test_norm_khata():
    assert N.norm_khata("00155") == "155"


# --- R-SCRIPT -------------------------------------------------------------
def test_translit_admin_names_table_wins():
    assert N.translit("मटौर") == "Mataur"
    assert N.translit("सरधना") == "Sardhana"
    assert N.translit("मेरठ") == "Meerut"


def test_translit_generic_person_name():
    assert N.translit("संजीव चौहान") == "Sanjeev Chauhan"


# --- owners / R-DUP -------------------------------------------------------
def test_owner_minor_with_guardian():
    o = N.parse_owner("3) अवंतिका नाबा0 आयु 8 वर्ष / संदीप चौहान सं0 श्रीमति अनुराधा चौहान माता स्वंय / मटौर")
    assert o["is_minor"] is True and o["age"] == 8
    assert "अनुराधा" in o["guardian"]
    assert o["name_core"] == "अवंतिका" and o["relation_name"] == "संदीप चौहान"


def test_owner_honorific_split():
    o = N.parse_owner("13) श्रीमति अनुराधा चौहान / संदीप चौहान / मटौर")
    assert o["honorific"] == "श्रीमति" and o["name_core"] == "अनुराधा चौहान" and o["address_original"] == "मटौर" and o["address_norm"] == "Mataur (resident)"


def test_owner_deceased_relation_marker_stripped():
    o = N.parse_owner("17) श्रीमति शान्ति / स्व0सरदार सिंह / नि. ग्राम")
    assert o["relation_name"] == "सरदार सिंह" and o["relation_deceased"] is True


def test_dedup_key_anusvara_variant_matches():
    a = N.parse_owner("5) जबर सिहं / राजेन्द्रपाल / ग्रामवासी")
    b = N.parse_owner("5) जबर सिंह / राजेन्द्रपाल / ग्रामवासी")
    assert a["dedup_key"] == b["dedup_key"]


def test_shanti_variants_not_merged_but_probable():
    a = N.parse_owner("15) श्रीमति शान्ति देवी / सरदार सिंह / नि.ग्राम")
    b = N.parse_owner("17) श्रीमति शान्ति / स्व0सरदार सिंह / नि. ग्राम")
    assert a["dedup_key"] != b["dedup_key"]
    assert N.probable_match(a, b) is True


def test_different_people_not_probable():
    a = N.parse_owner("8) भूप सिहं / सलेकचन्द / ग्रामवासी")
    b = N.parse_owner("9) रण सिहं / सलेकचन्द / ग्रामवासी")
    assert N.probable_match(a, b) is False


def test_translit_keeps_final_a_after_conjunct():
    assert N.translit("विरेन्द्र") == "Virendra"


def test_translit_word_final_long_i_is_i():
    assert N.translit("दीपाक्षी") == "Deepakshi"


def test_translit_drops_final_a_after_nd_cluster():
    assert N.translit("सलेकचन्द") == "Salekchand"
    assert N.translit("सुखवीरसिंह") == "Sukhveersingh"


@pytest.mark.parametrize("fn,inp,expected", [
    ("village", "मटौर", "Mataur"),
    ("village", "MATAUR", "Mataur"),
    ("road", "NH-58", "NH-334"),
    ("road", "NH 334", "NH-334"),
    ("khasra", "798 / 1", "798/1"),
    ("area", "0.4500 हेक्टेयर", (0.45, "hectare")),
    ("fill", -999.0, None),
])
def test_brief_section8_examples(fn, inp, expected):
    """The five provenance/normalization examples in section 8 of the Heuro brief."""
    if fn == "village":
        assert N.translit(inp) == expected
    elif fn == "road":
        assert N.canon_highway(inp)[0] == expected
    elif fn == "khasra":
        assert N.parse_khasra(inp)["khasra_no"] == expected
    elif fn == "area":
        r = N.parse_area(inp)
        assert (r["area_ha"], r["unit_original"]) == expected
    else:
        assert N.fill_to_null(inp)[0] is expected
