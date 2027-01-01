import os
from functools import wraps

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


if __name__ == "__main__":
    app.run(port=5000)