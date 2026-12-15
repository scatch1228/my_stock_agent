"""Kiwoom returns every number as a string, often with a leading +/- sign."""
from __future__ import annotations


def _clean(value) -> str | None:
    if value is None:
        return None
    s = str(value).strip().replace(",", "")
    return s or None


def to_int(value, *, absolute: bool = False) -> int | None:
    s = _clean(value)
    if s is None:
        return None
    try:
        n = int(float(s))
    except ValueError:
        return None
    return abs(n) if absolute else n


def to_float(value, *, absolute: bool = False) -> float | None:
    s = _clean(value)
    if s is None:
        return None
    try:
        x = float(s)
    except ValueError:
        return None
    return abs(x) if absolute else x
