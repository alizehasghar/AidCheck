"""T14: detect domains that imitate a verified charity."""
import csv
from functools import lru_cache
from pathlib import Path

import tldextract
from rapidfuzz.distance import DamerauLevenshtein

from . import result

DATA = Path(__file__).resolve().parent.parent / "data" / "charities.csv"
extract = tldextract.TLDExtract(suffix_list_urls=())  # offline suffix list
# Characters that look alike (digits and Cyrillic letters)
LOOKALIKES = str.maketrans("0135\u0430\u0435\u043e\u0440\u0441\u0445\u0456", "olesaeopcxi")
EXTRA_WORDS = ("donate", "donation", "relief", "fund", "foundation", "help", "flood", "zakat")


@lru_cache
def load_charities():
    with open(DATA, encoding="utf-8-sig", newline="") as file:
        return [(row["name"].strip(), row["official_domain"].strip().lower())
                for row in csv.DictReader(file)]


def normalise(label: str) -> str:
    if label.startswith("xn--"):
        try:
            label = label.encode().decode("idna")
        except UnicodeError:
            pass
    return label.translate(LOOKALIKES).replace("rn", "m").replace("vv", "w").replace("-", "")


def imitates(host: str, official: str) -> bool:
    if f"{official}." in host:  # e.g. edhi.org.donate-now.com
        return True
    label = extract(host).domain
    name = extract(official).domain
    clean, target = normalise(label), normalise(name)
    if clean == target:
        return True
    if len(target) >= 4 and DamerauLevenshtein.distance(clean, target) <= 1:
        return True
    words = label.translate(LOOKALIKES).split("-")
    has_extra = any(word in clean for word in EXTRA_WORDS)
    return target in words or (clean.startswith(target) and has_extra)


def typosquat_check(host: str) -> dict:
    host = host.lower().rstrip(".")
    charities = load_charities()
    registered = extract(host).top_domain_under_public_suffix
    for name, official in charities:
        if registered == official:
            return result("typosquat", 0, f"Official domain of {name}")
    for name, official in charities:
        if imitates(host, official):
            return result("typosquat", 20,
                          f"Looks like {name} ({official}) but is a different domain")
    return result("typosquat", 0, "No imitation of a listed charity found")
