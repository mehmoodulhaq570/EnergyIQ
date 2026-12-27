"""Cached access to the JSON files in data/."""

import json
from functools import cache
from typing import Any

from app.core.paths import DATA_DIR


@cache
def load_json(relative_path: str) -> Any:
    return json.loads((DATA_DIR / relative_path).read_text(encoding="utf-8"))


def residential_tariff() -> dict[str, Any]:
    return load_json("tariffs/residential.json")


def commercial_tariff() -> dict[str, Any]:
    return load_json("tariffs/commercial.json")


def bill_charges() -> dict[str, Any]:
    return load_json("tariffs/bill_charges.json")


def discos() -> dict[str, Any]:
    return load_json("tariffs/discos.json")


def solar_assumptions() -> dict[str, Any]:
    return load_json("solar/solar_assumptions.json")


def system_costs() -> dict[str, Any]:
    return load_json("solar/system_costs.json")


def usage_profiles() -> dict[str, Any]:
    return load_json("appliances/usage_profiles.json")
