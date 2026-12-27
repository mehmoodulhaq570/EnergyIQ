"""Checks that an advisor answer only quotes numbers EnergyIQ actually produced."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

_EASTERN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_NUMBER = re.compile(
    r"(?<![\w.])(\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*(lakh|lac|crore|million|thousand|k)?(?![\w])",
    re.IGNORECASE,
)
_MULTIPLIERS = {"lakh": 1e5, "lac": 1e5, "crore": 1e7, "million": 1e6, "thousand": 1e3, "k": 1e3}


def extract_numbers(text: str) -> list[float]:
    values = []
    for raw, unit in _NUMBER.findall(text.translate(_EASTERN_DIGITS)):
        try:
            value = float(raw.replace(",", ""))
        except ValueError:
            continue
        values.append(value * _MULTIPLIERS.get((unit or "").lower(), 1))
    return values


def collect_numbers(*sources: Any) -> set[float]:
    found: set[float] = set()

    def walk(value: Any) -> None:
        if isinstance(value, bool) or value is None:
            return
        if isinstance(value, (int, float)):
            found.add(float(value))
            if 0 < abs(value) <= 1:
                found.add(round(float(value) * 100, 4))  # shares shown as percentages
        elif isinstance(value, str):
            found.update(extract_numbers(value))
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, (list, tuple, set)):
            for item in value:
                walk(item)

    for source in sources:
        walk(source)
    return found


def _close(value: float, allowed: Iterable[float]) -> bool:
    for ref in allowed:
        tolerance = max(0.51, abs(ref) * 0.025)
        if abs(value - ref) <= tolerance:
            return True
    return False


def ungrounded_numbers(answer: str, allowed: set[float]) -> list[float]:
    """Numbers in the answer that are not in the allowed set (within rounding)."""
    bad = []
    for value in extract_numbers(answer):
        if value <= 31 and float(value).is_integer():
            continue  # counts, days, months, list numbers
        if 1990 <= value <= 2100 and float(value).is_integer():
            continue  # years
        if value in (100.0, 1000.0):
            continue
        if not _close(value, allowed):
            bad.append(value)
    return bad
