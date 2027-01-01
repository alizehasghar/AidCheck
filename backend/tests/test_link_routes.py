import pytest
from flask import Flask

from checks import link
from link_routes import links


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(link, "safe_fetch", lambda url: {"final_url": url, "chain": [url]})
    monkeypatch.setattr(link, "lookup_creation_date", lambda host: None)
    monkeypatch.setattr(link, "has_mx", lambda host: True)
    app = Flask(__name__)
    app.register_blueprint(links)
    return app.test_client()


def test_http_link_gets_points(client):
    response = client.post("/api/scan/link", json={"url": "http://example.com"})
    assert response.get_json()["checks"][0]["points"] == 10


@pytest.mark.parametrize("body", [{"url": "ftp://x.com"}, {"url": "hello"}, {}])
def test_bad_input_rejected(client, body):
    assert client.post("/api/scan/link", json=body).status_code == 400
