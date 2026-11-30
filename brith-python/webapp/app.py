"""BRiTH transcoder web app (Flask port of the Dancer2 app heb2brf.pl).

Run for development:   flask --app app run --debug --port 7080
Run in production:     ./start-gunicorn
"""

import logging
import re

from flask import Flask, jsonify, redirect, render_template, request
from werkzeug.exceptions import HTTPException

from brith.encoder import DAGESH_MODES
from brith.frontend import H2BFrontEnd
from brith.sefaria import Sefaria, SefariaError

DEFAULT_DAGESH_MODE = "HEH_BCFT"
DEFAULT_SEFARIA_SPEC = "Exodus:1.5-10"
MAX_UPLOAD_BYTES = 2 * 1024 * 1024

_UNSAFE_NAME_RE = re.compile(r"[^-0-9a-zA-Zא-ת_. ]")

log = logging.getLogger(__name__)


class BadRequest(ValueError):
    pass


def safe_name(name):
    return _UNSAFE_NAME_RE.sub("_", name or "")


def _dagesh_mode(value):
    mode = value or DEFAULT_DAGESH_MODE
    if mode not in DAGESH_MODES:
        raise BadRequest(f"unknown dagesh mode: {mode}")
    return mode


def encode_and_return(content, dagesh_mode, src_name):
    """Encode Hebrew and return {hebrew, braille, brf, filename} as JSON."""
    frontend = H2BFrontEnd(mode="CP", dagesh_mode=dagesh_mode, highlight_taamim=True)
    brf = frontend.get_brf(content)
    hebrew, braille = frontend.get_parallel_hebrew_braille(content)
    log.info("dageshmode = %s, %d chars in, %d BRF chars out", dagesh_mode, len(content), len(brf))
    return jsonify(
        hebrew=hebrew,
        braille=braille,
        brf=brf,
        filename=f"output-{safe_name(src_name)}.brf",
    )


def create_app(sefaria_factory=Sefaria):
    app = Flask(__name__, static_folder="static", static_url_path="")
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
    app.json.ensure_ascii = False

    @app.get("/")
    @app.get("/translate")
    def index():
        return redirect("/transcode")

    @app.get("/transcode")
    def transcode():
        return render_template("transcode.html")

    @app.post("/translate-sefaria")
    def translate_sefaria():
        post = request.get_json(silent=True)
        if not isinstance(post, dict):
            raise BadRequest("expected a JSON object body")
        dagesh_mode = _dagesh_mode(post.get("dageshMode"))
        sefaria = sefaria_factory()
        manifest = post.get("manifest")
        if manifest:
            if not isinstance(manifest, list) or not all(isinstance(m, dict) for m in manifest):
                raise BadRequest("manifest must be a list of objects")
            source = sefaria.fetch_via_manifest(manifest)
            filename = manifest[0].get("passage") or "unknown"
        else:
            filename = DEFAULT_SEFARIA_SPEC
            source = sefaria.fetch(DEFAULT_SEFARIA_SPEC)
        return encode_and_return(source, dagesh_mode, filename)

    @app.post("/translate-file")
    def translate_file():
        upload = request.files.get("file")
        if upload is None:
            raise BadRequest("no file uploaded")
        try:
            content = upload.read().decode("utf-8")
        except UnicodeDecodeError:
            raise BadRequest("the uploaded file is not UTF-8 text")
        dagesh_mode = _dagesh_mode(request.form.get("dageshMode"))
        name = request.form.get("name") or upload.filename
        return encode_and_return(content, dagesh_mode, name)

    @app.errorhandler(BadRequest)
    def bad_request(e):
        return jsonify(error=str(e)), 400

    @app.errorhandler(SefariaError)
    def sefaria_error(e):
        log.warning("Sefaria error: %s", e)
        return jsonify(error=f"Could not fetch from Sefaria: {e}"), 502

    @app.errorhandler(HTTPException)
    def http_error(e):
        if request.path.startswith("/translate-"):
            return jsonify(error=e.description), e.code
        return e

    @app.errorhandler(Exception)
    def internal_error(e):
        log.exception("unhandled error on %s", request.path)
        return jsonify(error="internal error while transcoding"), 500

    return app


app = create_app()
