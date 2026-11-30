# Design Document

## Overview

This is a faithful, behaviour-preserving port of the Perl BRiTH library, tools and website to Python 3.15+.
The guiding principle is **byte-for-byte parity** with the Perl output for the same input and options.
Python string literals accept `\N{UNICODE NAME}` escapes, just as Perl does, so the mapping tables move
over almost verbatim. The `regex` module provides Perl-style `\p{L}`/`\p{M}` property classes.

## Architecture

```
brith-python/
  pyproject.toml            # package metadata, deps, console scripts
  Makefile                  # rebuilds demo outputs into tmp/
  brith/
    encoder.py              # H2BEncoder: tables, reorder, heb→Unicode Braille, Braille ASCII
    frontend.py             # H2BFrontEnd: BRF + parallel word-numbered HTML
    sefaria.py              # Sefaria client + remove_markup
    unicode_names.py        # oduni(): character → Unicode name(s)
    cli/
      encode_hebrew.py      # brith-encode        (encodeHebrew)
      fetch_sefaria.py      # brith-fetch         (fetchSefaria)
      summary.py            # brith-summary       (tester.pl)
      grab_parshiot.py      # brith-grabparshiot  (bin/grabparshiot)
      oduni.py              # brith-oduni         (bin/oduni)
  webapp/
    app.py                  # Flask app (replaces heb2brf.pl)
    templates/base.html     # port of wrapper.tt2
    templates/transcode.html# port of hello.tt
    static/{css,js,data}/   # brith.css, brith.js, parshiot.js, favicon.ico
    start-gunicorn
  tests/
    fixtures/               # inputs + golden outputs copied from ../docs and ../tmp
    test_*.py
```

Data flow:

```
Hebrew text ─NFD─▶ braille_reorder ─▶ precomposed replacements ─▶ shin/sin ─▶ char map ─▶ Unicode Braille
                                                                                         │
                                       highlight spans (optional) ◀──────────────────────┤
                                                                                         ▼
                                                         br_uni_to_br_ascii ─▶ '='→' ' ─▶ BRF
```

## Components and Interfaces

### `brith.encoder.H2BEncoder`

```python
class H2BEncoder:
    def __init__(self, mode: str = "CP", dagesh_mode: str = "HEH_BGDCFT"): ...
    def basic_data(self) -> list[dict]: ...
    def additional_basic_tests(self) -> list[dict]: ...
    def get_taam_data(self) -> list[dict]: ...           # raises for mode "CO"
    @staticmethod
    def to_map(data: list[dict]) -> dict[str, str]: ...  # skips rows without "src"; later rows win
    def get_basic_data_map(self) -> dict[str, str]: ...
    def braille_reorder(self, line: str) -> str: ...
    def heb2_br_uni(self, s: str, highlight_taamim: bool = False) -> str: ...
    def br_uni_to_br_ascii(self, s: str) -> str: ...
    def br_uni_to_accessible(self, s: str) -> str: ...
```

Things the port must get exactly right:

- **Table rows.** Each row is `{"src", "target", "note"}`. Rows with only a `note` are section headers
  that `brith-summary` prints. `to_map` must skip them. Multi-character `src` keys (for example `שׁ`)
  stay in the table, even though the per-character lookup can never match them, just as in Perl.
- **Merge order.** The character map is `{**basic_map, **taam_map}`. That matches
  `%map = (%basicHebrew, %taamimMap)`, where later keys win.
- **`braille_reorder`.** Uses the `regex` pattern
  `(?:(?P<letter>\p{L})(?P<combiners>\p{M}*))|(?P<nonLetters>\P{L}+)`, applied with `finditer`.
  - Only the **first** dagesh in the combiners is removed. This matches Perl's
    `s/\N{HEBREW POINT DAGESH OR MAPIQ}//` without `/g`.
  - The removed dagesh is re-emitted before the letter when the dagesh mode allows it.
  - Characters that the alternation does not match (none in practice) are dropped, as in Perl's `m//g` loop.
- **Precomposed replacements.** These are applied with ordered `str.replace`, in the same order as the
  Perl `@precomposed` list. Every pattern is a literal string.
- **Shin and sin.** Implemented as
  `regex.sub(r"\N{HEBREW LETTER SHIN}(\p{M}*)\N{HEBREW POINT SHIN DOT}", "<dots-146>\\1", s)`,
  and the same for SIN DOT with dots-156. The `regex` module must be used here because of `\p{M}`.
  The `\N{…}` escapes are resolved in the Python string literal, not in the regex.
