from datetime import datetime, timedelta, timezone

from checks import link
from checks.ssrf import FetchError


def test_new_domain_gets_points(monkeypatch):
    recent = datetime.now(timezone.utc) - timedelta(days=5)
    monkeypatch.setattr(link, "lookup_creation_date", lambda host: recent)
    assert link.domain_age_check("new-relief.example")["points"] == 20


def test_bad_tls_gets_points(monkeypatch):
    def fail(url):
        raise FetchError("SSLError")

    monkeypatch.setattr(link, "safe_fetch", fail)
    monkeypatch.setattr(link, "lookup_creation_date", lambda host: None)
    monkeypatch.setattr(link, "has_mx", lambda host: True)
    checks = link.scan_url("https://bad.example")["checks"]
    assert {c["check"]: c["points"] for c in checks}["tls"] == 10
