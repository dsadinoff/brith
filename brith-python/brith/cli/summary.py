"""brith-summary: print an HTML table summarising the encoding.

Port of the Perl script ``tester.pl``.
"""

import argparse
import sys

from brith.encoder import H2BEncoder
from brith.unicode_names import oduni

PREAMBLE = """<!html>
<html>
    <head>
\t<meta  charset="UTF-8">
\t<style>
\t td {vertical-align:top;}
         td.heb {direction:rtl; unicode-bidi:bidi-override;}
td.braille {  background:lightgrey; }
td.braille span {  background:white; }
\t</style>
    </head>
    <body>

    <table>
""" + "    \n" + """\t<th>Unicode Name<th>Hebrew<th>Braille

"""
PREAMBLE += "\n"  # Perl ``say <<EOF`` adds a newline after the heredoc


def summary_html(enc):
    rows = [PREAMBLE]
    for struct in enc.basic_data() + enc.additional_basic_tests() + enc.get_taam_data():
        char = struct.get("src")
        note = struct.get("note") or ""
        if not char:
            rows.append(f"<tr><td colspan=2><hr> {note}\n")
            continue
        name, _ = oduni(char)
        text = "\N{HEBREW LETTER BET}" + char
        uni = enc.heb2_br_uni(text, highlight_taamim=True)
        accessible = enc.br_uni_to_accessible(uni)
        rows.append(
            f"<tr><td>{name}<td>{text}<td class='braille'>{uni}</td>"
            f"<td class='acc'>{accessible}</td><td>{note}</td></tr>\n"
        )
    rows.append("</table>\n")
    return "".join(rows)


def main(argv=None, stdout=None):
    p = argparse.ArgumentParser(prog="brith-summary", description=__doc__)
    p.add_argument("-e", "--taammim-encoding", default="CP")
    p.add_argument("-m", "--dagesh-mode", default="HEH_BGDCFT")
    args = p.parse_args(argv)
    enc = H2BEncoder(mode=args.taammim_encoding, dagesh_mode=args.dagesh_mode)
    out = stdout or open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    out.write(summary_html(enc))
    out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
