import pytest

from checks import reputation


@pytest.fixture(autouse=True)
def no_feed_download(monkeypatch):
    """Tests never download the real list."""
    monkeypatch.setattr(reputation, "download_feed", lambda: "bad-site.example\n")
    monkeypatch.setattr(reputation, "start_refresh", reputation.refresh)
    monkeypatch.setattr(reputation, "_cache", {"domains": set(), "next_try": 0.0})
