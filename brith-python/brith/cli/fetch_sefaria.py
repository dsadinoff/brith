"""brith-fetch: print a Hebrew passage fetched from Sefaria.

Port of the Perl script ``fetchSefaria``.
"""

import argparse
import json
import sys

from brith.sefaria import Sefaria


def main(argv=None, stdout=None, sefaria=None):
    p = argparse.ArgumentParser(prog="brith-fetch", description=__doc__)
    p.add_argument("-j", "--json", metavar="MANIFEST", help="JSON manifest of passages to fetch")
    p.add_argument("spec", nargs="?", default="Exodus.10.1-11", help="Sefaria reference")
    args = p.parse_args(argv)

    out = stdout or open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    sefaria = sefaria or Sefaria()
    try:
        if args.json:
            with open(args.json, encoding="utf-8") as fh:
                specs = json.load(fh)
            for spec in specs:
                if spec.get("literal"):
                    out.write(spec["literal"] + "\n")
                else:
                    out.write(f"[{spec['name']}]\n")
                    out.write(sefaria.fetch(spec["passage"]) + "\n")
        else:
            out.write(sefaria.fetch(args.spec) + "\n")
    finally:
        out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
