"""Train the EnergyIQ solar model (XGBoost) and save it with Joblib.

    python ml/train/train_solar.py                  # uses ml/data/processed/solar_monthly.csv
    python ml/train/train_solar.py --synthetic      # offline smoke test with invented data

The bundle at ml/models/solar_xgb.joblib is loaded by the backend automatically.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLIMATE_FEATURES, FEATURE_NAMES, MODEL_DIR, PROCESSED_DIR, REPORT_DIR, TARGET  # noqa: E402

PARAMS = {
    "n_estimators": 400,
    "max_depth": 4,
    "learning_rate": 0.05,
    "subsample": 0.9,
    "colsample_bytree": 0.9,
    "min_child_weight": 3,
    "reg_lambda": 1.0,
    "random_state": 42,
    "n_jobs": 2,
}


def new_model() -> XGBRegressor:
    return XGBRegressor(objective="reg:squarederror", **PARAMS)


def mape(actual: np.ndarray, predicted: np.ndarray) -> float:
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    mask = actual > 0
    return float(np.mean(np.abs(predicted[mask] - actual[mask]) / actual[mask]) * 100)


def leave_one_city_out(table: pd.DataFrame) -> dict[str, dict[str, float]]:
    """Train without each city, then score its long-term monthly profile."""
    results = {}
    for city in sorted(table["city"].unique()):
        train, test = table[table["city"] != city], table[table["city"] == city]
        model = new_model().fit(train[FEATURE_NAMES], train[TARGET])
        test = test.assign(pred=model.predict(test[FEATURE_NAMES]))
        monthly = test.groupby("month")[[TARGET, "pred"]].mean()
        reference = test.groupby("month")["pvgis"].mean()
        actual = reference if reference.notna().all() else monthly[TARGET]
        results[city] = {
            "mae_kwh_per_kwp_day": round(float(np.mean(np.abs(monthly["pred"] - actual))), 4),
            "mape_percent": round(mape(actual.values, monthly["pred"].values), 2),
        }
    return results


def climatology(table: pd.DataFrame) -> list[dict]:
    sites = []
    for city, group in table.groupby("city"):
        means = group.groupby("month")[CLIMATE_FEATURES].mean()
        sites.append(
            {
                "city": city,
                "latitude": float(group["latitude"].iloc[0]),
                "longitude": float(group["longitude"].iloc[0]),
                "months": {str(m): {k: round(float(v), 4) for k, v in row.items()} for m, row in means.iterrows()},
            }
        )
    return sites


def uncertainty(table: pd.DataFrame) -> dict[str, float]:
    """Year-to-year spread around each city's long-term monthly mean."""
    mean = table.groupby(["city", "month"])[TARGET].transform("mean")
    ratio = (table[TARGET] / mean).replace([np.inf, -np.inf], np.nan).dropna()
    # Spread of a whole year is smaller than of single months.
    yearly = table.assign(r=ratio).groupby(["city", "year"])["r"].mean()
    return {"p10_factor": round(float(yearly.quantile(0.10)), 4), "p90_factor": round(float(yearly.quantile(0.90)), 4)}


def train(table: pd.DataFrame, out: Path, synthetic: bool) -> dict:
    cv = leave_one_city_out(table)
    model = new_model().fit(table[FEATURE_NAMES], table[TARGET])
    now = datetime.now(UTC)
    version = f"xgb-{now:%Y%m%d}" + ("-synthetic" if synthetic else "")
    metrics = {
        "cities": len(cv),
        "rows": int(len(table)),
        "mean_mape_percent": round(float(np.mean([v["mape_percent"] for v in cv.values()])), 2),
        "worst_mape_percent": round(float(np.max([v["mape_percent"] for v in cv.values()])), 2),
        "per_city": cv,
    }
    bundle = {
        "model": model,
        "feature_names": FEATURE_NAMES,
        "version": version,
        "trained_at": now.isoformat(),
        "synthetic": synthetic,
        "metrics": {k: v for k, v in metrics.items() if k != "per_city"},
        "climatology": climatology(table),
        "uncertainty": uncertainty(table),
        "params": PARAMS,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out)
    report = {
        "version": version,
        "trained_at": now.isoformat(),
        "synthetic": synthetic,
        **metrics,
        "uncertainty": bundle["uncertainty"],
    }
    print(json.dumps({k: v for k, v in report.items() if k != "per_city"}, indent=2))
    print(f"saved model to {out}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--table", type=Path, default=PROCESSED_DIR / "solar_monthly.csv")
    parser.add_argument("--out", type=Path, default=MODEL_DIR / "solar_xgb.joblib")
    parser.add_argument(
        "--synthetic", action="store_true", help="Generate invented data and train on it (testing only)"
    )
    parser.add_argument(
        "--min-calibrated-cities",
        type=int,
        default=10,
        help="Refuse to train unless at least this many cities have a PVGIS reference",
    )
    args = parser.parse_args()

    if args.synthetic:
        from data.make_synthetic import make
        from features.build_features import build

        tmp = Path(tempfile.mkdtemp(prefix="energyiq-synthetic-"))
        make(tmp / "raw", 2018, 2020)
        table = build(tmp / "raw", tmp / "solar_monthly.csv", sample_every=10)
        if args.out == MODEL_DIR / "solar_xgb.joblib":
            args.out = tmp / "solar_xgb.joblib"  # never overwrite the real model with a synthetic one
    else:
        if not args.table.exists():
            raise SystemExit(f"{args.table} not found. Run ml/features/build_features.py first.")
        table = pd.read_csv(args.table)

    synthetic = bool(args.synthetic or table.get("synthetic", pd.Series([False])).any())
    if not synthetic:
        calibrated = int(table.loc[table["pvgis"].notna(), "city"].nunique()) if "pvgis" in table else 0
        if calibrated < args.min_calibrated_cities:
            raise SystemExit(
                f"Only {calibrated} cities have a PVGIS reference (need {args.min_calibrated_cities}). "
                "Without it the model only copies the uncalibrated physics and can't be evaluated. "
                "Rerun ml/data/fetch_pvgis.py when PVGIS is reachable, then build_features.py."
            )
    report = train(table, args.out, synthetic)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    name = "solar_training_synthetic.json" if synthetic else "solar_training.json"
    (REPORT_DIR / name).write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
