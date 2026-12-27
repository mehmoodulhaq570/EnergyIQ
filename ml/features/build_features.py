"""Turn raw NASA POWER and PVGIS files into a monthly training table.

One row per city, year and month:
  features = monthly means of irradiance, clearness, temperature, wind, cloud + location
  target   = pvlib-simulated kWh/kWp/day for that month, calibrated per city so its
             long-term monthly mean matches PVGIS.

    python ml/features/build_features.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import PROCESSED_DIR, RAW_DIR, TARGET, locations, slug  # noqa: E402
from features.physics import daily_yield  # noqa: E402

RENAME = {
    "ALLSKY_SFC_SW_DWN": "ghi",
    "CLRSKY_SFC_SW_DWN": "clear_sky_ghi",
    "ALLSKY_KT": "clearness",
    "T2M": "t2m",
    "T2M_MAX": "t2m_max",
    "WS2M": "wind",
    "CLOUD_AMT": "cloud",
}


def load_nasa(path: Path) -> pd.DataFrame:
    raw = json.loads(path.read_text(encoding="utf-8"))
    params = raw["properties"]["parameter"]
    frame = pd.DataFrame({RENAME[k]: pd.Series(v) for k, v in params.items() if k in RENAME})
    frame.index = pd.to_datetime(frame.index, format="%Y%m%d")
    return frame.replace(-999.0, np.nan).dropna()


def load_pvgis(path: Path) -> dict[int, float]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {int(m["month"]): float(m["E_d"]) for m in raw["outputs"]["monthly"]["fixed"]}


def city_rows(city: dict, raw_dir: Path, sample_every: int) -> pd.DataFrame | None:
    nasa_path = raw_dir / "nasa_power" / f"{slug(city['city'])}.json"
    pvgis_path = raw_dir / "pvgis" / f"{slug(city['city'])}.json"
    if not nasa_path.exists():
        print(f"missing NASA data for {city['city']}; skipped")
        return None
    daily = load_nasa(nasa_path)
    # Simulate a subset of days to keep this fast; monthly means stay representative.
    sim = daily.iloc[::sample_every].copy()
    sim["yield"] = [
        daily_yield(city["latitude"], city["longitude"], ts, r.ghi, r.t2m, r.t2m_max, r.wind)
        for ts, r in sim.iterrows()
    ]
    monthly = daily.groupby([daily.index.year, daily.index.month]).mean()
    monthly.index.names = ["year", "month"]
    sim_monthly = sim.groupby([sim.index.year, sim.index.month])["yield"].mean()
    sim_monthly.index.names = ["year", "month"]
    monthly["physics"] = sim_monthly
    monthly = monthly.dropna().reset_index()

    if pvgis_path.exists():
        reference = load_pvgis(pvgis_path)
        long_term = monthly.groupby("month")["physics"].mean()
        factor = monthly["month"].map(lambda m: reference[m] / long_term[m] if long_term[m] > 0 else 1.0)
        monthly[TARGET] = monthly["physics"] * factor
        monthly["pvgis"] = monthly["month"].map(reference)
    else:
        print(f"no PVGIS reference for {city['city']}; using uncalibrated physics")
        monthly[TARGET] = monthly["physics"]
        monthly["pvgis"] = np.nan

    monthly["city"] = city["city"]
    monthly["latitude"] = city["latitude"]
    monthly["longitude"] = city["longitude"]
    monthly["month_sin"] = np.sin(2 * np.pi * monthly["month"] / 12)
    monthly["month_cos"] = np.cos(2 * np.pi * monthly["month"] / 12)
    return monthly


def build(
    raw_dir: Path = RAW_DIR, out: Path = PROCESSED_DIR / "solar_monthly.csv", sample_every: int = 3
) -> pd.DataFrame:
    frames = [f for f in (city_rows(c, raw_dir, sample_every) for c in locations()) if f is not None]
    if not frames:
        raise SystemExit(f"No raw data in {raw_dir}. Run the fetch scripts (or make_synthetic.py) first.")
    table = pd.concat(frames, ignore_index=True)
    table["synthetic"] = any(
        json.loads(p.read_text()).get("synthetic", False) for p in (raw_dir / "nasa_power").glob("*.json")
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False)
    print(f"wrote {len(table)} rows for {table['city'].nunique()} cities to {out}")
    return table


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=RAW_DIR)
    parser.add_argument("--out", type=Path, default=PROCESSED_DIR / "solar_monthly.csv")
    parser.add_argument("--sample-every", type=int, default=3, help="Simulate every Nth day")
    args = parser.parse_args()
    build(args.raw, args.out, args.sample_every)