- **Character mapping.** `"".join(m.get(c, c) for c in s)`. The Perl code uses `$map{$_} || $_`, and
  no target is a false value, so the two agree.
- **Highlighting.** Three substitutions, in this order:
  1. `(taamBelow.)` → `<span class="taam">…</span>`, where `.` does not match newline;
  2. the dagesh cell → `<span class="dagesh">…</span>`;
  3. `[period hyphen]` → `<span class="punct">…</span>`.
- **Braille ASCII.** The table is built with `str.maketrans(SRC, DST)`:
  - `SRC` is U+2801..U+283F followed by U+2800;
  - `DST` is `A1B'K2L@CIF/MSP"E3H9O6R^DJG>NTQ,*5<-U8V.%[$+X!&;:4\0Z7(_?W]#Y)=`.
  The Perl `tr` escapes `\-` and `\\` become a literal `-` and a literal `\`. A test asserts that both
  strings have length 64 and spot-checks the standard Braille ASCII values.
- **Accessible names.** `br_uni_to_accessible` uses `unicodedata.name`.

### `brith.frontend.H2BFrontEnd`

```python
class H2BFrontEnd:
    def __init__(self, mode="CP", dagesh_mode="HEH_BGDCFT", highlight_taamim=False, add_space=True): ...
    def get_encoder(self) -> H2BEncoder: ...    # always mode "CP", as in Perl
    def get_brf(self, text: str) -> str: ...
    def get_parallel_hebrew_braille(self, text: str) -> tuple[str, str]: ...
```

- **Splitting.** `perl_split(s, sep)` = `s.split(sep)` with trailing empty strings removed. It is used
  for lines (`\r?\n`, via `regex.split`) and for words.
- **Hebrew side.** Lines are split, each line's words are wrapped, and the lines are joined with `\n`.
  The counter resets before the Hebrew side and keeps running across lines.
- **Braille side.** Each line is encoded, and the encoded lines are joined with `\n`. With add-space on:
  - every blank cell becomes blank cell + space;
  - every `\n` becomes blank cell + `\n`.
  The counter is then reset, and words are split and joined on the blank cell. A newline inside a
  "word" stays inside its span, just as in Perl.

### `brith.sefaria`

```python
def remove_markup(s: str) -> str: ...
class Sefaria:
    def __init__(self, session: requests.Session | None = None): ...
    def fetch(self, spec: str, allow_markup: bool = False) -> str: ...            # "\n".join
    def fetch_lines(self, spec: str, allow_markup: bool = False) -> list[str]: ...  # Perl _fetch
    def fetch_via_manifest(self, manifest: list[dict], allow_markup: bool = False) -> str: ...
