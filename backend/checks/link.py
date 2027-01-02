"""T13: redirects, TLS, domain age and DNS checks."""
import ipaddress
from concurrent.futures import ThreadPoolExecutor, TimeoutError as TooSlow
from datetime import datetime, timezone
from urllib.parse import urlsplit

import dns.exception
import dns.resolver
import whois

from . import result
from .basic import https_check
from .reputation import reputation_check
from .ssrf import FetchError, safe_fetch
from .typosquat import typosquat_check


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def lookup_creation_date(host: str):
    """Return the domain's registration date, or None if unknown."""
    try:
        created = whois.whois(host, quiet=True).creation_date
    except Exception:  # WHOIS servers fail in many different ways
        return None
    dates = created if isinstance(created, list) else [created]
    dates = [d if d.tzinfo else d.replace(tzinfo=timezone.utc)
             for d in dates if isinstance(d, datetime)]
    return min(dates) if dates else None


def domain_age_check(host: str) -> dict:
    created = None if _is_ip(host) else lookup_creation_date(host)
    if created is None:
        return result("domain_age", 0, "Domain age could not be determined")
    days = (datetime.now(timezone.utc) - created).days
    points = 20 if days < 30 else 0
    return result("domain_age", points, f"Domain was registered {days} days ago")


def has_mx(host: str) -> bool:
    labels = host.removeprefix("www.")
    answers = dns.resolver.resolve(labels, "MX", lifetime=5)
    return any(str(record.exchange) != "." for record in answers)  # "." = no mail


def dns_check(host: str) -> dict:
    try:
        if has_mx(host):
            text = "The domain has email (MX) records"
        else:
            text = "The domain does not accept email"
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
        text = "The domain has no email (MX) records"
    except dns.exception.DNSException:
        text = "DNS records could not be checked"
    return result("dns", 0, text)  # information only


pool = ThreadPoolExecutor(max_workers=8)
LOOKUP_SECONDS = 6


def wait_for(job, name: str, text: str) -> dict:
    """Do not let a slow WHOIS or DNS server hold up the whole scan."""
    try:
        return job.result(timeout=LOOKUP_SECONDS)
    except TooSlow:
        return result(name, 0, text)


def scan_url(url: str) -> dict:
    """Run all link checks. BlockedURL is passed on to the caller."""
    final_url, extra = url, []
    first = urlsplit(url).hostname
    # Start the slow lookups now, so they run while the page is being opened
    age_job = pool.submit(domain_age_check, first)
    dns_job = pool.submit(dns_check, first)
    try:
        page = safe_fetch(url)
        final_url = page["final_url"]
        count = len(page["chain"]) - 1
        extra.append(result("redirects", 0, f"{count} redirect(s), ends at {final_url}"))
        if final_url.startswith("https://"):
            extra.append(result("tls", 0, "The TLS certificate is valid"))
    except FetchError as error:
        if str(error) == "SSLError":
            extra.append(result("tls", 10, "The TLS certificate or connection is not secure"))
        else:
            extra.append(result("fetch", 0, "The page could not be opened"))
    host = urlsplit(final_url).hostname
    if host != first:  # redirected somewhere else: look that domain up instead
        age_job = pool.submit(domain_age_check, host)
        dns_job = pool.submit(dns_check, host)
    age = wait_for(age_job, "domain_age", "Domain age could not be determined")
    mail = wait_for(dns_job, "dns", "DNS records could not be checked")
    # Check both the pasted link and where it ends; keep the riskier result
    names = [urlsplit(url).hostname, host]
    imitation = max((typosquat_check(n) for n in names), key=lambda c: c["points"])
    listed = max((reputation_check(n) for n in names), key=lambda c: c["points"])
    checks = [https_check(final_url), *extra, age, mail,
              imitation, listed]
    return {"url": url, "final_url": final_url, "checks": checks}
