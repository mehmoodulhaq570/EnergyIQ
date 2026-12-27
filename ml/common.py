"""Shared paths and helpers for the EnergyIQ solar ML pipeline."""

from __future__ import annotations

import json
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
REPO_DIR = ML_DIR.parent
RAW_DIR = ML_DIR / "data" / "raw"
PROCESSED_DIR = ML_DIR / "data" / "processed"
MODEL_DIR = ML_DIR / "models"
REPORT_DIR = ML_DIR / "reports"
LOCATIONS_FILE = REPO_DIR / "data" / "solar" / "pakistan_locations.json"

START_YEAR, END_YEAR = 2005, 2025
NASA_PARAMETERS = [
    "ALLSKY_SFC_SW_DWN",  # all-sky surface irradiance, kWh/m2/day
    "CLRSKY_SFC_SW_DWN",  # clear-sky surface irradiance, kWh/m2/day
    "ALLSKY_KT",  # clearness index
    "T2M",  # air temperature at 2 m, C
    "T2M_MAX",
    "WS2M",  # wind speed at 2 m, m/s
    "CLOUD_AMT",  # cloud amount, %
]
# Climatology features the backend sends to the model, in this order.
CLIMATE_FEATURES = ["ghi", "clear_sky_ghi", "clearness", "t2m", "t2m_max", "wind", "cloud"]
FEATURE_NAMES = ["latitude", "longitude", "month_sin", "month_cos", *CLIMATE_FEATURES]
TARGET = "kwh_per_kwp_day"


def locations() -> list[dict]:
    return json.loads(LOCATIONS_FILE.read_text(encoding="utf-8"))


def slug(city: str) -> str:
    return city.lower().replace(" ", "_")
