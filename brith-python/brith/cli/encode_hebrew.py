"""brith-encode: transcode Hebrew text (files or stdin) to Braille.

Port of the Perl script ``encodeHebrew``.  Each input line produces, in order:
  -w  the Hebrew with numbered word spans
  -d  the dagesh-reordered Hebrew (debug)
  -u  Unicode Braille with numbered word spans (highlighted with -t, spaced with -s)
  -a  Braille ASCII
"""

import argparse
import sys
import unicodedata

from brith.encoder import BLANK, H2BEncoder
from brith.frontend import wrap_words


def build_parser():
    p = argparse.ArgumentParser(prog="brith-encode", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-e", "--taammim-encoding", default="CP", help="taamim encoding (default CP)")
    p.add_argument("-m", "--dagesh-mode", default="HEH_BGDCFT",
                   help="ALL, HEH_BCFT or HEH_BGDCFT (default HEH_BGDCFT)")
    p.add_argument("-d", "--debug-reorder", action="store_true")
    p.add_argument("-w", "--print-hebrew", action="store_true")
    p.add_argument("-u", "--print-braille-unicode", action="store_true")
    p.add_argument("-a", "--print-braille-ascii", action="store_true")
    p.add_argument("-s", "--add-space", action="store_true")
    p.add_argument("-t", "--highlight-taamim", action="store_true")
    # Accepted for compatibility with existing Makefiles.  Perl's GetOptions
    # warned about and ignored it; word ids are always added.
    p.add_argument("--add-word-ids", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("files", nargs="*")
    return p


def _input_lines(files):
    """Yield lines (decoded UTF-8, trailing "\\n" removed) like Perl's ``<>``+chomp."""
    sources = files or ["-"]
    for name in sources:
        fh = sys.stdin.buffer if name == "-" else open(name, "rb")
        try:
            for raw in fh:
                line = raw.decode("utf-8")
                yield line[:-1] if line.endswith("\n") else line
        finally:
            if fh is not sys.stdin.buffer:
                fh.close()


def encode_lines(lines, args, out):
    enc = H2BEncoder(mode=args.taammim_encoding, dagesh_mode=args.dagesh_mode)
    counter = 0

    def say(s):
        out.write(s + "\n")

    for line in lines:
        line = unicodedata.normalize("NFD", line)
        if args.print_hebrew:
            html, counter = wrap_words(line, False, counter)
            say(html)
        if args.debug_reorder:
            say(enc.braille_reorder(line))

        p1_pure = enc.heb2_br_uni(line)
        p1 = enc.heb2_br_uni(line, highlight_taamim=args.highlight_taamim)
        if args.add_space:
            p1 = p1.replace(BLANK, BLANK + " ")
        if args.print_braille_unicode:
            html, counter = wrap_words(p1, True, counter)
            say(html)

        p2 = enc.br_uni_to_br_ascii(p1_pure).replace("=", " ")
        if args.print_braille_ascii:
            say(p2)


def main(argv=None, stdout=None):
    args = build_parser().parse_args(argv)
    out = stdout or open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    try:
        encode_lines(_input_lines(args.files), args, out)
    finally:
        out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
