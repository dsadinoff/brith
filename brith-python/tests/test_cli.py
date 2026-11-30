import io
import json

from brith.cli import encode_hebrew, fetch_sefaria, grab_parshiot, oduni

from .conftest import run_cli

ALIYAH_XML = """<?xml version="1.0"?>
<parshiot>
  <parsha id="Bereshit" hebrew="בראשית" verse="Genesis 1:1 - 6:8" haftara="Isaiah 42:5 - 43:10"
          sephardic="Isaiah 42:5 - 42:21">
    <fullkriyah>
      <aliyah num="1" begin="1:1" end="2:3" numverses="34"/>
      <aliyah num="2" begin="2:4" end="2:19" numverses="16"/>
      <aliyah num="M" begin="6:5" end="6:8" numverses="4"/>
    </fullkriyah>
  </parsha>
  <parsha id="Vayakhel-Pekudei" hebrew="ויקהל-פקודי" combined="Vayakhel-Pekudei" verse="Exodus 35:1 - 40:38"/>
  <parsha id="Noach" hebrew="נח" verse="Genesis 6:9 - 11:32" haftara="Isaiah 54:1 - 55:5; 56:1">
    <fullkriyah><aliyah num="1" begin="6:9" end="6:22" numverses="14"/></fullkriyah>
  </parsha>
</parshiot>
"""


def test_grab_parshiot(tmp_path):
    xml = tmp_path / "aliyah.xml"
    xml.write_text(ALIYAH_XML, encoding="utf-8")
    data = json.loads(run_cli(grab_parshiot.main, ["--file", str(xml)]))
    assert [p["name"] for p in data] == ["Bereshit", "Noach"]
    assert data[0]["manifest"] == [
        {"name": "בראשית", "passage": "Genesis.1.1-2.3"},
        {"name": "שני", "passage": "Genesis.2.4-2.19"},
        {"name": "מפטיר", "passage": "Genesis.6.5-6.8"},
        {"name": "הפטרה - אשקנז", "passages": ["Isaiah.42:5-43:10"]},
        {"name": "הפטרה - ספרדי", "passages": ["Isaiah.42:5-42:21"]},
    ]
    assert data[1]["manifest"][-1]["passages"] == ["Isaiah.54:1-55:5", "Isaiah.56:1-56:1"]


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
