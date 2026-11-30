# brith (Python)

**BRiTH** — *Braille Representation Incorporating Taamei Hamikra* — transcodes pointed Hebrew,
including cantillation marks (taamim), into an experimental Hebrew Braille. The encoding is
EXPERIMENTAL and not an official standard. See <https://dsadinoff.github.io/brith/>.

This is a Python port of the original Perl 5 implementation. It produces byte-identical output
(see `tests/test_golden.py`), and includes a Flask version of the brith.sadinoff.com transcoder.

The encoding is due to Danny Sadinoff and Batya Sperling-Milner.

## Install

Requires Python 3.15 or newer.

```sh
python -m venv .venv && . .venv/bin/activate     # or a pyenv virtualenv
pip install -e '.[dev]'
pytest
```

## Library

```python
from brith.frontend import H2BFrontEnd

fe = H2BFrontEnd(dagesh_mode="HEH_BCFT", highlight_taamim=True)
brf = fe.get_brf(hebrew_text)                              # Braille ASCII (BRF)
hebrew_html, braille_html = fe.get_parallel_hebrew_braille(hebrew_text)
```

Dagesh modes:

- `ALL` keeps every dagesh.
- `HEH_BCFT` keeps the dagesh only on הבכפ״ת and ו (mapiq and shuruk).
- `HEH_BGDCFT` (the library default) keeps the dagesh only on הבגדכפ״ת and ו.

Lower-level functions are in `brith.encoder.H2BEncoder`. Sefaria access is in `brith.sefaria.Sefaria`.

## Command-line tools

| Command              | Perl original       | Purpose |
|----------------------|---------------------|---------|
| `brith-encode`       | `encodeHebrew`      | Hebrew (files or stdin) → BRF (`-a`), Unicode Braille (`-u`), word-numbered HTML (`-w`) |
| `brith-fetch`        | `fetchSefaria`      | Fetch a passage (`Exodus.10.1-11`) or a JSON manifest (`-j`) from Sefaria |
| `brith-summary`      | `tester.pl`         | HTML table of the whole encoding |
| `brith-grabparshiot` | `bin/grabparshiot`  | Build the parsha manifests in `webapp/static/data/parshiot.js` from hebcal-leyning's [`aliyot.json`](https://github.com/hebcal/hebcal-leyning/blob/main/src/aliyot.json) |
| `brith-oduni`        | `bin/oduni`         | Show each character's hex code and Unicode name |

The commands are installed into the virtualenv's `bin/`, so they are only on your `PATH` while that
environment is active. With pyenv you can do any of the following:

- run `pyenv activate brith` (or `pyenv shell brith`) first;
- run `pyenv local brith` once in this directory, so that it is selected automatically here;
- call `~/.pyenv/versions/brith/bin/brith-encode` directly;
- use `python -m brith.cli.encode_hebrew`.

Otherwise pyenv's shims answer `brith-encode: command not found`, even though the command is installed.

`make` rebuilds the demo pages into `tmp/`. Other targets are `make bo`, `make parshiot` and `make serve`.

> **Note:** the Perl `bin/grabparshiot` reads hebcal's old `aliyah.xml`, which now returns 404.
> `brith-grabparshiot` reads its replacement, hebcal-leyning's `src/aliyot.json`, instead.
> That file has no Hebrew parsha names, so the tool uses a built-in table.
> To use a different copy, pass `--source URL` or `--file aliyot.json`.

## Web app

Development server:

```sh
make serve                      # flask --app app run --debug --port 7080 (from webapp/)
```

Production server (replaces the Perl `start-plackup`):

```sh
webapp/start-gunicorn           # 2 workers on :7080; logs in webapp/logs/
BRITH_BIND=127.0.0.1:8000 webapp/start-gunicorn
```

The Perl site and this app both default to port **7080**, so only one can run at a time unless
you set `BRITH_BIND`.

### Endpoints

| Method | Path                 | Body | Response |
|--------|----------------------|------|----------|
| GET    | `/`, `/translate`    |      | redirect to `/transcode` |
| GET    | `/transcode`         |      | transcoder page |
| POST   | `/translate-sefaria` | JSON `{manifest: [...], dageshMode}` | JSON `{hebrew, braille, brf, filename}` |
| POST   | `/translate-file`    | multipart: `file`, `dageshMode`, `name` | JSON `{hebrew, braille, brf, filename}` |

Errors are returned as JSON `{error}`, with status 400 for bad input or 502 when Sefaria fails.
Unlike the Perl site, nothing is written to disk. The browser builds the BRF download from the
`brf` field.

## Tests

`pytest` runs:

- unit tests;
- golden tests against output from the Perl implementation, in `tests/fixtures/`;
- web tests, using the Flask test client.

To also compare against a live Perl installation:

```sh
BRITH_PERL_DIR=/path/to/brith-perl pytest tests/test_perl_parity.py
```

The design and requirements are recorded in `.kiro/specs/brith-python-port/`.
