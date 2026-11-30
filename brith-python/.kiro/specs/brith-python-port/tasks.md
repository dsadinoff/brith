# Implementation Plan

- [x] 1. Scaffold the `brith-python` package
  - [x] 1.1 Create `pyproject.toml` with `requires-python >=3.15`, the runtime deps
        (`regex`, `requests`, `flask`, `gunicorn`), a `dev` extra (`pytest`), and the console scripts.
        _Requirements: 1.1, 1.2, 1.3, 1.4_
  - [x] 1.2 Add `README.md`, a copy of `LICENSE`, `.gitignore`, and an empty `brith/__init__.py`.
        _Requirements: 2.1_
  - [x] 1.3 Copy the test fixtures into `tests/fixtures/`. The inputs are `pangram.ashkenaz` and
        `Exodus.10.1-11.utf8`. The golden outputs are the `.brf` and `.html` files from `docs/`.
        _Requirements: 2.2_

- [x] 2. Port `H2BEncoder.pm` to `brith/encoder.py`
  - [x] 2.1 Port the tables: basic data, the additional tests, the CP taam table, and the CO table
        (which raises an error). Port `to_map` as well.
        _Requirements: 3.1, 3.2_
  - [x] 2.2 Port `braille_reorder`, covering all three dagesh modes and raising `ValueError` on an
        unknown mode. _Requirements: 3.3, 3.4_
  - [x] 2.3 Port `heb2_br_uni`: the precomposed replacements, shin/sin, the map lookup, and
        highlighting. _Requirements: 3.5–3.9_
  - [x] 2.4 Port `br_uni_to_br_ascii` and `br_uni_to_accessible`. _Requirements: 3.10, 4.1_
  - [x] 2.5 Write unit tests in `tests/test_encoder.py`. _Requirements: 3.x, 4.1_

- [x] 3. Port `H2BFrontEnd.pm` to `brith/frontend.py`
  - [x] 3.1 Port `get_brf`. _Requirements: 4.2_
  - [x] 3.2 Port `get_parallel_hebrew_braille`, including Perl-style `split`.
        _Requirements: 5.1, 5.2, 5.3_
  - [x] 3.3 Write unit tests in `tests/test_frontend.py`. _Requirements: 5.x_

- [x] 4. Port `Sefaria.pm` to `brith/sefaria.py`
  - [x] 4.1 Port `remove_markup`, testing it against the POD samples. _Requirements: 6.4_
  - [x] 4.2 Port `fetch_lines`, `fetch` and `fetch_via_manifest`, with an injectable session and a
        `SefariaError` exception. _Requirements: 6.1, 6.2, 6.3, 6.5, 6.6_
  - [x] 4.3 Write tests in `tests/test_sefaria.py` that use a fake session. _Requirements: 6.x_

- [x] 5. Port the CLI tools to `brith/cli/`
  - [x] 5.1 `encode_hebrew` (`brith-encode`). _Requirements: 7.1_
  - [x] 5.2 `fetch_sefaria` (`brith-fetch`). _Requirements: 7.2_
  - [x] 5.3 `summary` (`brith-summary`), with the shared `brith/unicode_names.py`.
        _Requirements: 7.3_
  - [x] 5.4 `grab_parshiot` (`brith-grabparshiot`). _Requirements: 7.4_
  - [x] 5.5 `oduni` (`brith-oduni`). _Requirements: 7.5_
  - [x] 5.6 Write the golden tests in `tests/test_golden.py`. _Requirements: 4.3, 7.1, 7.3_

- [x] 6. Write the `Makefile`, which builds the pangram, Exodus, summary, bo and parshiot outputs
      into `tmp/`. _Requirements: 7.6, 2.1_

- [x] 7. Write the Flask app in `webapp/`
  - [x] 7.1 Write `app.py` with `create_app()`: the routes, `encode_and_return`, and the JSON error
        handlers. _Requirements: 8.1–8.8_
  - [x] 7.2 Port the templates to `templates/base.html` and `templates/transcode.html`.
        _Requirements: 8.2_
  - [x] 7.3 Copy the static assets into `static/`. _Requirements: 8.9, 2.3_
  - [x] 7.4 Update `brith.js` and the template: Blob download, native upload, error display.
        _Requirements: 9.1–9.4_
  - [x] 7.5 Write tests in `tests/test_webapp.py`. _Requirements: 8.x_

- [x] 8. Deployment
  - [x] 8.1 Write `webapp/start-gunicorn`. _Requirements: 10.1_
  - [x] 8.2 Add a deployment and port note to the README. _Requirements: 10.2_

- [x] 9. Verification
  - [x] 9.1 Add the optional Perl parity test, gated on `BRITH_PERL_DIR`. _Requirements: 2.4_
  - [x] 9.2 Run the full `pytest` suite in the Python 3.15 venv. _Requirements: 1.1_
  - [ ] 9.3 Manual browser check: parsha fetch, upload, BRF download, and word linking.
        _Requirements: 9.x_

## Notes from implementation

- **Golden outputs match:** all four golden outputs (2 BRF and 2 HTML) match the 2019 Perl output
  byte for byte. The summary matches too, once the rows that commit `4d87ee4` (2024) added to the
  tables (`{`, `}`, `|`, and the NUN HAFUKHA note) are taken into account.
  See `tests/test_golden.py`.
- **The Perl Braille ASCII `tr` target is 63 characters long:** Perl repeats its last character,
  so the blank cell becomes `=`, which `get_brf` then turns into a space. This is reproduced
  exactly in `brith/encoder.py`.
- **Live services:** the Sefaria fetch works (`curl` smoke test through gunicorn).
- **New parsha source:** the hebcal `aliyah.xml` URL is gone (404), so `brith-grabparshiot` now reads
  hebcal-leyning's `aliyot.json`. Regenerating `parshiot.js` from it gives the same 54 parshiot in the
  same order. The differences are upstream corrections:
  - Terumah: the boundaries of aliyot 2 and 3 moved.
  - Achrei Mot and Kedoshim: the Ashkenazi haftarot are swapped.
  - Masei: a malformed ref was fixed, `Jeremiah.2:4-28` → `Jeremiah.2:4-2:28`.
  - Ha'Azinu is now spelled Ha'azinu.
- **Untested:** 9.3, the manual check in a real browser, has not been done yet.
