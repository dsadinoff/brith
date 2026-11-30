"""brith-grabparshiot: build per-parsha Sefaria manifests from hebcal-leyning's aliyot.json.

Port of the Perl script ``bin/grabparshiot``.  That script read hebcal's
``aliyah.xml``, which is no longer published; this reads the replacement
``aliyot.json`` from the hebcal-leyning project.  The output format is the
same: a JSON array of
``{name, hebrew, manifest: [{name, passage} | {name, passages}]}``.
"""

import argparse
import json
import sys

import requests

SOURCE = "https://raw.githubusercontent.com/hebcal/hebcal-leyning/refs/heads/main/src/aliyot.json"

BOOKS = {1: "Genesis", 2: "Exodus", 3: "Leviticus", 4: "Numbers", 5: "Deuteronomy"}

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
    "haft": "הפטרה - אשקנז",
    "seph": "הפטרה - ספרדי",
}

# aliyot.json has no Hebrew names.  These pointed names, keyed by parsha
# number, are the ones hebcal's old aliyah.xml supplied.
PARSHA_HEBREW = {
    1: "בְּרֵאשִׁית",  # Bereshit
    2: "נֹחַ",  # Noach
    3: "לֶךְ־לְךָ",  # Lech-Lecha
    4: "וַיֵּרָא",  # Vayera
    5: "חַיֵּי שָֹרָה",  # Chayei Sara
    6: "תּוֹלְדוֹת",  # Toldot
    7: "וַיֵּצֵא",  # Vayetzei
    8: "וַיִּשְׁלַח",  # Vayishlach
    9: "וַיֵּשֶׁב",  # Vayeshev
    10: "מִקֵּץ",  # Miketz
    11: "וַיִּגַּשׁ",  # Vayigash
    12: "וַיְחִי",  # Vayechi
    13: "שְׁמוֹת",  # Shemot
    14: "וָאֵרָא",  # Vaera
    15: "בֹּא",  # Bo
    16: "בְּשַׁלַּח",  # Beshalach
    17: "יִתְרוֹ",  # Yitro
    18: "מִּשְׁפָּטִים",  # Mishpatim
    19: "תְּרוּמָה",  # Terumah
    20: "תְּצַוֶּה",  # Tetzaveh
    21: "כִּי תִשָּׂא",  # Ki Tisa
    22: "וַיַּקְהֵל",  # Vayakhel
    23: "פְקוּדֵי",  # Pekudei
    24: "וַיִּקְרָא",  # Vayikra
    25: "צַו",  # Tzav
    26: "שְּׁמִינִי",  # Shmini
    27: "תַזְרִיעַ",  # Tazria
    28: "מְּצֹרָע",  # Metzora
    29: "אַחֲרֵי מוֹת",  # Achrei Mot
    30: "קְדשִׁים",  # Kedoshim
    31: "אֱמוֹר",  # Emor
    32: "בְּהַר",  # Behar
    33: "בְּחֻקֹּתַי",  # Bechukotai
    34: "בְּמִדְבַּר",  # Bamidbar
    35: "נָשׂא",  # Nasso
    36: "בְּהַעֲלֹתְךָ",  # Beha'alotcha
    37: "שְׁלַח־לְךָ",  # Sh'lach
    38: "קוֹרַח",  # Korach
    39: "חֻקַּת",  # Chukat
    40: "בָּלָק",  # Balak
    41: "פִּינְחָס",  # Pinchas
    42: "מַּטּוֹת",  # Matot
    43: "מַסְעֵי",  # Masei
    44: "דְּבָרִים",  # Devarim
    45: "וָאֶתְחַנַּן",  # Vaetchanan
    46: "עֵקֶב",  # Eikev
    47: "רְאֵה",  # Re'eh
    48: "שׁוֹפְטִים",  # Shoftim
    49: "כִּי־תֵצֵא",  # Ki Teitzei
    50: "כִּי־תָבוֹא",  # Ki Tavo
    51: "נִצָּבִים",  # Nitzavim
    52: "וַיֵּלֶךְ",  # Vayeilech
    53: "הַאֲזִינוּ",  # Ha'azinu
    54: "וְזֹאת הַבְּרָכָה",  # Vezot Haberakhah
}


def num2name(rec, num):
    if num == "1":
        return rec["hebrew"]
    return ALIYAH_NAMES.get(num)


def _haftara_refs(haft):
    """``{k, b, e}`` or a list of them -> ["Book_Name.b-e", ...]."""
    parts = haft if isinstance(haft, list) else [haft]
    return [f"{p['k'].replace(' ', '_')}.{p['b']}-{p.get('e') or p['b']}" for p in parts]


def build_manifests(aliyot):
    manifests = []
    for name, parsha in aliyot.items():
        if parsha.get("combined"):
            continue
        num = parsha["num"]
        if num not in PARSHA_HEBREW:
            raise ValueError(f"no Hebrew name for parsha {num} ({name})")
        rec = {"name": name, "hebrew": PARSHA_HEBREW[num]}
        book = BOOKS[parsha["book"]]
        manifest = []
        for aliyah, (beg, end, *_note) in parsha["fullkriyah"].items():
            beg = beg.replace(":", ".")
            end = end.replace(":", ".")
            manifest.append({"name": num2name(rec, aliyah), "passage": f"{book}.{beg}-{end}"})
        for key in ("haft", "seph"):
            if parsha.get(key):
                manifest.append({"name": HAFTARA_NAMES[key], "passages": _haftara_refs(parsha[key])})
        rec["manifest"] = manifest
        manifests.append(rec)
    return manifests


def main(argv=None, stdout=None, session=None):
    p = argparse.ArgumentParser(prog="brith-grabparshiot", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", default=SOURCE, help="URL of hebcal-leyning aliyot.json")
    p.add_argument("--file", help="read aliyot.json from a local file instead")
    args = p.parse_args(argv)

    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            aliyot = json.load(fh)
    else:
        res = (session or requests).get(args.source, timeout=60)
        res.raise_for_status()
        aliyot = res.json()

    out = stdout or open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    out.write(json.dumps(build_manifests(aliyot), ensure_ascii=False, separators=(",", ":")))
    out.write("\n")
    out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
