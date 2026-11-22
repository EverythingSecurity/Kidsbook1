from flask import Flask, jsonify, request

from .catalog import FACTORS, TIERS
from .engine import ValidationError, assess


def create_app() -> Flask:
    app = Flask(__name__, static_folder="static", static_url_path="")
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024  # assessments are tiny

    @app.after_request
    def security_headers(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        resp.headers["Cache-Control"] = "no-store" if request.path.startswith("/api") else "public, max-age=300"
        return resp

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok")

    @app.get("/api/catalog")
    def catalog():
        return jsonify(factors=FACTORS, tiers=TIERS)

    @app.post("/api/assess")
    def do_assess():
        payload = request.get_json(silent=True)
        try:
            return jsonify(assess(payload))
        except ValidationError as e:
            return jsonify(error=str(e)), 400

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error="Payload too large."), 413

    return app


app = create_app()
