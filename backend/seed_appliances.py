"""Seed the appliances table from the default_appliances.json catalog."""

import json
import sys
from pathlib import Path

# Add backend to path so we can import the supabase client
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Load env
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

from app.core.supabase_client import get_service_client as get_supabase_client

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "appliances" / "default_appliances.json"


def seed():
    with open(DATA_PATH, encoding="utf-8") as f:
        appliances = json.load(f)

    sb = get_supabase_client()
    inserted = 0

    for item in appliances:
        # Upsert by key (unique constraint)
        result = (
            sb.table("appliances")
            .upsert(
                {
                    "key": item["key"],
                    "name": item["name"],
                    "default_power_w": item["default_power_w"],
                    "typical_hours_per_day": item["typical_hours_per_day"],
                    "category": item["category"],
                    "duty_cycle": item["duty_cycle"],
                    "season_profile": item["season_profile"],
                    "daytime_share": item["daytime_share"],
                    "used_in": item["used_in"],
                },
                on_conflict="key",
            )
            .execute()
        )

        if result.data:
            inserted += 1
            print(f"  Upserted: {item['key']} ({item['name']})")

    print(f"\nDone. {inserted} appliances seeded.")


if __name__ == "__main__":
    seed()
