"""Vercel Python serverless WSGI entry point for the CareBridge Flask API."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# When imported as `api.index` from the repo root, Python caches the root `api/`
# namespace package before `BACKEND_DIR` is added to `sys.path`. Expose
# `backend/api` submodules under `api` so `from api.<blueprint> import ...` resolves.
if "api" in sys.modules:
    backend_api = str(BACKEND_DIR / "api")
    pkg_path = getattr(sys.modules["api"], "__path__", None)
    if pkg_path is not None and backend_api not in pkg_path:
        sys.modules["api"].__path__ = [backend_api, *pkg_path]

from app import create_app

app = create_app()
