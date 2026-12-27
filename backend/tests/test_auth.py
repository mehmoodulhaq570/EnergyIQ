import time

import jwt
import pytest
from app.core.config import get_settings

SECRET = "test-secret-with-enough-length-0123456789"


@pytest.fixture
def jwt_secret(monkeypatch):
    monkeypatch.setattr(get_settings(), "supabase_jwt_secret", SECRET)


def token(**overrides):
    claims = {"sub": "user-1", "email": "a@example.com", "aud": "authenticated", "exp": int(time.time()) + 600}
    claims.update(overrides)
    return jwt.encode(claims, SECRET, algorithm="HS256")


def test_valid_token(client, jwt_secret):
    response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token()}"})
    assert response.status_code == 200
    assert response.json() == {"id": "user-1", "email": "a@example.com"}


@pytest.mark.parametrize(
    "bad",
    [
        token(exp=int(time.time()) - 10),
        token(aud="anon"),
        jwt.encode({"sub": "x", "aud": "authenticated"}, "wrong-secret-0123456789012345678901", algorithm="HS256"),
        "not-a-jwt",
    ],
)
def test_bad_tokens_are_rejected(client, jwt_secret, bad):
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {bad}"}).status_code == 401


def test_bad_token_is_not_treated_as_anonymous(client, jwt_secret):
    response = client.post(
        "/api/v1/analysis",
        headers={"Authorization": "Bearer nope"},
        json={
            "profile": {
                "location_city": "Lahore",
                "property_type": "house",
                "input_mode": "monthly_kwh",
                "monthly_kwh": 300,
            }
        },
    )
    assert response.status_code == 401


def test_wrong_scheme(client, jwt_secret):
    assert client.get("/api/v1/me", headers={"Authorization": "Basic abc"}).status_code == 401


def test_sign_in_not_configured(client):
    response = client.get("/api/v1/me", headers={"Authorization": "Bearer abc"})
    assert response.status_code == 503
