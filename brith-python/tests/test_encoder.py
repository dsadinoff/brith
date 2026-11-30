import unicodedata

import pytest

from brith.encoder import BLANK, DAGESH, DAGESH_BR, TAAM_BELOW, H2BEncoder, to_map

NFD = lambda s: unicodedata.normalize("NFD", s)  # noqa: E731

BET = "\N{HEBREW LETTER BET}"
GIMEL = "\N{HEBREW LETTER GIMEL}"
LAMED = "\N{HEBREW LETTER LAMED}"
VAV = "\N{HEBREW LETTER VAV}"
SHIN = "\N{HEBREW LETTER SHIN}"
PATAH = "\N{HEBREW POINT PATAH}"
QAMATS = "\N{HEBREW POINT QAMATS}"


def enc(mode="HEH_BCFT"):
    return H2BEncoder(dagesh_mode=mode)


# --- tables ---------------------------------------------------------------

def test_co_mode_is_rejected():
    with pytest.raises(ValueError, match="CO mode"):
        H2BEncoder(mode="CO").get_taam_data()


def test_to_map_skips_note_rows_and_later_rows_win():
    rows = [{"note": "header"}, {"src": "a", "target": "1"}, {"src": "a", "target": "2"}]
    assert to_map(rows) == {"a": "2"}


def test_tables_are_copies():
    e = enc()
    e.basic_data()[0]["target"] = "x"
    assert e.basic_data()[0]["target"] != "x"


# --- dagesh reordering ----------------------------------------------------

@pytest.mark.parametrize(
    "mode, letter, kept",
    [
        ("ALL", LAMED, True),
        ("HEH_BCFT", BET, True),
        ("HEH_BCFT", GIMEL, False),
        ("HEH_BGDCFT", GIMEL, True),
        ("HEH_BGDCFT", LAMED, False),
    ],
)
def test_braille_reorder(mode, letter, kept):
    src = letter + PATAH + DAGESH  # NFD order: vowel before dagesh is legal input
    out = enc(mode).braille_reorder(src)
    assert out == (DAGESH if kept else "") + letter + PATAH


def test_unknown_dagesh_mode():
    with pytest.raises(ValueError):
        enc("BOGUS").braille_reorder(BET + DAGESH)


def test_unknown_dagesh_mode_ignored_without_dagesh():
    # Perl only consults the mode when a dagesh is present.
    assert enc("BOGUS").braille_reorder(BET + PATAH) == BET + PATAH


def test_only_first_dagesh_moved():
    assert enc("ALL").braille_reorder(BET + DAGESH + DAGESH) == DAGESH + BET + DAGESH


# --- heb -> unicode braille ----------------------------------------------

@pytest.mark.parametrize(
    "src, expected",
    [
        (BET + DAGESH, "\N{BRAILLE PATTERN DOTS-12}"),
        ("\N{HEBREW LETTER BET WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-12}"),
        (VAV + DAGESH, "\N{BRAILLE PATTERN DOTS-346}"),          # shuruk
        ("\N{HEBREW LETTER VAV WITH DAGESH}", "\N{BRAILLE PATTERN DOTS-346}"),
        (VAV + "\N{HEBREW POINT HOLAM}", "\N{BRAILLE PATTERN DOTS-135}"),
        ("\N{HEBREW LETTER VAV WITH HOLAM}", "\N{BRAILLE PATTERN DOTS-135}"),
        ("\N{HEBREW LETTER TAV}" + DAGESH, "\N{BRAILLE PATTERN DOTS-1256}"),
        ("\N{HEBREW LETTER KAF}" + DAGESH, "\N{BRAILLE PATTERN DOTS-13}"),
        ("\N{HEBREW LETTER FINAL KAF}" + DAGESH, "\N{BRAILLE PATTERN DOTS-16}"),  # dagesh dropped in HEH_BCFT
        ("\N{HEBREW PUNCTUATION MAQAF}", "\N{BRAILLE PATTERN DOTS-36}"),
        ("\N{HEBREW PUNCTUATION SOF PASUQ}", "\N{BRAILLE PATTERN DOTS-256}"),
        (" ", BLANK),
        ("Z", "Z"),  # unmapped characters pass through
    ],
)
def test_heb2_br_uni(src, expected):
    assert enc().heb2_br_uni(src) == expected


def test_gimel_dagesh_dropped_in_bcft_kept_in_bgdcft():
    assert enc("HEH_BCFT").heb2_br_uni(GIMEL + DAGESH) == "\N{BRAILLE PATTERN DOTS-1245}"
    assert enc("HEH_BGDCFT").heb2_br_uni(GIMEL + DAGESH) == DAGESH_BR + "\N{BRAILLE PATTERN DOTS-1245}"


def test_shin_and_sin_dot_separated_by_vowel():
    shin = enc().heb2_br_uni(NFD(SHIN + QAMATS + "\N{HEBREW POINT SHIN DOT}"))
    sin = enc().heb2_br_uni(NFD(SHIN + QAMATS + "\N{HEBREW POINT SIN DOT}"))
    assert shin == "\N{BRAILLE PATTERN DOTS-146}\N{BRAILLE PATTERN DOTS-126}"
    assert sin == "\N{BRAILLE PATTERN DOTS-156}\N{BRAILLE PATTERN DOTS-126}"


def test_taam_encoding():
    out = enc().heb2_br_uni(BET + "\N{HEBREW ACCENT ETNAHTA}")
    assert out == "\N{BRAILLE PATTERN DOTS-1236}" + TAAM_BELOW + "\N{BRAILLE PATTERN DOTS-1}"


def test_highlight():
    src = BET + DAGESH + "\N{HEBREW ACCENT TIPEHA}" + "\N{HEBREW PUNCTUATION SOF PASUQ}" + GIMEL + DAGESH
    html = enc("HEH_BGDCFT").heb2_br_uni(src, highlight_taamim=True)
    assert html == (
        "\N{BRAILLE PATTERN DOTS-12}"
        f'<span class="taam">{TAAM_BELOW}\N{BRAILLE PATTERN DOTS-14}</span>'
        '<span class="punct">\N{BRAILLE PATTERN DOTS-256}</span>'
        f'<span class="dagesh">{DAGESH_BR}</span>'
        "\N{BRAILLE PATTERN DOTS-1245}"
    )


# --- braille ascii / accessible ------------------------------------------

@pytest.mark.parametrize(
    "cell, ascii_",
    [
        ("\N{BRAILLE PATTERN DOTS-1}", "A"),
        ("\N{BRAILLE PATTERN DOTS-2}", "1"),
        ("\N{BRAILLE PATTERN DOTS-1256}", "\\"),
        ("\N{BRAILLE PATTERN DOTS-36}", "-"),
        ("\N{BRAILLE PATTERN DOTS-3456}", "#"),
        ("\N{BRAILLE PATTERN DOTS-23456}", ")"),
        ("\N{BRAILLE PATTERN DOTS-123456}", "="),
        (BLANK, "="),  # Perl tr{} quirk; the front end turns "=" into a space
    ],
)
def test_br_ascii(cell, ascii_):
    assert H2BEncoder.br_uni_to_br_ascii(cell) == ascii_


def test_br_ascii_leaves_8dot_cells():
    assert H2BEncoder.br_uni_to_br_ascii("\N{BRAILLE PATTERN DOTS-12345678}") == "\N{BRAILLE PATTERN DOTS-12345678}"


def test_accessible():
    assert H2BEncoder.br_uni_to_accessible("x\N{BRAILLE PATTERN DOTS-12}" + BLANK) == "xDOTS-12 BLANK "
