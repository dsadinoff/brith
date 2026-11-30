import pytest

from brith.sefaria import USER_AGENT, Sefaria, SefariaError, remove_markup


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status
        self.ok = status < 400
        self.reason = "OK" if self.ok else "Not Found"

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def get(self, url, headers=None, timeout=None):
        self.calls.append((url, headers))
        spec = url.split("/api/texts/")[1].split("?")[0]
        return self.responses[spec]


@pytest.mark.parametrize(
    "src, expected",
    [
        ('א׃ <span class="mam-spi-samekh">{ס}</span>', "א׃ {ס}"),
        ('א׃ <span class="mam-spi-pe">{פ}</span><br>', "א׃ {פ}"),
        ('<span class="mam-kq"><span class="mam-kq-k">(הלכתי)</span> <span class="mam-kq-q">[הָלָ֑כְתְּ]</span></span>',
         "(הלכתי) [הָלָ֑כְתְּ]"),
        ("הַפְּגָרִ֣ים <small>׀</small> וְהַדֶּ֡שֶׁן", "הַפְּגָרִ֣ים ׀ וְהַדֶּ֡שֶׁן"),
        ("כֹּ֣ה <b>׀</b> אָמַ֣ר", "כֹּ֣ה ׀ אָמַ֣ר"),
        ('קַן<sup class="footnote-marker">*</sup><i class="footnote">(בספרי תימן <big>קַ</big>ן)</i> x', "קַן x"),
        ('<span class="mam-spi-invnun">׆</span>', "׆"),
    ],
)
def test_remove_markup(src, expected):
    assert remove_markup(src) == expected


def test_fetch_non_spanning_range():
    session = FakeSession({"Exodus.10.2-3": FakeResponse(
        {"ref": "Exodus 10:2-3", "he": ["v1", "<b>v2</b>", "v3", "v4"]})})
    assert Sefaria(session).fetch("Exodus.10.2-3") == "v2\nv3"
    url, headers = session.calls[0]
    assert url == "https://www.sefaria.org.il/api/texts/Exodus.10.2-3?commentary=0&context=1&pad=0&wrapLinks=1"
    assert headers["User-Agent"] == USER_AGENT


def test_fetch_single_verse_and_markup_allowed():
    session = FakeSession({"X.1.2": FakeResponse({"ref": "X 1:2", "he": ["a", "<b>b</b>", "c"]})})
    assert Sefaria(session).fetch("X.1.2", allow_markup=True) == "<b>b</b>"


def test_fetch_spanning():
    session = FakeSession({"G.1.30-2.2": FakeResponse({
        "isSpanning": True,
        "spanningRefs": ["G 1:30-31", "G 2:1-2"],
        "he": [["c1"] * 29 + ["c30", "c31"], ["d1", "d2", "d3"]],
    })})
    assert Sefaria(session).fetch_lines("G.1.30-2.2") == ["c30", "c31", "d1", "d2"]


def test_fetch_whole_book_unwraps_nested():
    session = FakeSession({"Ruth": FakeResponse({"ref": "Ruth", "he": [["a", "b"], ["c"]]})})
    assert Sefaria(session).fetch_lines("Ruth") == ["a", "b"]


def test_fetch_via_manifest():
    session = FakeSession({
        "A.1.1": FakeResponse({"ref": "A 1:1", "he": ["a1"]}),
        "B.1.1": FakeResponse({"ref": "B 1:1", "he": ["b1"]}),
        "C.1.1": FakeResponse({"ref": "C 1:1", "he": ["c1"]}),
    })
    manifest = [
        {"name": "one", "passage": "A.1.1"},
        {"literal": "\n"},
        {"name": "two", "passages": ["B.1.1", "C.1.1"]},
    ]
    assert Sefaria(session).fetch_via_manifest(manifest) == "[one]\na1\n\n\n[two]\nb1\nc1"


def test_fetch_http_error():
    session = FakeSession({"Nope": FakeResponse({}, status=404)})
    with pytest.raises(SefariaError, match="failed to get .*Nope.*404"):
        Sefaria(session).fetch("Nope")
