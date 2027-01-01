import pytest

from checks import reputation


@pytest.mark.parametrize("host", ["bad-site.example", "www.bad-site.example",
                                  "phishing-demo.example"])
def test_listed_domain_gets_points(host):
    assert reputation.reputation_check(host)["points"] == 30


def test_clean_domain_gets_no_points():
    assert reputation.reputation_check("edhi.org")["points"] == 0


def test_download_failure_is_reported(monkeypatch):
    def fail():
        raise OSError("offline")

    monkeypatch.setattr(reputation, "download_feed", fail)
    check = reputation.reputation_check("edhi.org")
    assert check["points"] == 0
    assert "could not be checked" in check["evidence"]
