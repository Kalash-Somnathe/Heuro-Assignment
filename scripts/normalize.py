"""Normalization rules. Every function documents the rule ID it implements (see README rule table).

R-WS     whitespace / Unicode NFC / separator cleanup
R-ID     identifier canonicalisation (codes kept as text, leading zeros)
R-SCRIPT Devanagari -> Latin (official-name table first, then rule-based transliteration)
R-AREA   area parsing + unit standardisation to hectares
R-HWY    highway designations -> canonical 'NH-<n>', old numbers resolved via alias table
R-FILL   NASA / MODIS sentinel fill values -> NULL
R-UNITS  unit conversion (MJ/m2/day -> kWh/m2/day)
R-DUP    owner de-duplication keys and probable-match detection
R-ADDR   address phrases meaning "resident of this village" -> canonical form
"""
from __future__ import annotations

import re
import unicodedata

from indic_transliteration import sanscript

# ---------------------------------------------------------------- R-WS / R-ID
def norm_ws(s: str | None) -> str:
    """R-WS: NFC, trim, collapse runs of whitespace, remove spaces around '/' separators."""
    if s is None:
        return ""
    s = unicodedata.normalize("NFC", str(s))
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"\s*/\s*", "/", s) if re.fullmatch(r"[\d\s/]+", s) else s


def parse_khasra(s: str) -> dict:
    """R-WS: '992मि' -> base 992, is_part (मि = मिनजुमला, a part of the plot)."""
    original = s
    k = norm_ws(s)
    m = re.match(r"^(\d+)(?:/(\d+))?\s*(मि0?|मि\.)?$", k)
    if not m:
        return {"khasra_no": k, "base_no": k, "sub_no": None, "is_part": False, "original": original}
    return {"khasra_no": k, "base_no": m.group(1), "sub_no": m.group(2), "is_part": bool(m.group(3)),
            "original": original}


def norm_khata(s: str) -> str:
    """R-ID: '00155' -> '155' (the zero-padded original is stored alongside)."""
    return norm_ws(s).lstrip("0") or "0"


# ---------------------------------------------------------------- R-SCRIPT
ADMIN_NAMES = {
    "उत्तर प्रदेश": "Uttar Pradesh", "मेरठ": "Meerut", "सरधना": "Sardhana", "मटौर": "Mataur",
    "दौराला": "Daurala", "नंगली मजरा मटौर": "Nangli Majra Mataur", "कनौडा": "Kanauda",
}
COMMON_WORDS = {
    "सिंह": "Singh", "सिहं": "Singh", "देवी": "Devi", "कुमार": "Kumar", "चौहान": "Chauhan",
    "श्रीमति": "Smt", "श्रीमती": "Smt", "श्री": "Shri",
}


def _schwa_delete(w: str) -> str:
    """Hindi schwa deletion on an IAST word: drop the final short 'a', then any short 'a'
    in a V C _a_ C V context (scanning right to left)."""
    V = "aāiīuūeoṛ"
    # tokenise into vowels / consonants (IAST digraphs kh gh ch jh ṭh ḍh th dh ph bh)
    toks = re.findall(r"ai|au|[kgcjṭḍtdpb]h|.", w)
    is_v = [t[0] in V for t in toks]
    # final short a is silent, except after a cluster ending in r/y/v (विरेन्द्र -> Virendra)
    if len(toks) > 2 and toks[-1] == "a" and not is_v[-2] and (is_v[-3] or toks[-2] not in ("r", "y", "v")):
        toks.pop(); is_v.pop()
    for i in range(len(toks) - 3, 1, -1):
        if toks[i] == "a" and not is_v[i - 1] and is_v[i - 2] and i + 2 < len(toks) \
                and not is_v[i + 1] and is_v[i + 2]:
            toks.pop(i); is_v.pop(i)
    return "".join(toks)


_LATIN_MAP = [("ṃh", "ngh"), ("ṃ", "n"), ("ṁ", "n"), ("kṣ", "ksh"), ("ṣ", "sh"), ("ś", "sh"),
              ("ch", "chh"), ("c", "ch"), ("chhh", "chh"), ("ṇ", "n"), ("ñ", "n"), ("ṅ", "n"),
              ("ṭ", "t"), ("ḍ", "d"), ("ṛ", "ri"), ("ḥ", "h"), ("ā", "a"), ("ī", "ee"), ("ū", "oo")]


