"""Hebrew -> Unicode Braille -> Braille ASCII transcoder.

A faithful port of the Perl module ``H2BEncoder.pm``.  The mapping tables are
kept in the same order (and with the same quirks) as the Perl original so that
output is byte-for-byte identical.
"""

import unicodedata

import regex

DAGESH = "\N{HEBREW POINT DAGESH OR MAPIQ}"

# Braille cells with a fixed role in the encoding.
DAGESH_BR = "\N{BRAILLE PATTERN DOTS-45}"
TAAM_BELOW = "\N{BRAILLE PATTERN DOTS-56}"
PERIOD_BR = "\N{BRAILLE PATTERN DOTS-256}"
HYPHEN_MINUS_BR = "\N{BRAILLE PATTERN DOTS-36}"
UNCODED = "\N{BRAILLE PATTERN DOTS-12345678}"
BLANK = "\N{BRAILLE PATTERN BLANK}"

DAGESH_MODES = ("ALL", "HEH_BCFT", "HEH_BGDCFT")

# North American Braille ASCII.  The Perl ``tr{}{}`` target list has 63
# characters for 64 source cells; Perl repeats the final replacement character,
# so BOTH U+283F (dots-123456) and U+2800 (blank) map to "=".  The front end
# then turns "=" into a space.  Reproduced exactly here.
_BR_SRC = "".join(chr(0x2801 + i) for i in range(63)) + BLANK
_BR_DST = "A1B'K2L@CIF/MSP\"E3H9O6R^DJG>NTQ,*5<-U8V.%[$+X!&;:4\\0Z7(_?W]#Y)="
_BR_DST += _BR_DST[-1]
assert len(_BR_SRC) == len(_BR_DST) == 64
_BR_ASCII_TABLE = str.maketrans(_BR_SRC, _BR_DST)

_REORDER_RE = regex.compile(
    r"(?:(?P<letter>\p{L})(?P<combiners>\p{M}*))|(?P<nonLetters>\P{L}+)"
)
_SHIN_DOT_RE = regex.compile("\N{HEBREW LETTER SHIN}" r"(\p{M}*)" "\N{HEBREW POINT SHIN DOT}")
_SIN_DOT_RE = regex.compile("\N{HEBREW LETTER SHIN}" r"(\p{M}*)" "\N{HEBREW POINT SIN DOT}")
_BRAILLE_CHAR_RE = regex.compile(r"\p{Braille}")

# Applied in order, after braille_reorder() has moved dageshes in front of
# their letters.  All patterns are literal strings.
_PRECOMPOSED = (
    (DAGESH + "\N{HEBREW LETTER BET}", "\N{BRAILLE PATTERN DOTS-12}"),
    (DAGESH + "\N{HEBREW LETTER VAV}", "\N{BRAILLE PATTERN DOTS-346}"),  # shuruk
    ("\N{HEBREW LETTER VAV WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-346}"),
    ("\N{HEBREW LETTER VAV WITH HOLAM}", "\N{BRAILLE PATTERN DOTS-135}"),
    ("\N{HEBREW LETTER VAV}\N{HEBREW POINT HOLAM}", "\N{BRAILLE PATTERN DOTS-135}"),
    (DAGESH + "\N{HEBREW LETTER KAF}", "\N{BRAILLE PATTERN DOTS-13}"),
    (DAGESH + "\N{HEBREW LETTER FINAL KAF}", "\N{BRAILLE PATTERN DOTS-13}"),
    ("\N{HEBREW LETTER PE WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-1234}"),
    ("\N{HEBREW LETTER FINAL PE WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-1234}"),
    (DAGESH + "\N{HEBREW LETTER PE}", "\N{BRAILLE PATTERN DOTS-1234}"),
    (DAGESH + "\N{HEBREW LETTER FINAL PE}", "\N{BRAILLE PATTERN DOTS-1234}"),
    (DAGESH + "\N{HEBREW LETTER TAV}", "\N{BRAILLE PATTERN DOTS-1256}"),
    # unification to regular punctuation
    ("\N{HEBREW PUNCTUATION MAQAF}", "-"),
    ("\N{HEBREW PUNCTUATION SOF PASUQ}", "."),
)


