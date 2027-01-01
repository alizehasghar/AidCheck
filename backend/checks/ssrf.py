"""SSRF guard: fetch user-supplied links only through this module."""
import ipaddress
import socket
import time
from urllib.parse import urljoin, urlsplit

import certifi
import urllib3

PORTS = {"http": 80, "https": 443}
MAX_REDIRECTS = 5
MAX_BYTES = 1_000_000
TOTAL_SECONDS = 15


class BlockedURL(Exception):
    """The URL breaks the safety rules."""


class FetchError(Exception):
    """Could not connect to or read the site."""


def is_public_ip(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    addr = getattr(addr, "ipv4_mapped", None) or addr
    return addr.is_global and not addr.is_multicast


def validate(url: str):
    """Return (parts, host, ip) or raise BlockedURL."""
    try:
        parts = urlsplit(url)
        port = parts.port
        host = (parts.hostname or "").encode("idna").decode()
    except ValueError:
        raise BlockedURL("Invalid URL")
    if parts.scheme not in PORTS or not host:
        raise BlockedURL("Only http/https is allowed")
    if parts.username or parts.password:
        raise BlockedURL("Usernames and passwords are not allowed in URLs")
    if port not in (None, PORTS[parts.scheme]):
        raise BlockedURL("This port is not allowed")
    try:
        infos = socket.getaddrinfo(host, PORTS[parts.scheme], type=socket.SOCK_STREAM)
    except OSError:
        raise FetchError("The domain could not be resolved")
    ips = [i[4][0] for i in infos]
    if not ips or not all(is_public_ip(ip) for ip in ips):
        raise BlockedURL("Private or internal addresses are blocked")
    return parts, host, ips[0]


def _request_once(parts, host, ip, deadline):
    # Connect to the checked IP only (prevents DNS rebinding)
    options = dict(timeout=urllib3.Timeout(connect=5, read=5), retries=False)
    if parts.scheme == "https":
        pool = urllib3.HTTPSConnectionPool(
            ip, 443, server_hostname=host, assert_hostname=host,
            cert_reqs="CERT_REQUIRED", ca_certs=certifi.where(), **options)
    else:
        pool = urllib3.HTTPConnectionPool(ip, 80, **options)
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    try:
        resp = pool.urlopen("GET", path, headers={"Host": host}, redirect=False,
                            preload_content=False, assert_same_host=False)
        body = b""
        for chunk in resp.stream(4096):
            body += chunk
            if len(body) >= MAX_BYTES or time.monotonic() > deadline:
                break
        return resp.status, resp.headers, body[:MAX_BYTES]
    except urllib3.exceptions.HTTPError as e:
        raise FetchError(type(e).__name__)
    finally:
        pool.close()


def safe_fetch(url: str) -> dict:
    deadline = time.monotonic() + TOTAL_SECONDS
    chain = [url]
    for _ in range(MAX_REDIRECTS + 1):
        parts, host, ip = validate(url)  # re-check every redirect
        status, headers, body = _request_once(parts, host, ip, deadline)
        location = headers.get("Location")
        if status not in (301, 302, 303, 307, 308) or not location:
            return {"status": status, "final_url": url, "chain": chain, "body": body}
        if time.monotonic() > deadline:
            raise FetchError("Time limit exceeded")
        url = urljoin(url, location)
        chain.append(url)
    raise BlockedURL("Too many redirects")
