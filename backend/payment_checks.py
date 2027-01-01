import hashlib
import re

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def iban_ok(v):
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", v):
        return False
    if v.startswith("PK") and len(v) != 24:
        return False
    digits = "".join(str(int(c, 36)) for c in v[4:] + v[:4])
    return int(digits) % 97 == 1


def btc_ok(v):
    if v.lower().startswith("bc1"):  # format check only
        return bool(re.fullmatch(r"bc1[a-z0-9]{11,71}", v.lower()))
    if not re.fullmatch(r"[13][1-9A-HJ-NP-Za-km-z]{25,34}", v):
        return False
    n = 0
    for c in v:
        n = n * 58 + B58.index(c)
    try:
        raw = n.to_bytes(25, "big")
    except OverflowError:
        return False
    return hashlib.sha256(hashlib.sha256(raw[:21]).digest()).digest()[:4] == raw[21:]


def identify(text):
    """Return (type, cleaned value, is_valid)."""
    v = text.strip()
    c = re.sub(r"[\s-]", "", v)
    if re.fullmatch(r"(\+92|92|0)3\d{9}", c):
        return "wallet", "0" + c[-10:], True
    if re.fullmatch(r"0x[0-9a-fA-F]{40}", c):
        return "eth", c.lower(), True
    if v.lower().startswith("bc1") or re.fullmatch(r"[13][1-9A-HJ-NP-Za-km-z]{25,34}", v):
        return "btc", v.lower() if v.lower().startswith("bc1") else v, btc_ok(v)
    if re.match(r"[A-Za-z]{2}\d{2}", c):
        return "iban", c.upper(), iban_ok(c.upper())
    return "account", c, bool(re.fullmatch(r"\d{8,20}", c))