"""Compare the trained model and the EnergyIQ baseline formula against PVGIS.

    python ml/evaluate/evaluate_solar.py [--model ml/models/solar_xgb.joblib]

Writes ml/reports/solar_evaluation.json and .md. The model should beat the baseline
on MAPE for every city before it is shipped.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import joblib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import MODEL_DIR, RAW_DIR, REPO_DIR, REPORT_DIR, locations, slug  # noqa: E402
from features.build_features import load_pvgis  # noqa: E402

DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def baseline_daily(city: str) -> list[float]:
    """EnergyIQ's formula without the model, as kWh/kWp/day."""
    os.environ["ENERGYIQ_MODEL_DIR"] = str(Path("/nonexistent"))
    sys.path.insert(0, str(REPO_DIR / "backend"))
    from app.schemas.solar import PanelSetup
    from app.services.catalog import resolve_location
    from app.services.solar import monthly_kwh_per_kw

    values, _ = monthly_kwh_per_kw(resolve_location(city), PanelSetup())
    return [v / d for v, d in zip(values, DAYS, strict=True)]


def model_daily(bundle: dict, site: dict) -> list[float]:
    rows = []
    for m in range(1, 13):
        features = {
            "latitude": site["latitude"],
            "longitude": site["longitude"],
            "month_sin": np.sin(2 * np.pi * m / 12),
            "month_cos": np.cos(2 * np.pi * m / 12),
            **site["months"][str(m)],
        }
        rows.append([features[n] for n in bundle["feature_names"]])
    return [float(v) for v in bundle["model"].predict(rows)]


def mape(actual: list[float], predicted: list[float]) -> float:
    a, p = np.array(actual), np.array(predicted)
    return float(np.mean(np.abs(p - a) / a) * 100)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, default=MODEL_DIR / "solar_xgb.joblib")
    parser.add_argument("--raw", type=Path, default=RAW_DIR)
    args = parser.parse_args()
    bundle = joblib.load(args.model)
    sites = {s["city"]: s for s in bundle["climatology"]}

    rows = []
    for city in locations():
        name = city["city"]
        pvgis_path = args.raw / "pvgis" / f"{slug(name)}.json"
        if name not in sites or not pvgis_path.exists():
            continue
        reference = load_pvgis(pvgis_path)
        actual = [reference[m] for m in range(1, 13)]
        model_mape = mape(actual, model_daily(bundle, sites[name]))
        base_mape = mape(actual, baseline_daily(name))
        rows.append(
            {
                "city": name,
                "model_mape": round(model_mape, 2),
                "baseline_mape": round(base_mape, 2),
                "model_better": model_mape < base_mape,
            }
        )

    summary = {
        "model_version": bundle["version"],
        "synthetic": bundle.get("synthetic", False),
        "cities": len(rows),
        "model_mean_mape": round(float(np.mean([r["model_mape"] for r in rows])), 2) if rows else None,
        "baseline_mean_mape": round(float(np.mean([r["baseline_mape"] for r in rows])), 2) if rows else None,
        "model_better_everywhere": all(r["model_better"] for r in rows) if rows else False,
        "per_city": rows,
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    suffix = "_synthetic" if summary["synthetic"] else ""
    (REPORT_DIR / f"solar_evaluation{suffix}.json").write_text(json.dumps(summary, indent=2) + "\n")
    lines = [
        f"# Solar model evaluation ({bundle['version']})",
        "",
        "MAPE of monthly kWh/kWp/day against PVGIS (lower is better).",
        "",
        "| City | Model MAPE % | Baseline MAPE % | Model better |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| {r['city']} | {r['model_mape']} | {r['baseline_mape']} | {'yes' if r['model_better'] else 'no'} |"
        for r in rows
    ]
    lines += ["", f"Mean: model {summary['model_mean_mape']}%, baseline {summary['baseline_mean_mape']}%."]
    (REPORT_DIR / f"solar_evaluation{suffix}.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "per_city"}, indent=2))


if __name__ == "__main__":
    main()
