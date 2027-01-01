import os
from functools import wraps
from payment_checks import identify

from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from supabase import create_client

from link_routes import links

load_dotenv()
# The secret key bypasses row-level security, so always filter by user
db = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"])

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173"])
limiter = Limiter(get_remote_address, app=app, default_limits=["60 per minute"])


def auth(admin=False):
    """Check the login token (JWT) and, if asked, the admin role."""
    def wrap(fn):
        @wraps(fn)
        def inner(*args, **kwargs):
            token = request.headers.get("Authorization", "").removeprefix("Bearer ")
            try:
                user = db.auth.get_user(token).user if token else None
            except Exception:
                user = None
            if not user:
                return jsonify(error="Please log in."), 401
            rows = db.table("profiles").select("role").eq("id", user.id).execute().data
            g.user = user.id
            g.role = rows[0]["role"] if rows else "user"
            if admin and g.role != "admin":
                return jsonify(error="Admins only."), 403
            return fn(*args, **kwargs)
        return inner
    return wrap

require_login = auth()(lambda: None)

@links.before_request
def protect_links():
    if request.method != "OPTIONS":
        return require_login()

limiter.limit("10 per minute")(links)
app.register_blueprint(links)


@app.get("/api/health")
def health():
    return jsonify(ok=True)


@app.get("/api/me")
@auth()
def me():
    return jsonify(role=g.role)


@app.get("/api/history")
@auth()
def history():
    result = (db.table("scans").select("*").eq("user_id", g.user)
              .order("created_at", desc=True).limit(50).execute())
    return jsonify(result.data)

@app.post("/api/payments/check")
@limiter.limit("20 per minute")
@auth()
def check_payment():
    data = request.get_json(silent=True)
    text = data.get("value") if isinstance(data, dict) else None
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 100:
        return jsonify(error="Enter a payment detail."), 400

    kind, value, valid = identify(text)
    charity = None
    if not valid:
        status = "invalid"
    else:
        reported = (db.table("reported_entities").select("id").eq("type", kind)
                    .eq("value", value).eq("status", "approved").execute().data)
        match = (db.table("charity_payments").select("verified_charities(name)")
                 .eq("type", kind).eq("value", value).execute().data)
        if reported:
            status = "reported"
        elif match:
            status = "verified"
            charity = match[0]["verified_charities"]["name"]
        else:
            status = "not_in_registry"

    # never store the full number in history
    masked = "*" * max(len(value) - 4, 0) + value[-4:]
    db.table("scans").insert({"user_id": g.user, "kind": kind,
                              "input_masked": masked, "result": status}).execute()
    return jsonify(type=kind, status=status, charity=charity)


if __name__ == "__main__":
    app.run(port=5000)