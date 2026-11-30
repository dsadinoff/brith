"""Unicode character-name helpers (Perl ``charnames::viacode`` equivalents)."""

import unicodedata

# unicodedata.name() has no names for control characters; Perl's viacode()
# returns their formal aliases.  These are the ones that turn up in text.
_CONTROL_NAMES = {
    0x00: "NULL",
    0x09: "CHARACTER TABULATION",
    0x0A: "LINE FEED",
    0x0B: "LINE TABULATION",
    0x0C: "FORM FEED",
    0x0D: "CARRIAGE RETURN",
    0x1B: "ESCAPE",
    0x7F: "DELETE",
    0x85: "NEXT LINE",
}


def char_name(char):
    """Name of a single character, like Perl's ``charnames::viacode(ord($c))``."""
    name = unicodedata.name(char, None)
    if name is None:
        name = _CONTROL_NAMES.get(ord(char), "")
    return name


def is_separator_or_control(char):
    """True for Perl's ``\\p{Z}`` or ``\\p{C}``."""
    return unicodedata.category(char)[0] in ("Z", "C")


def hex_code(char):
    return f"[0x{ord(char):x}]"


def oduni(s):
    """Return (names, hexes): comma-joined character names and hex codes."""
    return ",".join(char_name(c) for c in s), ",".join(hex_code(c) for c in s)
