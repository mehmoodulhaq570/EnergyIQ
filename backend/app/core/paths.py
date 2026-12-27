from pathlib import Path

from app.core.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


def _resolve(configured: str | None, *candidates: Path) -> Path:
    if configured:
        return Path(configured)
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


_settings = get_settings()

# In the repo, data/ sits next to backend/. In the Docker image it is copied to /app/data.
DATA_DIR = _resolve(_settings.energyiq_data_dir, PROJECT_DIR / "data", BACKEND_DIR / "data")
MODEL_DIR = _resolve(_settings.energyiq_model_dir, PROJECT_DIR / "ml" / "models", BACKEND_DIR / "ml" / "models")