def _translit_word(w: str) -> str:
    if w in COMMON_WORDS:
        return COMMON_WORDS[w]
    if not re.search(r"[ऀ-ॿ]", w):
        return w
    iast = sanscript.transliterate(w, sanscript.DEVANAGARI, sanscript.IAST)
    iast = _schwa_delete(iast)
    iast = iast.replace("siṃh", "singh")
    iast = re.sub(r"ī$", "i", iast)  # word-final long i is conventionally written 'i'
    for a, b in _LATIN_MAP:
        iast = iast.replace(a, b)
    return iast[:1].upper() + iast[1:]


def translit(dev: str) -> str:
    """R-SCRIPT: official admin names first (ADMIN_NAMES), else word-by-word rule transliteration.
    Runs locally: names are never sent to an external service."""
    s = norm_ws(dev)
    if s in ADMIN_NAMES:
        return ADMIN_NAMES[s]
    if not re.search(r"[ऀ-ॿ]", s):
        latin = {v.upper(): v for v in ADMIN_NAMES.values()}
        return latin.get(s.upper(), s.title() if s.isupper() else s)  # 'MATAUR' -> 'Mataur'
    return " ".join(_translit_word(w) for w in s.split(" ") if w)


def script_of(s: str) -> str:
    return "Devanagari" if re.search(r"[ऀ-ॿ]", s or "") else "Latin"


# ---------------------------------------------------------------- owners / R-DUP / R-ADDR
_HONORIFIC = re.compile(r"^(श्रीमति|श्रीमती|श्री)\s*")
_MINOR = re.compile(r"(नाबा0|ना0बा0|नाबालिग)")
_AGE = re.compile(r"आयु\s*(\d+)\s*वर्ष")
_REL_PREFIX = re.compile(r"^(पुत्री|पुत्र|पत्नी)\s+")
_DECEASED = re.compile(r"^(स्व0|स्व\.|स्वर्गीय)\s*")
_GUARDIAN_TAIL = re.compile(r"\s*माता\s*(स्वंय|स्वयं)\s*$")
RESIDENT_PHRASES = {"नि.ग्राम", "नि. ग्राम", "ग्रामवासी", "मटौर", "नि0ग्राम"}


def _key(s: str) -> str:
    """Spelling-variant folding for matching only (never shown): सिहं->सिंह, chandrabindu->anusvara,
    श्रीमती->श्रीमति, drop nukta, collapse spaces."""
    s = unicodedata.normalize("NFC", s or "")
    s = s.replace("िहं", "िंह").replace("ँ", "ं").replace("़", "")
    s = s.replace("श्रीमती", "श्रीमति")
    return re.sub(r"\s+", " ", s).strip()


def _split_relation(rel: str) -> tuple[str, str | None, bool]:
    rel = norm_ws(rel)
    kind = None
    m = _REL_PREFIX.match(rel)
    if m:
        kind, rel = m.group(1), rel[m.end():]
    deceased = bool(_DECEASED.match(rel))
    rel = _DECEASED.sub("", rel)
    return norm_ws(rel), kind, deceased


def parse_owner(cell: str) -> dict:
    """Parse one Bhulekh column-(2) entry: 'n) NAME / FATHER-HUSBAND-GUARDIAN / ADDRESS'."""
    original = norm_ws(cell)
    body = re.sub(r"^\d+(\.\d+)?\)\s*", "", original)
    parts = [norm_ws(p) for p in body.split("/")]
    name_part, address = parts[0], (parts[-1] if len(parts) > 1 else "")
    middle = parts[1:-1]

    honorific = None
    m = _HONORIFIC.match(name_part)
    if m:
        honorific, name_part = m.group(1), name_part[m.end():]
    is_minor = bool(_MINOR.search(name_part))
    age_m = _AGE.search(name_part)
    age = int(age_m.group(1)) if age_m else None
    name_part = norm_ws(_AGE.sub("", _MINOR.sub("", name_part)))

    relation, relation_kind, deceased, guardian = "", None, False, None
    inline = re.search(r"\s(पुत्री|पुत्र|पत्नी)\s", " " + name_part + " ")
    if inline:  # e.g. 'शिवाली पुत्री संजीव चौहान' ; guardian then sits in the middle part
        name_core = norm_ws(name_part[: inline.start()])
        relation, relation_kind, deceased = _split_relation(name_part[inline.start():])
        if middle:
            guardian = norm_ws(_GUARDIAN_TAIL.sub("", _HONORIFIC.sub("", middle[0])))
    else:
        name_core = name_part
        if middle:
            rel = middle[0]
            if "सं0" in rel:
                rel, g = rel.split("सं0", 1)
                guardian = norm_ws(_GUARDIAN_TAIL.sub("", _HONORIFIC.sub("", norm_ws(g))))
            relation, relation_kind, deceased = _split_relation(rel)

    addr_norm = "Mataur (resident)" if address in RESIDENT_PHRASES else address
    return {
        "name_original": original, "honorific": honorific, "name_core": name_core,
        "relation_name": relation, "relation_kind": relation_kind, "relation_deceased": deceased,
        "guardian": guardian, "is_minor": is_minor, "age": age,
        "address_original": address, "address_norm": addr_norm,
        "name_latin": translit(name_core), "relation_latin": translit(relation) if relation else "",
        "name_script": script_of(name_core),
        "owner_type": "individual_minor" if is_minor else "individual",
        "dedup_key": _key(name_core) + "|" + _key(relation),
    }


