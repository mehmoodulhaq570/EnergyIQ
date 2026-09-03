import json

from app.core.paths import DATA_DIR
from app.schemas.catalog import Appliance, Location


def get_locations() -> list[Location]:
    path = DATA_DIR / "solar" / "pakistan_locations.json"
    return [Location(**item) for item in json.loads(path.read_text(encoding="utf-8"))]


def get_appliances() -> list[Appliance]:
    path = DATA_DIR / "appliances" / "default_appliances.json"
    return [Appliance(**item) for item in json.loads(path.read_text(encoding="utf-8"))]
