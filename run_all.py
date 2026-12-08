"""Run the whole pipeline in order: fetch -> process -> load PostGIS -> build KG -> diagrams -> answers.

    python run_all.py             # reuse committed raw files (reproducible offline except the DB)
    python run_all.py --refresh   # re-download NASA / OSM / GIBS / MODIS (Bhulekh captures are never re-fetched)
"""
import subprocess
import sys
from pathlib import Path

STAGES = ["01_fetch_nasa_power", "02_fetch_osm", "03_fetch_gibs", "04_fetch_modis_ndvi",
          "10_process_bhulekh", "11_process_nasa", "12_process_osm", "13_process_eo",
          "20_load_db", "30_build_kg", "31_draw_diagrams", "40_answer"]


def main():
    scripts = Path(__file__).resolve().parent / "scripts"
    extra = ["--refresh"] if "--refresh" in sys.argv else []
    for s in STAGES:
        print(f"==> {s}", flush=True)
        r = subprocess.run([sys.executable, "-X", "utf8", str(scripts / f"{s}.py"), *extra], cwd=scripts)
        if r.returncode != 0:
            sys.exit(f"stage {s} failed with exit code {r.returncode}")
    print("done: see outputs/answers.md")


if __name__ == "__main__":
    main()
