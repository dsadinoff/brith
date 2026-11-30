# Requirements Document

## Introduction

BRiTH ("Braille Representation Incorporating Taamei Hamikra") transcodes pointed Hebrew text, with its
cantillation marks (taamim), into an experimental Hebrew Braille. The reference implementation is
written in Perl 5 and lives in `../brith-perl/`:

- `H2BEncoder.pm`: the mapping tables and the Hebrew → Unicode Braille → Braille ASCII transcoding.
- `H2BFrontEnd.pm`: BRF output and the word-numbered parallel Hebrew/Braille HTML.
- `Sefaria.pm`: fetches passages from the Sefaria API and strips their markup.
- CLI tools: `encodeHebrew`, `fetchSefaria`, `tester.pl`, `bin/grabparshiot`, `bin/oduni`.
- The website `brith.sadinoff.com/heb2brf.pl`, a Dancer2 app served by Starman.

This feature ports all of the above to Python 3, and rebuilds the website as a Flask application.
Everything lives in `brith-python/`, which will later be split into its own git repository.
The Perl implementation stays in the parent repository as the reference.

## Requirements

### Requirement 1: Python baseline and packaging

**User Story:** As a maintainer, I want the port to be a normal, installable Python package on a
modern interpreter, so that it is easy to install, test and deploy.

#### Acceptance Criteria

1.1 THE package SHALL declare `requires-python = ">=3.15"` in `pyproject.toml`.
1.2 THE package SHALL be installable with `pip install -e .` (plus a `dev` extra for test tooling).
1.3 THE package SHALL expose the console scripts `brith-encode`, `brith-fetch`, `brith-summary`,
    `brith-grabparshiot` and `brith-oduni`.
1.4 THE package SHALL depend only on `regex`, `requests`, `flask` and `gunicorn` at runtime.

### Requirement 2: Self-containment

**User Story:** As a maintainer, I want `brith-python/` to work on its own, so that it can later be
split into its own repository without changes.

#### Acceptance Criteria

2.1 THE code, tests, Makefile and web app SHALL NOT read any path outside `brith-python/`.
2.2 Test fixtures (input texts and golden outputs) SHALL be copied into `brith-python/tests/fixtures/`.
2.3 The web app's static assets SHALL live in `brith-python/webapp/static/`.
2.4 WHERE a Perl-vs-Python parity test exists, IT SHALL run only when the environment variable
    `BRITH_PERL_DIR` is set and the Perl dependencies are installed. Otherwise it SHALL be skipped.

### Requirement 3: Hebrew to Unicode Braille encoding

**User Story:** As a Braille reader, I want the Python encoder to produce exactly the same Braille as
the Perl encoder, so that the published encoding does not change.

#### Acceptance Criteria

3.1 THE encoder SHALL map letters, vowel points, taamim and punctuation using the same tables as
    `H2BEncoder.pm`: `basicData`, and `getTaamData` in mode `CP`.
3.2 WHEN the mode is `CO`, THE encoder SHALL raise an error ("no longer supporting CO mode").
3.3 WHEN a letter carries a dagesh, THE encoder SHALL move the dagesh to precede the letter:
    - for every letter in dagesh mode `ALL`;
    - for only `הבכפתו` in mode `HEH_BCFT`;
    - for only `הבגדכפתו` in mode `HEH_BGDCFT`.
    In all other cases it SHALL drop the dagesh.
3.4 WHEN the dagesh mode is unknown, THE encoder SHALL raise `ValueError`.
3.5 THE encoder SHALL render dagesh+bet, dagesh+kaf, dagesh+final kaf, dagesh+pe, dagesh+final pe,
    dagesh+tav, shuruk and holam-male (both precomposed and decomposed) as their single Braille cells.
3.6 THE encoder SHALL render shin and sin as their own cells, even when other marks separate the
    letter from its dot.
