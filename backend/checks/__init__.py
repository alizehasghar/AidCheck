def result(check: str, points: int, evidence: str) -> dict:
    """Every checker returns this common result format (T04)."""
    return {"check": check, "points": points, "evidence": evidence}
