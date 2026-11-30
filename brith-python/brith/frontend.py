"""High-level helpers: BRF output and parallel Hebrew/Braille HTML.

Port of the Perl module ``H2BFrontEnd.pm``.
"""

import unicodedata

import regex

from brith.encoder import BLANK, H2BEncoder

_LINE_SPLIT_RE = regex.compile(r"\r?\n")


def perl_split(s, sep=None):
    """Split like Perl's ``split``: trailing empty fields are dropped.

    ``sep=None`` is Perl's awk-mode ``split ' '`` (split on runs of whitespace,
    ignoring leading whitespace), which is exactly ``str.split()``.
    A compiled pattern splits on that regex; a string splits on that literal.
    """
    if sep is None:
        return s.split()
    parts = s.split(sep) if isinstance(sep, str) else sep.split(s)
    while parts and parts[-1] == "":
        parts.pop()
    return parts


def wrap_words(line, is_braille, start=0):
    """Wrap each word in a numbered span.  Returns (html, last_counter).

    Hebrew words are split awk-style on whitespace and joined with a single
    space; Braille words are split and joined on the Braille blank cell.
    """
    prefix = "br-" if is_braille else "tr-"
    words = perl_split(line, BLANK) if is_braille else perl_split(line)
    joiner = BLANK if is_braille else " "
    counter = start
    spans = []
    for word in words:
        counter += 1
        spans.append(f'<span class="{prefix}word" id="{prefix}{counter}">{word}</span>')
    return joiner.join(spans), counter


class H2BFrontEnd:
    def __init__(self, mode="CP", dagesh_mode="HEH_BGDCFT", highlight_taamim=False, add_space=True):
        self.mode = mode
        self.dagesh_mode = dagesh_mode
        self.highlight_taamim = highlight_taamim
        self.add_space = add_space

    def get_encoder(self):
        # The Perl front end always uses mode CP regardless of self.mode.
        return H2BEncoder(mode="CP", dagesh_mode=self.dagesh_mode)

    def get_brf(self, input_hebrew):
        enc = self.get_encoder()
        line = unicodedata.normalize("NFD", input_hebrew)
        brf = enc.br_uni_to_br_ascii(enc.heb2_br_uni(line))
        # The blank cell is coded as "="; spaces read better in a BRF.
        return brf.replace("=", " ")

    def get_parallel_hebrew_braille(self, input_hebrew):
        """Return (hebrew_html, braille_html) with linked, numbered word spans."""
        text = unicodedata.normalize("NFD", input_hebrew)
        lines = perl_split(text, _LINE_SPLIT_RE)

        counter = 0
        hebrew_lines = []
        for line in lines:
            html, counter = wrap_words(line, False, counter)
            hebrew_lines.append(html)
        hebrew_html = "\n".join(hebrew_lines)

        enc = self.get_encoder()
        p1 = "\n".join(enc.heb2_br_uni(line, highlight_taamim=self.highlight_taamim) for line in lines)
        if self.add_space:
            p1 = p1.replace(BLANK, BLANK + " ")
            p1 = p1.replace("\n", BLANK + "\n")
        braille_html, _ = wrap_words(p1, True)
        return hebrew_html, braille_html