3.7 THE encoder SHALL turn maqaf into hyphen and sof pasuq into period before mapping.
3.8 WHEN a character has no mapping, THE encoder SHALL pass it through unchanged.
3.9 WHEN highlighting is requested, THE encoder SHALL wrap
    - each taam cell pair in `<span class="taam">`,
    - each dagesh cell in `<span class="dagesh">`,
    - each period or hyphen cell in `<span class="punct">`,
    exactly as the Perl encoder does.
3.10 THE encoder SHALL provide an accessible rendering that replaces each Braille cell with its
     Unicode name, without the `BRAILLE PATTERN ` prefix, followed by a space.

### Requirement 4: Braille ASCII / BRF output

**User Story:** As a Braille reader, I want a BRF file that I can emboss or load on a refreshable
display.

#### Acceptance Criteria

4.1 THE encoder SHALL convert Unicode Braille cells U+2800–U+283F to North American Braille ASCII
    using the same 64-character table as `brUni2BrAscii`.
4.2 WHEN producing a BRF, THE frontend SHALL apply NFD normalisation, encode, convert to Braille ASCII,
    and replace `=` (the blank cell) with a space.
4.3 GIVEN `pangram.ashkenaz` and `Exodus.10.1-11.utf8` with dagesh mode `HEH_BCFT`, THE BRF output SHALL
    be byte-identical to the golden `.brf` fixtures.

### Requirement 5: Parallel Hebrew / Braille HTML

**User Story:** As a sighted teacher, I want the Hebrew and the Braille side by side, with linked words,
so that I can follow along with a Braille student.

#### Acceptance Criteria

5.1 THE frontend SHALL return a `(hebrew_html, braille_html)` pair. In it, every word is wrapped in
    `<span class="tr-word" id="tr-N">` or `<span class="br-word" id="br-N">`. Numbering starts at 1
    and runs through the whole text.
5.2 WHEN add-space is enabled (the default), THE frontend SHALL put an ASCII space after every blank
    Braille cell, and a blank cell before every newline.
5.3 Splitting into words SHALL behave like Perl `split`: trailing empty fields are dropped.

### Requirement 6: Sefaria retrieval

**User Story:** As a user, I want to enter a Sefaria reference or pick a parsha, so that I don't need to
supply the text myself.

#### Acceptance Criteria

6.1 THE Sefaria client SHALL GET `https://www.sefaria.org.il/api/texts/<ref>?commentary=0&context=1&pad=0&wrapLinks=1`
    with the User-Agent `Sefaria fetcher for BRiTH project`.
6.2 WHEN the response is spanning, THE client SHALL take the verses each spanning ref selects, from the
    matching `he` sub-array.
6.3 WHEN the response is not spanning and the ref contains a digit, THE client SHALL take the verses
    the ref's range selects. Otherwise it SHALL take all of `he`, unwrapping one level of nesting.
6.4 UNLESS markup is allowed, THE client SHALL remove Sefaria markup (samekh/pe spans, ketiv/qeri,
    footnotes, inverted nun, small/big/b, `<br>`) the same way `Sefaria::removeMarkup` does.
6.5 WHEN given a manifest, THE client SHALL handle each entry in turn:
    - emit `literal` entries as they are;
    - for other entries, emit `[name]` and then the fetched `passage`, or each of its `passages`.
    It SHALL return the lines joined by newlines.
6.6 IF the HTTP request fails, THEN THE client SHALL raise an exception naming the URL and the status.

### Requirement 7: Command-line tools

**User Story:** As a maintainer, I want the same CLI tools as the Perl version, so that I can generate
the demo pages and data files.

#### Acceptance Criteria

7.1 `brith-encode` SHALL accept the same options as `encodeHebrew`
    (`-e/--taammim-encoding`, `-m/--dagesh-mode`, `-d`, `-w`, `-u`, `-a`, `-s`, `-t`). It SHALL
    read files or stdin line by line and produce the same output. It SHALL accept and ignore
    `--add-word-ids`, which existing Makefiles pass. Perl's GetOptions warned about that option and
    ignored it, and word ids are always added.
