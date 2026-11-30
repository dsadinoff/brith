from brith.encoder import BLANK
from brith.frontend import H2BFrontEnd, perl_split

ALEF = "\N{HEBREW LETTER ALEF}"
BET = "\N{HEBREW LETTER BET}"
A = "\N{BRAILLE PATTERN DOTS-1}"
B = "\N{BRAILLE PATTERN DOTS-1236}"


def test_perl_split_drops_trailing_empty_fields_only():
    assert perl_split(",a,,b,,", ",") == ["", "a", "", "b"]
    assert perl_split("", ",") == []


def test_perl_split_awk_mode():
    assert perl_split("  a  b \t c  ") == ["a", "b", "c"]


def test_get_brf():
    assert H2BFrontEnd().get_brf(f"{ALEF} {BET}") == "A V"  # bet is dots-1236 = "V"


def test_parallel_html_numbering_and_spacing():
    heb, br = H2BFrontEnd().get_parallel_hebrew_braille(f"{ALEF} {BET}\r\n{BET}\n\n")
    assert heb == (
        f'<span class="tr-word" id="tr-1">{ALEF}</span> <span class="tr-word" id="tr-2">{BET}</span>\n'
        f'<span class="tr-word" id="tr-3">{BET}</span>'
    )
    assert br == (
        f'<span class="br-word" id="br-1">{A}</span>{BLANK}'
        f'<span class="br-word" id="br-2"> {B}</span>{BLANK}'
        f'<span class="br-word" id="br-3">\n{B}</span>'
    )


def test_parallel_html_without_add_space():
    _, br = H2BFrontEnd(add_space=False).get_parallel_hebrew_braille(f"{ALEF} {BET}")
    assert br == f'<span class="br-word" id="br-1">{A}</span>{BLANK}<span class="br-word" id="br-2">{B}</span>'
