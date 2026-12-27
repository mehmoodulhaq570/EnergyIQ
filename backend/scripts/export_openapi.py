"""Write the API schema the frontend types are generated from.

    python backend/scripts/export_openapi.py   # then: cd frontend && npm run gen:api
"""

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.main import app  # noqa: E402

out = BACKEND.parent / "frontend" / "lib" / "openapi.json"
out.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
print(f"wrote {out}")