```

- **Range parsing.** `regex.search(r":(?:(\d+)-)?(\d+)", ref)`. If the begin is missing, it equals the end.
  The slice is `[beg-1 : end]`.
- **`remove_markup`.** Ordered `re.sub` calls, non-greedy, without DOTALL, mirroring the Perl `s{}{}g` list.
- **Injectable session.** The constructor accepts a `requests` session, so tests can inject a fake one.

### CLI tools

All CLI tools use `argparse`. The `main(argv=None)` functions are importable, so tests can call them directly.

- **`encode_hebrew`.**
  - Reads input with `fileinput`, UTF-8 encoded, and strips each line's trailing newline.
  - The word counter is global across lines, matching the Perl `$counter`.
  - Words are split on a single space or a blank cell, and joined with the same separator.
  - The order of the outputs matches Perl: the `-w` line, then the `-d` debug line, then the `-u` line,
    then the `-a` line.
  - `-u` uses the highlighted encoding when `-t` is given. `-a` always uses the plain encoding.
- **`summary`.**
  - Prints the same HTML preamble and rows: name, `ב+char`, highlighted Braille, accessible text, note.
  - Section-header rows print `<tr><td colspan=2><hr> note`.
- **`grab_parshiot`.** Reads hebcal-leyning's `aliyot.json`.
  - Each parsha is `{num, book, fullkriyah: {"1": [beg, end, note?], …}, haft?, seph?, combined?}`.
  - `book` is a number from 1 to 5, mapped to `Genesis` … `Deuteronomy`.
  - `haft` and `seph` are each either one `{k, b, e}` or a list of them.
  - Hebrew parsha names come from the built-in `PARSHA_HEBREW` table, keyed by `num`.
  - The output keeps the old format: `"Book.c.v-c.v"` for aliyot, and `"Book_Name.c:v-c:v"` for
    haftara passages.
- **`oduni`.** A direct port: `[0x..]` hex codes, and the hex code is printed in place of the
  character when the character is a separator or control character.

### Flask app (`webapp/app.py`)

```python
app = Flask(__name__, static_folder="static", static_url_path="")
GET  /, /translate      -> redirect("/transcode")
GET  /transcode         -> render_template("transcode.html")
POST /translate-sefaria -> encode_and_return(...)
POST /translate-file    -> encode_and_return(...)
```

`encode_and_return(content, dagesh_mode, src_name) -> Response`:

1. Sanitises `src_name`.
2. Builds `H2BFrontEnd(dagesh_mode=…, highlight_taamim=True)`.
3. Returns `jsonify(hebrew, braille, brf, filename)`.

`create_app()` is exposed for tests, and the module-level `app` serves gunicorn.

### Front end (`webapp/static/js/brith.js`)

- **Download.** `Download BRF` builds `new Blob([brf], {type: "text/plain;charset=utf-8"})` and saves it
  through a temporary `<a download>`.
- **Upload.** `<input type="file" id="upload-file">` plus an `Upload & transcode` button, which sends a
  `FormData` with `file`, `dageshMode` and `name`.
- **Errors.** One `showError(msg)` handler stops the spinner and shows an alert box.

## Data Models

**Mapping row**
```json
{"src": "א", "target": "⠁", "note": ""}   // or {"note": "section header"}
```

**Manifest** (the `parshiot.js` entries and the `/translate-sefaria` request)
```json
[{"name": "שני", "passage": "Genesis.2.4-2.19"},
 {"name": "הפטרה - אשקנז", "passages": ["Isaiah.42.5-43.10"]},
 {"literal": "\n"}]
```

**`/translate-sefaria` request**
```json
{"manifest": [...], "dageshMode": "HEH_BCFT"}
```

**Translate response**
```json
{"hebrew": "<span class=\"tr-word\" id=\"tr-1\">…</span> …",
 "braille": "<span class=\"br-word\" id=\"br-1\">…</span>⠀ …",
 "brf": "…Braille ASCII…",
 "filename": "output-Genesis.1.1-2.3.brf"}
```

**Error response**
```json
{"error": "message"}
```

## Error Handling

| Condition                        | Library behaviour                 | HTTP response |
|----------------------------------|-----------------------------------|---------------|
| Unknown dagesh mode              | `ValueError`                      | 400 `{error}` |
| Mode `CO`                        | `ValueError("no longer supporting CO mode")` | 400 |
| Sefaria HTTP failure / bad JSON  | `SefariaError`                    | 502 `{error}` |
| Missing upload / non-UTF-8 file  | n/a                               | 400 `{error}` |
| Malformed JSON body              | n/a                               | 400 `{error}` |

## Testing Strategy

- **Golden tests** (`tests/test_golden.py`). These run the CLI `main()` functions on the fixtures and compare
  the output byte for byte:
  - the pangram and Exodus 10:1–11 BRF files;
  - the `summary` HTML;
  - the pangram parallel HTML, rebuilt the way the Makefile rebuilds it.
  Some fixtures were generated by older Perl revisions. Any mismatch that traces back to such a fixture is
  documented in the test rather than "fixed" in the encoder.
- **Unit tests** (`test_encoder.py`, `test_frontend.py`, `test_sefaria.py`). These cover:
  - each dagesh mode;
  - precomposed and decomposed vav forms;
  - a sin or shin dot separated from its letter by a vowel;
  - maqaf and sof pasuq;
  - the Braille ASCII table;
  - highlight spans;
  - Perl-style `split`;
  - `remove_markup` on the POD samples;
  - spanning and non-spanning Sefaria responses, using a fake session.
- **Web tests** (`test_webapp.py`). These use the Flask test client to check the redirects, the
  `/transcode` page, a file upload (whose `brf` must equal the golden output), a Sefaria request with
  the client mocked, and the error paths.
- **Optional Perl parity test.** This runs only when `BRITH_PERL_DIR` is set and the Perl dependencies
  are installed.
