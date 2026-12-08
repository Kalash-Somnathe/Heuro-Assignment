"""Answer the brief's six questions by running sql/questions/*.sql (PostGIS) and q6_graph.rq (SPARQL),
and write outputs/answers.md. Nothing in the answers is typed by hand: every table below is query output."""
import datetime as dt
import re

import rdflib

from common import CENTROID_UNCERTAINTY_M, ONTOLOGY, OUTPUTS, SQL, db_connect, utc_now

QUESTIONS = [
    ("Q1", "Who owns the selected parcel/khasra according to the source data?", "q1_owners.sql"),
    ("Q2", "What is its recorded area and normalized unit?", "q2_area.sql"),
    ("Q3", "Which village, tehsil, and district does it belong to (with official codes)?", "q3_admin.sql"),
    ("Q4", "What mapped infrastructure (roads, rail, canals) is nearby, and at what approximate distance?",
     "q4_infrastructure.sql"),
    ("Q5", "What are the recorded NASA climate / Earth-observation metrics for the parcel's coordinates?",
     "q5_climate_eo.sql"),
]


def md_table(cols, rows):
    def cell(v):
        if v is None:
            return "NULL"
        if isinstance(v, (dt.date, dt.datetime)):
            return v.isoformat()
        return str(v).replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]
    return "\n".join(out)


def run_sql_file(conn, path):
    """Run each statement in a .sql file; return [(statement_text, cols, rows)]."""
    text = path.read_text(encoding="utf-8")
    results = []
    # statements end with ';' at end of line (a ';' inside a comment is not a terminator)
    for stmt in [s.strip() for s in re.split(r";[ 	]*$", text, flags=re.M) if s.strip() and not all(
            ln.strip().startswith("--") or not ln.strip() for ln in s.splitlines())]:
        cur = conn.execute(stmt)
        results.append((stmt, [d.name for d in cur.description], cur.fetchall()))
    return results


NOTES = {
    "Q1": "Shares are the recorded fractions from khatauni column (7); share areas from column (8). Devanagari names "
          "are as recorded (verified); Latin names are rule-based transliterations (estimated). Owner records are "
          "de-duplicated across khasras 798 and 800 by normalized name + relation; see `heuro.owner_match` for "
          "flagged probable duplicates that were deliberately not merged.",
    "Q2": "Bigha conversion uses the western-UP pucca bigha (2,529.29 m²) and is an estimate; hectare and m² are exact "
          "conversions of the recorded value.",
    "Q3": "Village code 118661 appears on the Bhulekh record header; district 138, tehsil 00732 and village 118661 are "
          "also confirmed by the official UP Bhulekh GeoDashboard report (`SRC_GEODASHBOARD`). The state code 09 is as "
          "given in the brief (`asserted_by_brief`). Confidence columns above are read from `heuro.provenance`.",
    "Q4": f"Parcel geometry is the plot's bounding box from BhuNaksha (`geom_quality = verified_bbox`, EPSG:32644 "
          f"transformed to WGS 84); distances are measured from the box edge, and `uncertainty_m` is half the box "
          f"diagonal. A parcel without a BhuNaksha box would fall back to the village centroid "
          f"(±{CENTROID_UNCERTAINTY_M} m). All mapped "
          f"assets within 5 km are listed (rank_in_type 1 = nearest of its type). The NH-58 alias comes from the brief; OSM tags only NH334 (no old_ref). The canal "
          f"is unnamed in OSM; it is not asserted to be the brief's 'Mataur Canal / Daurala Distributary'.",
    "Q5": "NASA POWER point 29.1378 N, 77.7162 E (the brief's coordinates). -999 fill values are stored as NULL and "
          "counted per variable in `temp_fill_days` / `precip_fill_days` / `solar_fill_days` (days NASA had not yet published; solar lags temperature, so a month can have full temperature but missing solar days). Solar converted MJ/m²/day ÷ 3.6. NDVI = "
          "MOD13Q1 raw × 0.0001 at the 250 m pixel containing the point; GIBS rows are image references.",
}


def main():
    OUTPUTS.mkdir(exist_ok=True)
    md = ["# Answers to the six questions (generated)", "",
          f"Generated {utc_now()} by `scripts/40_answer.py` from PostGIS (`sql/questions/*.sql`) and the RDF knowledge "
          "graph (`sql/questions/q6_graph.rq`). Do not edit by hand - rerun `python run_all.py`.", "",
          "Selected parcel: **P_118661_798** (khasra 798, village Mataur 118661).", ""]
    with db_connect() as conn:
        for qid, question, fname in QUESTIONS:
            md += [f"## {qid}. {question}", ""]
            for stmt, cols, rows in run_sql_file(conn, SQL / "questions" / fname):
                md += ["```sql", stmt, "```", "", md_table(cols, rows), ""]
            md += [f"*Notes:* {NOTES[qid]}", ""]
        n_sources = conn.execute("select count(*) from heuro.source").fetchone()[0]
        n_prov = conn.execute("select count(*) from heuro.provenance").fetchone()[0]

    g = rdflib.Graph()
    g.parse(ONTOLOGY / "heuro.ttl")
    g.parse(ONTOLOGY / "kg.ttl")
    q6 = (SQL / "questions" / "q6_graph.rq").read_text(encoding="utf-8")
    res = g.query(q6)
    rows = [[str(x) if x is not None else "" for x in r] for r in res]
    md += ["## Q6. Show the relationship graph for the selected parcel.", "",
           f"SPARQL over `ontology/kg.ttl` ({len(g)} triples incl. ontology):", "", "```sparql", q6.strip(), "```", "",
           md_table([str(v) for v in res.vars], rows), "",
           "![Knowledge graph around P_118661_798](../ontology/kg_parcel_798.png)", "",
           f"*Provenance coverage:* {n_prov} provenance rows across {n_sources} sources "
           "(`heuro.provenance`, `heuro.source`).", ""]
    (OUTPUTS / "answers.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote", OUTPUTS / "answers.md")


if __name__ == "__main__":
    main()
