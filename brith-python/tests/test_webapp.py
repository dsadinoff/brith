import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "webapp"))

import app as webapp  # noqa: E402
from brith.sefaria import SefariaError  # noqa: E402

from .conftest import FIXTURES  # noqa: E402


class FakeSefaria:
    calls = []

    def fetch(self, spec):
        FakeSefaria.calls.append(("fetch", spec))
        return "\N{HEBREW LETTER ALEF}"

    def fetch_via_manifest(self, manifest):
        FakeSefaria.calls.append(("manifest", manifest))
        return "\N{HEBREW LETTER BET}"


class FailingSefaria:
    def fetch_via_manifest(self, manifest):
        raise SefariaError("failed to get x, 404 Not Found")


@pytest.fixture
def client():
    FakeSefaria.calls = []
    return webapp.create_app(sefaria_factory=FakeSefaria).test_client()


@pytest.mark.parametrize("path", ["/", "/translate"])
def test_redirects(client, path):
    r = client.get(path)
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/transcode")


def test_transcode_page(client):
    r = client.get("/transcode")
    assert r.status_code == 200
    body = r.get_data(as_text=True)
    assert "BRiTH Transcoder" in body
    assert "/js/brith.js" in body
    assert "plupload" not in body


@pytest.mark.parametrize("path", ["/js/brith.js", "/css/brith.css", "/data/parshiot.js", "/favicon.ico"])
def test_static(client, path):
    assert client.get(path).status_code == 200


def test_translate_file_matches_golden_brf(client):
    data = {
        "file": (io.BytesIO((FIXTURES / "pangram.ashkenaz").read_bytes()), "pangram.ashkenaz"),
        "dageshMode": "HEH_BCFT",
        "name": "pangram.ashkenaz/../x",
    }
    r = client.post("/translate-file", data=data, content_type="multipart/form-data")
    assert r.status_code == 200
    j = r.get_json()
    assert j["brf"] == (FIXTURES / "pangram.ashkenaz.CP.HEH_BCFT.brf").read_text(encoding="utf-8")
    assert j["filename"] == "output-pangram.ashkenaz_.._x.brf"
    assert j["hebrew"].startswith('<span class="tr-word" id="tr-1">')
    assert j["braille"].startswith('<span class="br-word" id="br-1">')
    assert '<span class="taam">' in j["braille"]


def test_translate_file_missing_file(client):
    r = client.post("/translate-file", data={}, content_type="multipart/form-data")
    assert r.status_code == 400
    assert "no file" in r.get_json()["error"]


def test_translate_file_not_utf8(client):
    data = {"file": (io.BytesIO(b"\xff\xfe\x00"), "bad.txt")}
    r = client.post("/translate-file", data=data, content_type="multipart/form-data")
    assert r.status_code == 400


def test_translate_file_bad_dagesh_mode(client):
    data = {"file": (io.BytesIO("א".encode()), "a.txt"), "dageshMode": "NOPE"}
    r = client.post("/translate-file", data=data, content_type="multipart/form-data")
    assert r.status_code == 400
    assert "dagesh" in r.get_json()["error"]


def test_translate_sefaria_manifest(client):
    manifest = [{"name": "x", "passage": "Genesis.1.1-2.3"}]
    r = client.post("/translate-sefaria", json={"manifest": manifest, "dageshMode": "ALL"})
    assert r.status_code == 200
    j = r.get_json()
    assert j["filename"] == "output-Genesis.1.1-2.3.brf"
    assert j["brf"] == "V"
    assert FakeSefaria.calls == [("manifest", manifest)]


def test_translate_sefaria_default_spec(client):
    r = client.post("/translate-sefaria", json={})
    assert r.status_code == 200
    assert r.get_json()["filename"] == "output-Exodus_1.5-10.brf"
    assert FakeSefaria.calls == [("fetch", "Exodus:1.5-10")]


def test_translate_sefaria_bad_body(client):
    r = client.post("/translate-sefaria", data="not json", content_type="application/json")
    assert r.status_code == 400


def test_translate_sefaria_upstream_failure():
    c = webapp.create_app(sefaria_factory=FailingSefaria).test_client()
    r = c.post("/translate-sefaria", json={"manifest": [{"name": "x", "passage": "Nope"}]})
    assert r.status_code == 502
    assert "Sefaria" in r.get_json()["error"]