7.2 `brith-fetch` SHALL print the fetched passage for a ref (default `Exodus.10.1-11`), or for a JSON
    manifest given with `-j`.
7.3 `brith-summary` SHALL print the HTML encoding-summary table that `tester.pl` produces.
7.4 `brith-grabparshiot` SHALL fetch hebcal-leyning's `aliyot.json`
    (`https://raw.githubusercontent.com/hebcal/hebcal-leyning/refs/heads/main/src/aliyot.json`), which
    replaces the `aliyah.xml` that `bin/grabparshiot` read and which now returns 404. It SHALL print
    the same parsha manifest JSON. The Hebrew parsha names SHALL come from a built-in table keyed by
    parsha number, because `aliyot.json` doesn't contain them. It SHALL accept `--source URL` and
    `--file PATH` to override the input.
7.5 `brith-oduni` SHALL print each input character with its hex code and Unicode name. `-s` SHALL
    suppress the character and `-h` SHALL suppress the hex code.
7.6 A `Makefile` SHALL rebuild the pangram, Exodus, summary, bo and parshiot outputs into
    `brith-python/tmp/` using the console scripts.

### Requirement 8: Flask web application

**User Story:** As a user of brith.sadinoff.com, I want the same web interface served by Python, so that
the site no longer depends on a Perl stack.

#### Acceptance Criteria

8.1 WHEN `/` or `/translate` is requested, THE app SHALL redirect to `/transcode`.
8.2 WHEN `/transcode` is requested, THE app SHALL render the transcoder page (the port of
    `hello.tt` inside `wrapper.tt2`).
8.3 WHEN `POST /translate-sefaria` receives JSON `{manifest, dageshMode}`:
    - THE app SHALL fetch the manifest;
    - THE app SHALL encode it, with `dageshMode` defaulting to `HEH_BCFT`;
    - THE app SHALL name the output after `manifest[0].passage`, or `unknown` if that is missing.
8.4 WHEN `POST /translate-sefaria` has no manifest, THE app SHALL fall back to the ref `Exodus:1.5-10`.
8.5 WHEN `POST /translate-file` receives a multipart `file`, plus optional `dageshMode` and `name`,
    THE app SHALL decode the file as UTF-8 and encode it.
8.6 THE translate endpoints SHALL return JSON `{hebrew, braille, brf, filename}`, where
    - `filename` is `output-<name>.brf`;
    - `<name>` has every character outside `[-0-9a-zA-Zא-ת_. ]` replaced by `_`.
8.7 THE app SHALL NOT write BRF files to disk.
8.8 IF encoding or fetching fails, THEN THE app SHALL return a JSON `{error}` with a 4xx/5xx status.
8.9 THE app SHALL serve the static assets at the same URLs as before (`/css/…`, `/js/…`,
    `/data/parshiot.js`, `/favicon.ico`).

### Requirement 9: Browser front end

**User Story:** As a user, I want to download the BRF and upload my own files without third-party
upload widgets.

#### Acceptance Criteria

9.1 WHEN the user clicks "Download BRF", THE page SHALL save `currentResponse.brf` as
    `currentResponse.filename`, using a client-side Blob.
9.2 THE page SHALL upload files with a native `<input type="file">` and `fetch`/`FormData`, sending the
    fields `file`, `dageshMode` and `name`. It SHALL NOT use plupload, moxie or jquery-ui.
9.3 IF a request fails, THEN THE page SHALL hide the spinner and show the error message.
9.4 Word highlighting on hover, and scrolling to the matching word on click, SHALL behave as before.

### Requirement 10: Deployment

**User Story:** As an operator, I want a one-command start script, so that the site can replace the
Starman deployment.

#### Acceptance Criteria

10.1 `webapp/start-gunicorn` SHALL start gunicorn with 2 workers on `:7080`, logging to
     `webapp/logs/gunicorn.out`.
10.2 THE README SHALL note that the Perl site and the Flask site both default to port 7080, so only one
     can run at a time unless the port is changed.
