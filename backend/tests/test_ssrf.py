import pytest

from checks import ssrf


@pytest.mark.parametrize("url", [
    "http://localhost/", "http://127.0.0.1/", "http://169.254.169.254/latest/",
    "http://10.0.0.5/", "http://192.168.1.1/", "http://[::1]/",
    "http://[::ffff:127.0.0.1]/", "ftp://example.com/",
    "http://8.8.8.8:22/", "http://user:pw@8.8.8.8/",
])
def test_blocked(url):
    with pytest.raises(ssrf.BlockedURL):
        ssrf.validate(url)


def test_public_ip_allowed():
    assert ssrf.validate("http://8.8.8.8/")[2] == "8.8.8.8"


def test_redirect_to_private_blocked(monkeypatch):
    fake = lambda *a: (302, {"Location": "http://127.0.0.1/admin"}, b"")
    monkeypatch.setattr(ssrf, "_request_once", fake)
    with pytest.raises(ssrf.BlockedURL):
        ssrf.safe_fetch("http://8.8.8.8/")
