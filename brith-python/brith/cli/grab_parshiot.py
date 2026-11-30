"""brith-grabparshiot: build per-parsha Sefaria manifests from hebcal's aliyah.xml.

Port of the Perl script ``bin/grabparshiot``.  Prints a JSON array of
``{name, hebrew, manifest: [{name, passage} | {name, passages}]}``.
"""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET

import requests

SOURCE = "https://raw.githubusercontent.com/hebcal/dotcom/master/hebcal.com/dist/aliyah.xml"

ALIYAH_NAMES = {
    "2": "שני",
    "3": "שלישי",
    "4": "רביעי",
    "5": "חמישי",
    "6": "שישי",
    "7": "שביעי",
    "M": "מפטיר",
}

HAFTARA_NAMES = {
    "haftara": "הפטרה - אשקנז",
    "sephardic": "הפטרה - ספרדי",
}

_HAFTARA_SPEC_RE = re.compile(r"^([^0-9]+) ([0-9:; -]+)$")
_LOCATION_RE = re.compile(r"([^ -]+)(?: - (.+))?")


def num2name(rec, num):
    if num == "1":
        return rec["hebrew"]
    return ALIYAH_NAMES.get(num)


def parse_parshiot(xml_bytes):
    root = ET.fromstring(xml_bytes)
    parshiot = []
    for node in root.iter("parsha"):
        parsha = {k: node.get(k) for k in ("id", "hebrew", "combined", "verse", "haftara", "sephardic")}
        parsha["aliyot"] = [
            {k: a.get(k) for k in ("num", "begin", "end", "numverses")}
            for a in node.findall("fullkriyah/aliyah")
        ]
        parshiot.append(parsha)
    return parshiot


def build_manifests(parshiot):
    manifests = []
    for parsha in parshiot:
        rec = {"name": parsha["id"], "hebrew": parsha["hebrew"]}
        if parsha.get("combined"):
            continue
        manifests.append(rec)
        manifest = []
        book = re.sub(r" .*", "", parsha["verse"] or "", count=1, flags=re.S)
        for aliyah in parsha["aliyot"]:
            beg = aliyah["begin"].replace(":", ".")
            end = aliyah["end"].replace(":", ".")
            manifest.append({"name": num2name(rec, aliyah["num"]), "passage": f"{book}.{beg}-{end}"})

        for src_key in ("haftara", "sephardic"):
            spec = parsha.get(src_key)
            if not spec:
                continue
            m = _HAFTARA_SPEC_RE.match(spec)
            if not m:
                raise ValueError(f"bad spec: {spec}, parsha = {parsha!r}")
            hbook, locations = m.group(1).replace(" ", "_"), m.group(2)
            refs = []
            for location in re.split(r"; ?", locations):
                lm = _LOCATION_RE.search(location)
                if not lm:
                    raise ValueError(f"bad location {location}")
                beg = lm.group(1)
                end = lm.group(2) or beg
                refs.append(f"{hbook}.{beg}-{end}")
            manifest.append({"name": HAFTARA_NAMES[src_key], "passages": refs})

        rec["manifest"] = manifest
    return manifests


def main(argv=None, stdout=None, session=None):
    p = argparse.ArgumentParser(prog="brith-grabparshiot", description=__doc__)
    p.add_argument("--source", default=SOURCE, help="URL of hebcal aliyah.xml")
    p.add_argument("--file", help="read aliyah.xml from a local file instead")
    args = p.parse_args(argv)

    if args.file:
        with open(args.file, "rb") as fh:
            xml_bytes = fh.read()
    else:
        res = (session or requests).get(args.source, timeout=60)
        res.raise_for_status()
        xml_bytes = res.content

    out = stdout or open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    out.write(json.dumps(build_manifests(parse_parshiot(xml_bytes)), ensure_ascii=False, separators=(",", ":")))
    out.write("\n")
    out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
