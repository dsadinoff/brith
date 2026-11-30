"""Fetch Hebrew passages from the Sefaria API.

Port of the Perl module ``Sefaria.pm``.
"""

import re

import requests

API_URL = "https://www.sefaria.org.il/api/texts/{spec}?commentary=0&context=1&pad=0&wrapLinks=1"
USER_AGENT = "Sefaria fetcher for BRiTH project"

_RANGE_RE = re.compile(r":(?:(\d+)-)?(\d+)")

# Applied in order; non-greedy, "." does not match newline (as in Perl).
_MARKUP_SUBS = [
    (r'<span class="mam-spi-samekh">(.*?)</span>', r"\1"),
    (r'<span class="mam-spi-pe">(.*?)</span>', r"\1"),
    # qeri uktiv
    (r'<span class="mam-kq-k">(.*?)</span>', r"\1"),
    (r'<span class="mam-kq-q">(.*?)</span>', r"\1"),
    (r'<span class="mam-kq(?:-trivial)?">(.*?)</span>', r"\1"),
    # footnotes
    (r'<sup class="footnote-marker">\*</sup><i .*?</i>', ""),
    # inverted Nun
    (r'<span class="mam-spi-invnun">(.*?)</span>', r"\1"),
    (r"<small>(.*?)</small>", r"\1"),
    (r"<big>(.*?)</big>", r"\1"),
    (r"<b>(.*?)</b>", r"\1"),
    (r"<br>", ""),
]
_MARKUP_RES = [(re.compile(p), r) for p, r in _MARKUP_SUBS]


class SefariaError(RuntimeError):
    pass


def remove_markup(s):
    """Strip Sefaria's HTML markup (samekh/pe markers, ketiv/qeri, footnotes, ...)."""
    if s is None:
        return ""
    for pat, repl in _MARKUP_RES:
        s = pat.sub(repl, s)
    return s


def _verse_slice(verses, ref):
    """Select the verses named by the ``:beg-end`` / ``:n`` part of ``ref``.

    If ``ref`` has no verse range, Perl's ``undef - 1`` gives index -1, i.e.
    the last verse only; that behaviour is preserved.
    """
    m = _RANGE_RE.search(ref)
    if not m:
        return verses[-1:]
    end = int(m.group(2))
    beg = int(m.group(1)) if m.group(1) else end
    return verses[beg - 1 : end]


class Sefaria:
    def __init__(self, session=None, timeout=30):
        self.session = session or requests.Session()
        self.timeout = timeout

    def fetch(self, spec, allow_markup=False):
        return "\n".join(self.fetch_lines(spec, allow_markup=allow_markup))

    def fetch_via_manifest(self, manifest, allow_markup=False):
        """Fetch a list of ``{name, passage|passages}`` / ``{literal}`` entries."""
        lines = []
        for spec in manifest:
            if spec.get("literal"):
                lines.append(spec["literal"])
                continue
            lines.append(f"[{spec.get('name', '')}]")
            if spec.get("passages"):
                for passage in spec["passages"]:
                    lines.extend(self.fetch_lines(passage, allow_markup=allow_markup))
            else:
                lines.extend(self.fetch_lines(spec.get("passage"), allow_markup=allow_markup))
        return "\n".join(lines)

    def fetch_lines(self, spec, allow_markup=False):
        if not spec:
            raise SefariaError("no passage reference given")
        url = API_URL.format(spec=spec)
        try:
            res = self.session.get(url, headers={"User-Agent": USER_AGENT}, timeout=self.timeout)
        except requests.RequestException as e:
            raise SefariaError(f"failed to get {url}, {e}") from e
        if not res.ok:
            raise SefariaError(f"failed to get {url}, {res.status_code} {res.reason}")
        try:
            obj = res.json()
        except ValueError as e:
            raise SefariaError(f"bad JSON from {url}: {e}") from e

        lines = []
        if obj.get("isSpanning"):
            for span_index, span_spec in enumerate(obj.get("spanningRefs", [])):
                lines.extend(_verse_slice(obj["he"][span_index], span_spec))
        else:
            ref = obj.get("ref", "")
            he = obj.get("he", [])
            if re.search(r"\d", ref):
                lines.extend(_verse_slice(he, ref))
            elif he and isinstance(he[0], list):
                lines.extend(he[0])
            else:
                lines.extend(he)

        if allow_markup:
            return lines
        return [remove_markup(line) for line in lines]
