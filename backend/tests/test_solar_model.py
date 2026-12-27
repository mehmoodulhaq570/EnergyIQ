import joblib
import pytest
from app.core.config import get_settings
from app.schemas.solar import SolarForecastRequest
from app.services import solar_model
from app.services.solar import forecast_solar_generation

FEATURES = [
    "latitude",
    "longitude",
    "month_sin",
    "month_cos",
    "ghi",
    "clear_sky_ghi",
    "clearness",
    "t2m",
    "t2m_max",
    "wind",
    "cloud",
]


class ConstantModel:
    """Stands in for the XGBoost regressor: 4.5 kWh/kWp/day every month."""

    def predict(self, rows):
        return [4.5 for _ in rows]


def bundle(synthetic=False):
    months = {str(m): {k: 1.0 for k in FEATURES[4:]} for m in range(1, 13)}
    return {
        "model": ConstantModel(),
        "feature_names": FEATURES,
        "version": "xgb-test",
        "synthetic": synthetic,
        "climatology": [{"city": "Lahore", "latitude": 31.52, "longitude": 74.36, "months": months}],
        "uncertainty": {"p10_factor": 0.95, "p90_factor": 1.04},
        "metrics": {"mean_mape_percent": 3.0},
    }


@pytest.fixture
def model_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(solar_model, "MODEL_DIR", tmp_path)
    solar_model.load_bundle.cache_clear()
    yield tmp_path
    solar_model.load_bundle.cache_clear()


def test_trained_model_is_used(model_dir):
    joblib.dump(bundle(), model_dir / solar_model.MODEL_FILE)
    result = forecast_solar_generation(SolarForecastRequest(location_city="Lahore", system_capacity_kw=2))
    assert result.method == "ml" and result.model_version == "xgb-test"
    assert result.expected_annual_generation_kwh == pytest.approx(4.5 * 365 * 2, rel=1e-6)
    assert result.annual_p10_kwh == pytest.approx(result.expected_annual_generation_kwh * 0.95, rel=1e-6)
    assert result.confidence == "high"


def test_baseline_without_model(model_dir):
    assert (
        forecast_solar_generation(SolarForecastRequest(location_city="Lahore", system_capacity_kw=2)).method
        == "baseline"
    )


def test_broken_model_file_falls_back(model_dir):
    (model_dir / solar_model.MODEL_FILE).write_bytes(b"not a model")
    assert solar_model.load_bundle() is None


def test_synthetic_model_refused_in_production(model_dir, monkeypatch):
    joblib.dump(bundle(synthetic=True), model_dir / solar_model.MODEL_FILE)
    monkeypatch.setattr(get_settings(), "environment", "production")
    assert solar_model.load_bundle() is None
