"""Write fake NASA POWER and PVGIS files so the pipeline can be tested offline.

The numbers are invented. A model trained on them is marked synthetic and must
never be shipped. Use it only for CI and for checking the scripts run.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import RAW_DIR, locations, slug  # noqa: E402


def make(out: Path, start_year: int, end_year: int, seed: int = 7) -> None:
    rng = np.random.default_rng(seed)
    (out / "nasa_power").mkdir(parents=True, exist_ok=True)
    (out / "pvgis").mkdir(parents=True, exist_ok=True)
    for city in locations():
        lat = city["latitude"]
        params: dict[str, dict[str, float]] = {
            k: {}
            for k in ["ALLSKY_SFC_SW_DWN", "CLRSKY_SFC_SW_DWN", "ALLSKY_KT", "T2M", "T2M_MAX", "WS2M", "CLOUD_AMT"]
        }
        day = date(start_year, 1, 1)
        while day.year <= end_year:
            doy = day.timetuple().tm_yday
            decl = 23.44 * math.sin(math.radians(360 / 365 * (doy - 81)))
            clear = 9.5 * math.cos(math.radians(lat - decl)) ** 1.6
            monsoon = 0.25 if city["climate_zone"] in {"composite", "hot_humid"} and 180 <= doy <= 250 else 0.0
            kt = float(np.clip(0.68 - monsoon + rng.normal(0, 0.06), 0.15, 0.8))
            ghi = clear * kt / 0.75
            t2m = 22 + 11 * math.sin(math.radians(360 / 365 * (doy - 110))) - (lat - 30) * 0.8 + rng.normal(0, 2)
            key = day.strftime("%Y%m%d")
            params["ALLSKY_SFC_SW_DWN"][key] = round(ghi, 3)
            params["CLRSKY_SFC_SW_DWN"][key] = round(clear, 3)
            params["ALLSKY_KT"][key] = round(kt, 3)
            params["T2M"][key] = round(t2m, 2)
            params["T2M_MAX"][key] = round(t2m + 7 + rng.normal(0, 1), 2)
            params["WS2M"][key] = round(abs(rng.normal(2.5, 0.8)), 2)
            params["CLOUD_AMT"][key] = round(float(np.clip((0.8 - kt) * 120, 0, 100)), 1)
            day += timedelta(days=1)
        (out / "nasa_power" / f"{slug(city['city'])}.json").write_text(
            json.dumps({"synthetic": True, "properties": {"parameter": params}})
        )
        monthly = [
            {"month": m, "E_d": round(4.6 + 1.2 * math.sin(math.radians(30 * (m - 3))) - (lat - 30) * 0.03, 3)}
            for m in range(1, 13)
        ]
        (out / "pvgis" / f"{slug(city['city'])}.json").write_text(
            json.dumps({"synthetic": True, "outputs": {"monthly": {"fixed": monthly}}})
        )
    print(f"wrote synthetic data for {len(locations())} cities to {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=RAW_DIR)
    parser.add_argument("--start-year", type=int, default=2018)
    parser.add_argument("--end-year", type=int, default=2020)
    args = parser.parse_args()
    make(args.out, args.start_year, args.end_year)
