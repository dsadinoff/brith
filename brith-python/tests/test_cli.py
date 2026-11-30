import io
import json
import unicodedata

import pytest

from brith.cli import encode_hebrew, fetch_sefaria, grab_parshiot, oduni

from .conftest import run_cli

ALIYOT_JSON = {
    "Bereshit": {
        "num": 1, "book": 1,
        "haft": {"k": "Isaiah", "b": "42:5", "e": "43:10"},
        "seph": {"k": "Isaiah", "b": "42:5", "e": "42:21"},
        "fullkriyah": {"1": ["1:1", "2:3"], "2": ["2:4", "2:19"],
                       "5": ["4:19", "4:22", "some sources use 4:19-26"], "M": ["6:5", "6:8"]},
        "weekday": {"1": ["1:1", "1:5"]},
    },
    "Vayakhel-Pekudei": {"num": [22, 23], "combined": True, "book": 2, "fullkriyah": {"1": ["35:1", "35:20"]}},
    "Shemot": {
        "num": 13, "book": 2,
        "haft": [{"k": "Isaiah", "b": "27:6", "e": "28:13"}, {"k": "Isaiah", "b": "29:22", "e": "29:23"}],
        "fullkriyah": {"1": ["1:1", "1:17"]},
    },
    "Vezot Haberakhah": {"num": 54, "book": 5, "haft": {"k": "Joshua", "b": "1:1", "e": "1:18"},
                         "fullkriyah": {"7": ["34:1", "34:12"]}},
}


def test_grab_parshiot(tmp_path):
    src = tmp_path / "aliyot.json"
    src.write_text(json.dumps(ALIYOT_JSON), encoding="utf-8")
    data = json.loads(run_cli(grab_parshiot.main, ["--file", str(src)]))
    assert [p["name"] for p in data] == ["Bereshit", "Shemot", "Vezot Haberakhah"]
    bereshit = grab_parshiot.PARSHA_HEBREW[1]
    assert unicodedata.normalize("NFD", bereshit) == unicodedata.normalize("NFD", "בְּרֵאשִׁית")
    assert data[0]["hebrew"] == bereshit
    assert data[0]["manifest"] == [
        {"name": bereshit, "passage": "Genesis.1.1-2.3"},
        {"name": "שני", "passage": "Genesis.2.4-2.19"},
        {"name": "חמישי", "passage": "Genesis.4.19-4.22"},
        {"name": "מפטיר", "passage": "Genesis.6.5-6.8"},
        {"name": "הפטרה - אשקנז", "passages": ["Isaiah.42:5-43:10"]},
        {"name": "הפטרה - ספרדי", "passages": ["Isaiah.42:5-42:21"]},
    ]
    assert data[1]["manifest"][-1] == {
        "name": "הפטרה - אשקנז", "passages": ["Isaiah.27:6-28:13", "Isaiah.29:22-29:23"]}
    assert data[2]["manifest"] == [
        {"name": "שביעי", "passage": "Deuteronomy.34.1-34.12"},
        {"name": "הפטרה - אשקנז", "passages": ["Joshua.1:1-1:18"]},
    ]


def test_grab_parshiot_unknown_parsha_number(tmp_path):
    src = tmp_path / "aliyot.json"
    src.write_text(json.dumps({"Mystery": {"num": 99, "book": 1, "fullkriyah": {}}}), encoding="utf-8")
    with pytest.raises(ValueError, match="no Hebrew name for parsha 99"):
        grab_parshiot.main(["--file", str(src)], stdout=io.StringIO())


def test_oduni():
    out = run_cli(oduni.main, [], stdin=io.StringIO("א \n"))
    assert out == (
        "א\t[0x5d0]\tHEBREW LETTER ALEF\n"
        "[0x20]\t[0x20]\tSPACE\n"
        "[0xa]\t[0xa]\tLINE FEED\n"
    )
    assert run_cli(oduni.main, ["-s", "-h"], stdin=io.StringIO("א")) == "HEBREW LETTER ALEF\n"


def test_fetch_sefaria_manifest(tmp_path):
    class FakeSefaria:
        def fetch(self, spec):
            return f"<{spec}>"

    manifest = tmp_path / "m.json"
    manifest.write_text(json.dumps([{"name": "n", "passage": "P.1.1"}, {"literal": "--"}]), encoding="utf-8")
    out = run_cli(fetch_sefaria.main, ["-j", str(manifest)], sefaria=FakeSefaria())
    assert out == "[n]\n<P.1.1>\n--\n"


def test_encode_debug_reorder(tmp_path):
    f = tmp_path / "in.txt"
    f.write_text("\N{HEBREW LETTER BET}\N{HEBREW POINT PATAH}\N{HEBREW POINT DAGESH OR MAPIQ}\n", encoding="utf-8")
    out = run_cli(encode_hebrew.main, ["-d", "-m", "ALL", str(f)])
    assert out == "\N{HEBREW POINT DAGESH OR MAPIQ}\N{HEBREW LETTER BET}\N{HEBREW POINT PATAH}\n"
