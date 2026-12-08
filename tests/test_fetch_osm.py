import importlib
import pytest

osm = importlib.import_module("02_fetch_osm")


class FakeResp:
    def __init__(self, status, text):
        self.status_code, self.text, self.content = status, text, text.encode()

    def json(self):
        import json
        return json.loads(self.text)


def test_overpass_rejects_html_then_uses_next_endpoint(monkeypatch):
    calls = []
    replies = [FakeResp(502, "<html>busy</html>"), FakeResp(200, '{"elements": [{"id": 1}]}')]

    def fake_post(url, data=None, headers=None, timeout=None):
        calls.append(url)
        return replies[len(calls) - 1]

    monkeypatch.setattr(osm.requests, "post", fake_post)
    monkeypatch.setattr(osm.time, "sleep", lambda s: None)
    data, raw, url = osm.overpass_query("q", ["https://a/api", "https://b/api"], tries=2)
    assert len(calls) == 2 and data["elements"] == [{"id": 1}] and url == "https://b/api"


def test_overpass_raises_when_all_fail(monkeypatch):
    monkeypatch.setattr(osm.requests, "post", lambda *a, **k: FakeResp(429, "Too many"))
    monkeypatch.setattr(osm.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError):
        osm.overpass_query("q", ["https://a/api"], tries=2)


@pytest.mark.parametrize("bad", [
    '{"remark": "runtime error: Query timed out in \\"query\\" at line 3", "elements": [{"id": 9}]}',
    '{"elements": []}',
])
def test_overpass_retries_on_runtime_error_or_empty(monkeypatch, bad):
    calls = []
    replies = [FakeResp(200, bad), FakeResp(200, '{"elements": [{"id": 1}]}')]

    def fake_post(url, data=None, headers=None, timeout=None):
        calls.append(url)
        return replies[len(calls) - 1]

    monkeypatch.setattr(osm.requests, "post", fake_post)
    monkeypatch.setattr(osm.time, "sleep", lambda s: None)
    data, raw, url = osm.overpass_query("q", ["https://a/api", "https://b/api"], tries=2)
    assert len(calls) == 2 and data["elements"] == [{"id": 1}]
