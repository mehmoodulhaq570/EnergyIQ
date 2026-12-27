import os

# Tests never talk to real services.
os.environ.update(
    {
        "ENVIRONMENT": "test",
        "AI_PROVIDER": "fallback",
        "GEMINI_API_KEY": "",
        "QWEN_API_KEY": "",
        "SUPABASE_URL": "",
        "SUPABASE_ANON_KEY": "",
        "SUPABASE_SERVICE_ROLE_KEY": "",
        "SUPABASE_JWT_SECRET": "",
        "RATE_LIMIT_PER_MINUTE": "100000",
        "ADVISOR_RATE_LIMIT_PER_MINUTE": "100000",
    }
)

import pytest  # noqa: E402
from app.core.middleware import limiter  # noqa: E402
from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    limiter.hits.clear()
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


def lahore_appliances() -> dict:
    return {
        "location_city": "Lahore",
        "property_type": "house",
        "input_mode": "appliances",
        "appliances": [
            {"appliance_key": "air_conditioner", "quantity": 2, "hours_per_day": 8, "power_w": 1500},
            {"appliance_key": "fan", "quantity": 5, "hours_per_day": 12},
            {"appliance_key": "refrigerator", "quantity": 1, "hours_per_day": 24},
            {"appliance_key": "led_light", "quantity": 10, "hours_per_day": 6},
            {"appliance_key": "water_pump", "quantity": 1, "hours_per_day": 1},
        ],
    }
