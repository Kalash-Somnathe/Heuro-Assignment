import importlib
import pathlib

fetch = importlib.import_module("01_fetch_nasa_power")
proc = importlib.import_module("11_process_nasa")


def test_nov_pull_not_refetched_on_a_later_day(tmp_path, monkeypatch):
    (tmp_path / "nasa_power").mkdir()
    for n in ("power_daily_20261001_20261031.json", "power_daily_20261101_20261206.json"):
        (tmp_path / "nasa_power" / n).write_text("{}")
    monkeypatch.setattr(fetch, "RAW", tmp_path)
    monkeypatch.setattr(fetch.requests, "get", lambda *a, **k: (_ for _ in ()).throw(AssertionError("network used")))
    fetch.main(refresh=False)   # must not download a new 20261101_<yesterday> file


def test_processor_uses_latest_file_per_start_date():
    names = ["power_daily_20261001_20261031.json", "power_daily_20261101_20261206.json",
             "power_daily_20261101_20261207.json"]
    picked = proc.select_files([pathlib.Path(n) for n in names])
    assert [p.name for p in picked] == ["power_daily_20261001_20261031.json", "power_daily_20261101_20261207.json"]