def probable_match(a: dict, b: dict) -> bool:
    """R-DUP: same relation (after folding) and one name's tokens are a leading subset of the other's
    (e.g. 'शान्ति' vs 'शान्ति देवी'). Flags for review; never auto-merges."""
    if a["dedup_key"] == b["dedup_key"]:
        return False
    if _key(a["relation_name"]) != _key(b["relation_name"]) or not a["relation_name"]:
        return False
    ta, tb = _key(a["name_core"]).split(), _key(b["name_core"]).split()
    short, long_ = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    return bool(short) and long_[: len(short)] == short


# ---------------------------------------------------------------- R-AREA
BIGHA_M2 = 2529.29  # pucca bigha, western UP; region-dependent -> 'estimated'
_UNITS = [
    (r"हेक्टेयर|हैक्टे0|हैक्टेयर|हे0|हे०|है0|hectares?|ha\b", "hectare"),
    (r"वर्ग\s*मीटर|sq\.?\s*m|sqm|m2|m²", "sqm"),
    (r"बीघा|bigha", "bigha"),
]


def parse_area(text: str, default_unit: str | None = None) -> dict:
    """R-AREA: parse '<number><unit>' and convert to hectares."""
    t = norm_ws(text)
    m = re.search(r"(\d+(?:\.\d+)?)", t)
    if not m:
        return {"area_ha": None, "unit_original": None, "rule_id": "R-AREA", "confidence": "unknown"}
    val = float(m.group(1))
    rest = t[m.end():]
    unit = default_unit
    for pat, u in _UNITS:
        if re.search(pat, rest, re.I):
            unit = u
            break
    if unit == "hectare":
        ha, conf = val, "verified"
    elif unit == "sqm":
        ha, conf = val / 10000.0, "verified"
    elif unit == "bigha":
        ha, conf = val * BIGHA_M2 / 10000.0, "estimated"
    else:
        ha, conf = None, "unknown"
    return {"area_ha": round(ha, 6) if ha is not None else None, "unit_original": unit,
            "rule_id": "R-AREA", "confidence": conf}


# ---------------------------------------------------------------- R-HWY
HWY_ALIASES = {"NH-58": "NH-334"}  # pre-2010 national highway number for this Meerut stretch


def canon_highway(s: str | None) -> tuple[str | None, str | None]:
    """R-HWY: 'NH 334' / 'NH334' / 'National Highway 334' -> 'NH-334'; old numbers resolved via alias."""
    if not s:
        return None, None
    m = re.fullmatch(r"(?:nh|national\s+highway)\s*-?\s*(\d+[a-z]?)", norm_ws(s), re.I)
    if not m:
        return None, None
    c = f"NH-{m.group(1).upper()}"
    if c in HWY_ALIASES:
        return HWY_ALIASES[c], "R-HWY-ALIAS"
    return c, "R-HWY"


# ---------------------------------------------------------------- R-FILL / R-UNITS
def fill_to_null(v, fills=(-999, -999.0)) -> tuple[float | None, bool]:
    """R-FILL: NASA POWER sentinel -999 -> (None, True)."""
    if v is None:
        return None, False
    return (None, True) if float(v) in [float(f) for f in fills] else (float(v), False)


def mj_to_kwh(v: float) -> float:
    """R-UNITS: MJ/m2/day -> kWh/m2/day (1 kWh = 3.6 MJ)."""
    return v / 3.6
