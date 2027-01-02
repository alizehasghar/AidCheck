"""Run only the link checks, without Supabase keys: python run_link_demo.py"""
from flask import Flask
from flask_cors import CORS

from link_routes import links

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173"])
app.register_blueprint(links)

if __name__ == "__main__":
    app.run(port=5000)
