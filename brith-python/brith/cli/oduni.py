"""brith-oduni: print each input character with its hex code and Unicode name.

Port of the Perl script ``bin/oduni``.  ``-s`` suppresses the character
column, ``-h`` suppresses the hex column.
"""

import argparse
import sys

from brith.unicode_names import char_name, hex_code, is_separator_or_control


def main(argv=None, stdout=None, stdin=None):
    p = argparse.ArgumentParser(prog="brith-oduni", description=__doc__, add_help=False)
    p.add_argument("-s", dest="say_char", action="store_false", help="don't print the character")
    p.add_argument("-h", dest="say_hex", action="store_false", help="don't print the hex code")
    p.add_argument("--help", action="help")
    p.add_argument("files", nargs="*")
    args = p.parse_args(argv)

    out = stdout or open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)

    def lines():
        if not args.files:
            src = stdin or open(sys.stdin.fileno(), encoding="utf-8", newline="", closefd=False)
            yield from src
            return
        for name in args.files:
            with open(name, encoding="utf-8", newline="") as fh:
                yield from fh

    for line in lines():
        for char in line:
            hexc = hex_code(char)
            pchar = hexc if is_separator_or_control(char) else char
            if args.say_char:
                out.write(f"{pchar}\t")
            if args.say_hex:
                out.write(f"{hexc}\t")
            out.write(char_name(char) + "\n")
    out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
