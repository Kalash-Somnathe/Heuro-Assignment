"""Shared paths, raw-file saving with metadata, provenance records and DB access."""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import os
import pathlib
from typing import NamedTuple

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
SQL = ROOT / "sql"
ONTOLOGY = ROOT / "ontology"

USER_AGENT = "heuro-assignment/0.1 (data-normalization challenge)"

# Study area constants (from the Heuro brief, section 1)
STUDY_LAT = 29.137756
STUDY_LON = 77.716220
VILLAGE_CODE = "118661"
PRIMARY_PARCEL = "P_118661_798"
CENSUS_AREA_HA = 489.94
# radius of a circle with the census village area: sqrt(4,899,400 m2 / pi)
CENTROID_UNCERTAINTY_M = 1249


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def save_raw(rel_path: str, content: bytes, url: str, method: str, extra: dict | None = None) -> pathlib.Path:
    """Write an untouched raw payload plus <name>.meta.json (url, access time, sha256, method)."""
    p = RAW / rel_path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(content)
    meta = {"url": url, "access_utc": utc_now(), "sha256": hashlib.sha256(content).hexdigest(),
            "bytes": len(content), "method": method}
    if extra:
        meta.update(extra)
    p.with_name(p.name + ".meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def read_meta(raw_file: pathlib.Path) -> dict:
    m = raw_file.with_name(raw_file.name + ".meta.json")
    return json.loads(m.read_text(encoding="utf-8")) if m.exists() else {}


class Prov(NamedTuple):
    entity_table: str
    entity_id: str
    field: str
    source_id: str
    original_value: str | None
    normalized_value: str | None
    rule_id: str
    confidence: str  # verified | estimated | unknown | asserted_by_brief


def write_csv(path: pathlib.Path, rows: list[dict], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fieldnames})


def read_csv(path: pathlib.Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_env() -> dict:
    env = {}
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    for k in ("PGHOST", "PGPORT", "PGUSER", "PGPASSWORD", "PGDATABASE"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def db_connect():
    import psycopg
    e = load_env()
    return psycopg.connect(host=e.get("PGHOST", "localhost"), port=e.get("PGPORT", "5432"),
                           user=e.get("PGUSER", "postgres"), password=e.get("PGPASSWORD"),
                           dbname=e.get("PGDATABASE", "heuro"))
