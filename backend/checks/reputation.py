"""Module 3: look the domain up in known phishing lists.

Public list: Phishing.Database (MIT licence).
Local list: data/blocklist.txt (domains added by our team).
"""
import threading
import time
from pathlib import Path

import certifi
import urllib3

from . import result

FEED_URL = "https://phish.co.za/latest/phishing-domains-ACTIVE.txt"
LOCAL_LIST = Path(__file__).resolve().parent.parent / "data" / "blocklist.txt"
MAX_BYTES = 60_000_000
REFRESH_SECONDS = 12 * 60 * 60
RETRY_SECONDS = 10 * 60
_cache = {"domains": set(), "next_try": 0.0}


def parse(text: str) -> set:
    lines = (line.strip().lower() for line in text.splitlines())
    return {line for line in lines if line and not line.startswith("#")}


def download_feed() -> str:
    http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED", ca_certs=certifi.where())
    response = http.request("GET", FEED_URL, preload_content=False,
                            timeout=urllib3.Timeout(connect=5, read=15), retries=2)
    try:
        if response.status != 200:
            raise OSError(f"status {response.status}")
        data = response.read(MAX_BYTES + 1, decode_content=True)
        if len(data) > MAX_BYTES:
            raise OSError("list is too large")
        return data.decode("utf-8", errors="ignore")
    finally:
        response.release_conn()


def refresh() -> None:
    try:
        _cache["domains"] = parse(download_feed())
        _cache["next_try"] = time.monotonic() + REFRESH_SECONDS
    except (OSError, urllib3.exceptions.HTTPError):
        _cache["next_try"] = time.monotonic() + RETRY_SECONDS


def start_refresh() -> None:
    """Download in the background so the user does not wait."""
    threading.Thread(target=refresh, daemon=True).start()


def public_domains() -> set:
    """Cached copy of the public list (empty until the first download ends)."""
    if time.monotonic() >= _cache["next_try"]:
        _cache["next_try"] = time.monotonic() + RETRY_SECONDS  # one download at a time
        start_refresh()
    return _cache["domains"]


def reputation_check(host: str) -> dict:
    host = host.lower().rstrip(".")
    names = {host, host.removeprefix("www.")}
    local = parse(LOCAL_LIST.read_text(encoding="utf-8-sig")) if LOCAL_LIST.exists() else set()
    if names & local:
        return result("reputation", 30, "The domain is on our team's blocklist")
    public = public_domains()
    if names & public:
        return result("reputation", 30, "The domain is on a public phishing list")
    if not public:
        return result("reputation", 0, "The public phishing list is not loaded yet. Try again in a minute.")
    return result("reputation", 0, "Not found on the phishing lists")