def _row(src, target, note=""):
    return {"src": src, "target": target, "note": note}


def _note(note):
    return {"note": note}


_BASIC_DATA = [
    _row("א", "\N{BRAILLE PATTERN DOTS-1}"),
    _row("ב", "\N{BRAILLE PATTERN DOTS-1236}"),
    _row("\N{HEBREW LETTER BET WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-12}"),
    _row("ג", "\N{BRAILLE PATTERN DOTS-1245}"),
    _row("ד", "\N{BRAILLE PATTERN DOTS-145}"),
    _row("ה", "\N{BRAILLE PATTERN DOTS-125}"),
    _row("\N{HEBREW LETTER HE WITH MAPIQ}", DAGESH_BR + "\N{BRAILLE PATTERN DOTS-125}"),
    _row("ו", "\N{BRAILLE PATTERN DOTS-2456}"),
    _row("ז", "\N{BRAILLE PATTERN DOTS-1356}"),
    _row("ח", "\N{BRAILLE PATTERN DOTS-1346}"),
    _row("ט", "\N{BRAILLE PATTERN DOTS-2345}"),
    _row("י", "\N{BRAILLE PATTERN DOTS-245}"),
    _row("כ", "\N{BRAILLE PATTERN DOTS-16}"),
    _row("ך", "\N{BRAILLE PATTERN DOTS-16}"),
    _row("\N{HEBREW LETTER KAF WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-13}"),
    _row("\N{HEBREW LETTER FINAL KAF WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-13}"),
    _row("ל", "\N{BRAILLE PATTERN DOTS-123}"),
    _row("מ", "\N{BRAILLE PATTERN DOTS-134}"),
    _row("ם", "\N{BRAILLE PATTERN DOTS-134}"),
    _row("נ", "\N{BRAILLE PATTERN DOTS-1345}"),
    _row("ן", "\N{BRAILLE PATTERN DOTS-1345}"),
    _row("ס", "\N{BRAILLE PATTERN DOTS-234}"),
    _row("ע", "\N{BRAILLE PATTERN DOTS-1246}"),
    _row("פ", "\N{BRAILLE PATTERN DOTS-124}"),
    _row("ף", "\N{BRAILLE PATTERN DOTS-124}"),
    _row("\N{HEBREW LETTER PE WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-1234}"),
    _row("\N{HEBREW LETTER FINAL PE WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-1234}"),
    _row("צ", "\N{BRAILLE PATTERN DOTS-2346}"),
    _row("ץ", "\N{BRAILLE PATTERN DOTS-2346}"),
    _row("ק", "\N{BRAILLE PATTERN DOTS-12345}"),
    _row("ר", "\N{BRAILLE PATTERN DOTS-1235}"),
    _row("ש", "\N{BRAILLE PATTERN DOTS-146}"),
    _row("\N{HEBREW LETTER SHIN WITH SHIN DOT}", "\N{BRAILLE PATTERN DOTS-146}"),
    _row("\N{HEBREW LETTER SHIN WITH SIN DOT}", "\N{BRAILLE PATTERN DOTS-156}"),
    _row("ת", "\N{BRAILLE PATTERN DOTS-1456}"),
    _row("\N{HEBREW LETTER TAV WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-1256}"),
    _row("\N{HEBREW POINT HIRIQ}", "\N{BRAILLE PATTERN DOTS-24}"),
    _row("\N{HEBREW POINT TSERE}", "\N{BRAILLE PATTERN DOTS-34}"),
    _row("\N{HEBREW POINT SEGOL}", "\N{BRAILLE PATTERN DOTS-15}"),
    _row("\N{HEBREW POINT PATAH}", "\N{BRAILLE PATTERN DOTS-14}"),
    _row("\N{HEBREW POINT QAMATS}", "\N{BRAILLE PATTERN DOTS-126}"),
    _row("\N{HEBREW POINT HOLAM}", "\N{BRAILLE PATTERN DOTS-246}"),
    _row("\N{HEBREW POINT QUBUTS}", "\N{BRAILLE PATTERN DOTS-136}"),
    _row("\N{HEBREW POINT SHEVA}", "\N{BRAILLE PATTERN DOTS-6}"),
    _row("\N{HEBREW POINT HATAF SEGOL}", "\N{BRAILLE PATTERN DOTS-26}"),
    _row("\N{HEBREW POINT HATAF PATAH}", "\N{BRAILLE PATTERN DOTS-25}"),
    _row("\N{HEBREW POINT HATAF QAMATS}", "\N{BRAILLE PATTERN DOTS-345}"),
    _row(" ", BLANK),
    _row("[", "\N{BRAILLE PATTERN DOTS-6}\N{BRAILLE PATTERN DOTS-2356}"),
    _row("]", "\N{BRAILLE PATTERN DOTS-2356}\N{BRAILLE PATTERN DOTS-3}"),
    _row("{", "\N{BRAILLE PATTERN DOTS-6}\N{BRAILLE PATTERN DOTS-2356}"),
    _row("}", "\N{BRAILLE PATTERN DOTS-2356}\N{BRAILLE PATTERN DOTS-3}"),
    _row("(", "\N{BRAILLE PATTERN DOTS-2356}"),
    _row(")", "\N{BRAILLE PATTERN DOTS-2356}"),
    _row("|", "\N{BRAILLE PATTERN DOTS-456}\N{BRAILLE PATTERN DOTS-1256}"),
]

