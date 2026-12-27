"""Download daily NASA POWER weather for every EnergyIQ city (2005-2025).

    python ml/data/fetch_nasa_power.py            # all cities
    python ml/data/fetch_nasa_power.py --city Lahore

Writes ml/data/raw/nasa_power/<city>.json. Re-running skips files that exist.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import END_YEAR, NASA_PARAMETERS, RAW_DIR, START_YEAR, locations, slug  # noqa: E402

URL = "https://power.larc.nasa.gov/api/temporal/daily/point"


def fetch(city: dict, out_dir: Path, force: bool = False) -> Path:
    path = out_dir / f"{slug(city['city'])}.json"
    if path.exists() and not force:
        print(f"skip {city['city']} (exists)")
        return path
    params = {
        "parameters": ",".join(NASA_PARAMETERS),
        "community": "RE",
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "start": f"{START_YEAR}0101",
        "end": f"{END_YEAR}1231",
        "format": "JSON",
    }
    for attempt in range(4):
        try:
            response = httpx.get(URL, params=params, timeout=120)
            response.raise_for_status()
            path.write_text(json.dumps(response.json()), encoding="utf-8")
            print(f"saved {city['city']}")
            return path
        except httpx.HTTPError as exc:
            wait = 2**attempt * 5
            print(f"{city['city']}: {exc}; retrying in {wait}s")
            time.sleep(wait)
    raise SystemExit(f"Could not download {city['city']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    out_dir = RAW_DIR / "nasa_power"
    out_dir.mkdir(parents=True, exist_ok=True)
    for city in locations():
        if args.city and city["city"].lower() != args.city.lower():
            continue
        fetch(city, out_dir, args.force)
        time.sleep(1)  # be polite to the API


if __name__ == "__main__":
    main()
