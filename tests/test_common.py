import hashlib, json
import common


def test_save_raw_writes_meta(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "RAW", tmp_path)
    p = common.save_raw("x/y.bin", b"x", url="https://example.org/y", method="test")
    assert p.read_bytes() == b"x"
    meta = json.loads(p.with_name(p.name + ".meta.json").read_text(encoding="utf-8"))
    assert meta["sha256"] == hashlib.sha256(b"x").hexdigest()
    assert meta["access_utc"].endswith("Z")
    assert meta["url"] == "https://example.org/y" and meta["method"] == "test"