_ADDITIONAL_BASIC_TESTS = [
    _row("ו", "\N{BRAILLE PATTERN DOTS-2456}"),
    # normalized shuruk
    _row("\N{HEBREW LETTER VAV}\N{HEBREW POINT DAGESH OR MAPIQ}", "\N{BRAILLE PATTERN DOTS-346}"),
    # precomposed
    _row("\N{HEBREW LETTER VAV WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-346}"),
    # normalized holam
    _row("\N{HEBREW LETTER VAV}\N{HEBREW POINT HOLAM}", "\N{BRAILLE PATTERN DOTS-135}"),
    # precomposed holam
    _row("\N{HEBREW LETTER VAV WITH HOLAM}", "\N{BRAILLE PATTERN DOTS-135}"),
]

_TB = TAAM_BELOW
_TAAM_DATA_CP = [
    _row("-", HYPHEN_MINUS_BR, ""),
    _row(".", PERIOD_BR, ""),
    _row(DAGESH, DAGESH_BR,
         "This is a standard mentioned in the WP page for the uncoded dagesh kal for ג,ד, dagesh chazak and mapiq"),
    _row("\N{HEBREW PUNCTUATION PASEQ}",
         "\N{BRAILLE PATTERN DOTS-456}\N{BRAILLE PATTERN DOTS-1256}", "from the english for vertical bar"),
    _note("below"),
    _row("\N{HEBREW ACCENT MERKHA}", _TB + "\N{BRAILLE PATTERN DOTS-23}", "Also Yored"),
    _row("\N{HEBREW ACCENT TIPEHA}", _TB + "\N{BRAILLE PATTERN DOTS-14}", ""),
    _row("\N{HEBREW ACCENT MERKHA KEFULA}", _TB + "\N{BRAILLE PATTERN DOTS-1236}", "Bet"),
    _row("\N{HEBREW ACCENT ETNAHTA}", _TB + "\N{BRAILLE PATTERN DOTS-1}", "Aleph"),
    _row("\N{HEBREW ACCENT YERAH BEN YOMO}", _TB + "\N{BRAILLE PATTERN DOTS-13456}", ""),
    _row("\N{HEBREW ACCENT ATNAH HAFUKH}", _TB + "\N{BRAILLE PATTERN DOTS-13456}", "AKA Yerech ben Yamo"),
    _row("\N{HEBREW ACCENT TEVIR}", _TB + "\N{BRAILLE PATTERN DOTS-1456}", "TAF"),
    _row("\N{HEBREW ACCENT YETIV}", _TB + "\N{BRAILLE PATTERN DOTS-245}", "YOD"),
    _row("\N{HEBREW ACCENT MUNAH}", _TB + "\N{BRAILLE PATTERN DOTS-134}", "MEM"),
    _row("\N{HEBREW ACCENT MAHAPAKH}", _TB + "\N{BRAILLE PATTERN DOTS-13}", "Less than symbol, also LATIN LETTER K"),
    _row("\N{HEBREW POINT METEG}", _TB + "\N{BRAILLE PATTERN DOTS-12}", "taam-ACCENT But belongs on the bottom"),
    _note("above"),
    _row("\N{HEBREW ACCENT SEGOL}", _TB + "\N{BRAILLE PATTERN DOTS-234}", "HEBREW POINT SEGOL  - samech"),
    _row("\N{HEBREW ACCENT SHALSHELET}", _TB + "\N{BRAILLE PATTERN DOTS-1356}", ""),
    _row("\N{HEBREW ACCENT ZAQEF QATAN}", _TB + "\N{BRAILLE PATTERN DOTS-125}", "heh"),
    _row("\N{HEBREW ACCENT ZAQEF GADOL}", _TB + "\N{BRAILLE PATTERN DOTS-1256}", "heh with dot6"),
    _row("\N{HEBREW ACCENT ZINOR}", _TB + "\N{BRAILLE PATTERN DOTS-1356}", "misnamed Zarqa.  ZAYIN"),
    _row("\N{HEBREW ACCENT PASHTA}", _TB + "\N{BRAILLE PATTERN DOTS-2456}", "VAV"),
    _row("\N{HEBREW ACCENT GERESH}", _TB + "\N{BRAILLE PATTERN DOTS-123}", "AKA azla.  Lamed"),
    _row("\N{HEBREW ACCENT GERESH MUQDAM}", _TB + "\N{BRAILLE PATTERN DOTS-123}", "Unified with GERESH"),
    _row("\N{HEBREW ACCENT GERSHAYIM}", _TB + "\N{BRAILLE PATTERN DOTS-1345}", "NUN"),
    _row("\N{HEBREW ACCENT REVIA}", _TB + "\N{BRAILLE PATTERN DOTS-1235}", "RESH"),
    _row("\N{HEBREW ACCENT QARNEY PARA}", _TB + "\N{BRAILLE PATTERN DOTS-1346}", ""),
    _row("\N{HEBREW ACCENT PAZER}", _TB + "\N{BRAILLE PATTERN DOTS-124}", "PE"),
    _row("\N{HEBREW ACCENT DARGA}", _TB + "\N{BRAILLE PATTERN DOTS-145}", "DALET"),
    _row("\N{HEBREW ACCENT QADMA}", _TB + "\N{BRAILLE PATTERN DOTS-12345}", "QOF"),
    _row("\N{HEBREW ACCENT TELISHA GEDOLA}", _TB + "\N{BRAILLE PATTERN DOTS-146}", "SHIN"),
    _row("\N{HEBREW ACCENT TELISHA QETANA}", _TB + "\N{BRAILLE PATTERN DOTS-156}", "SIN"),
    _note('only in אמ"ת.  For completeness'),
    _row("\N{HEBREW ACCENT OLE}", UNCODED, ""),
    _row("\N{HEBREW ACCENT ILUY}", UNCODED, ""),
    _row("\N{HEBREW ACCENT DEHI}", UNCODED, ""),
    _row("\N{HEBREW ACCENT ZARQA}", UNCODED, "Actually a tzinor"),
    _note("not yet coded"),
    _row("\N{HEBREW PUNCTUATION NUN HAFUKHA}", UNCODED, "Inverted Nun??"),
    _row("\N{HEBREW MARK UPPER DOT}", UNCODED, ""),
    _row("\N{HEBREW MARK LOWER DOT}", UNCODED, ""),
    _row("\N{HEBREW POINT QAMATS QATAN}", UNCODED, "unify with Qamats?"),
]

