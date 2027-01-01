from urllib.parse import urlsplit

from . import result


def https_check(url: str) -> dict:
    if urlsplit(url).scheme == "https":
        return result("https", 0, "The link uses HTTPS")
    # 10 points = the proposal's "bad TLS" weight
    return result("https", 10, "The link does not use HTTPS")
