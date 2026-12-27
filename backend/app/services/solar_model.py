"""Loads the trained solar model from ml/models if one has been built.

The bundle is written by ml/train/train_solar.py and holds the regressor, the feature
order, monthly climatology per site, uncertainty factors and evaluation metrics.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.paths import MODEL_DIR

MODEL_FILE = "solar_xgb.joblib"
logger = get_logger("solar_model")


@lru_cache
def load_bundle() -> dict[str, Any] | None:
    path = MODEL_DIR / MODEL_FILE
    if not path.exists():
        return None
    try:
        import joblib

        bundle = joblib.load(path)
    except Exception:
        logger.exception("Could not load solar model from %s; using the baseline", path)
        return None
    if bundle.get("synthetic") and get_settings().environment == "production":
        logger.error("Refusing to use synthetic solar model %s in production", bundle.get("version"))
        return None
    logger.info("Loaded solar model %s", bundle.get("version"))
    return bundle


def model_info() -> dict[str, Any]:
    bundle = load_bundle()
    if bundle is None:
        return {"version": "baseline-v1", "method": "baseline"}
    return {
        "version": bundle.get("version", "unknown"),
        "method": "ml",
        "trained_at": bundle.get("trained_at"),
        "metrics": bundle.get("metrics", {}),
        "synthetic": bundle.get("synthetic", False),
    }


def _nearest_site(bundle: dict[str, Any], lat: float, lon: float) -> dict[str, Any]:
    sites = bundle["climatology"]
    return min(sites, key=lambda s: (s["latitude"] - lat) ** 2 + (s["longitude"] - lon) ** 2)


def predict_kwh_per_kwp_day(lat: float, lon: float) -> tuple[list[float], dict[str, float]] | None:
    """12 monthly values of kWh per kWp per day, or None without a model."""
    bundle = load_bundle()
    if bundle is None:
        return None
    site = _nearest_site(bundle, lat, lon)
    rows = []
    for month in range(1, 13):
        clim = site["months"][str(month)]
        features = {
            "latitude": lat,
            "longitude": lon,
            "month_sin": math.sin(2 * math.pi * month / 12),
            "month_cos": math.cos(2 * math.pi * month / 12),
            **clim,
        }
        rows.append([features[name] for name in bundle["feature_names"]])
    predictions = bundle["model"].predict(rows)
    values = [max(float(v), 0.0) for v in predictions]
    return values, bundle.get("uncertainty", {"p10_factor": 0.92, "p90_factor": 1.06})