# Dagesh is kept (moved in front of the letter) only for these letters.
_DAGESH_LETTERS = {
    "HEH_BCFT": frozenset("הבכפתו"),
    "HEH_BGDCFT": frozenset("הבגדכפתו"),
}


def to_map(data):
    """Build a src->target dict from table rows, skipping note-only rows.

    Later rows win, as with a Perl hash built from a list.
    """
    return {row["src"]: row["target"] for row in data if row.get("src")}


class H2BEncoder:
    def __init__(self, mode="CP", dagesh_mode="HEH_BGDCFT"):
        self.mode = mode
        self.dagesh_mode = dagesh_mode

    # --- tables -----------------------------------------------------------

    def basic_data(self):
        return [dict(r) for r in _BASIC_DATA]

    def additional_basic_tests(self):
        return [dict(r) for r in _ADDITIONAL_BASIC_TESTS]

    def get_taam_data(self):
        match self.mode:
            case "CP":
                return [dict(r) for r in _TAAM_DATA_CP]
            case "CO":
                raise ValueError("no longer supporting CO mode")
            case _:
                raise ValueError(f"unknown taamim encoding mode: {self.mode}")

    to_map = staticmethod(to_map)

    def get_basic_data_map(self):
        return to_map(_BASIC_DATA)

    def _char_map(self):
        return {**self.get_basic_data_map(), **to_map(self.get_taam_data())}

    # --- transcoding --------------------------------------------------------

    def _keep_dagesh(self, letter):
        match self.dagesh_mode:
            case "ALL":
                return True
            case "HEH_BCFT" | "HEH_BGDCFT":
                return letter in _DAGESH_LETTERS[self.dagesh_mode]
            case _:
                raise ValueError(f" unknown dagesh mode: {self.dagesh_mode}")

    def braille_reorder(self, line):
        """Move a letter's dagesh in front of it, or drop it, per dagesh mode."""
        out = []
        for m in _REORDER_RE.finditer(line):
            letter = m.group("letter")
            if letter:
                comb = m.group("combiners") or ""
                prefix = ""
                if DAGESH in comb:
                    comb = comb.replace(DAGESH, "", 1)
                    if self._keep_dagesh(letter):
                        prefix = DAGESH
                out.append(prefix + letter + comb)
            else:
                out.append(m.group("nonLetters"))
        return "".join(out)

    def heb2_br_uni(self, s, highlight_taamim=False):
        """Convert (NFD) Hebrew to Unicode Braille, optionally as highlight HTML."""
        s = self.braille_reorder(s)
        for pat, repl in _PRECOMPOSED:
            s = s.replace(pat, repl)

        # shin-dot and sin-dot may be separated from the letter.
        s = _SHIN_DOT_RE.sub(lambda m: "\N{BRAILLE PATTERN DOTS-146}" + m.group(1), s)
        s = _SIN_DOT_RE.sub(lambda m: "\N{BRAILLE PATTERN DOTS-156}" + m.group(1), s)

        cmap = self._char_map()
        braille = "".join(cmap.get(c) or c for c in s)
        if not highlight_taamim:
            return braille

        html = regex.sub(f"({_TB}.)", r'<span class="taam">\1</span>', braille)
        html = html.replace(DAGESH_BR, f'<span class="dagesh">{DAGESH_BR}</span>')
        html = regex.sub(f"([{PERIOD_BR}{HYPHEN_MINUS_BR}])", r'<span class="punct">\1</span>', html)
        return html

    @staticmethod
    def br_uni_to_br_ascii(s):
        return s.translate(_BR_ASCII_TABLE)

    @staticmethod
    def br_uni_to_accessible(s):
        return _BRAILLE_CHAR_RE.sub(
            lambda m: unicodedata.name(m.group(0)).replace("BRAILLE PATTERN ", "", 1) + " ", s
        )
