"""Download PVGIS long-term monthly PV output (kWh per kWp) for every EnergyIQ city.

    python ml/data/fetch_pvgis.py

Writes ml/data/raw/pvgis/<city>.json. PVGIS is the reference the model is calibrated
and evaluated against.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import RAW_DIR, locations, slug  # noqa: E402

URL = "https://re.jrc.ec.europa.eu/api/v5_3/PVcalc"


def fetch(city: dict, out_dir: Path, force: bool = False) -> None:
    path = out_dir / f"{slug(city['city'])}.json"
    if path.exists() and not force:
        print(f"skip {city['city']} (exists)")
        return
    params = {
        "lat": city["latitude"],
        "lon": city["longitude"],
        "peakpower": 1,
        "loss": 14,
        "optimalangles": 1,
        "outputformat": "json",
    }
    for attempt in range(4):
        try:
            response = httpx.get(URL, params=params, timeout=60)
            response.raise_for_status()
            path.write_text(json.dumps(response.json()), encoding="utf-8")
            print(f"saved {city['city']}")
            return
        except httpx.HTTPError as exc:
            wait = 2**attempt * 5
            print(f"{city['city']}: {exc}; retrying in {wait}s")
            time.sleep(wait)
    raise SystemExit(f"Could not download {city['city']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    out_dir = RAW_DIR / "pvgis"
    out_dir.mkdir(parents=True, exist_ok=True)
    for city in locations():
        fetch(city, out_dir, args.force)
        time.sleep(1)


if __name__ == "__main__":
    main()
