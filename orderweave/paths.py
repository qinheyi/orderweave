"""Filesystem locations for the app and the persistent Relate store."""

from __future__ import annotations

import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = APP_DIR / "data"
SEED_PATH = Path(os.environ["ORDERWEAVE_SEED"]) if os.environ.get("ORDERWEAVE_SEED") else (DATA_DIR / "seed.json")
STORE_PATH = Path(os.environ["ORDERWEAVE_STORE"]) if os.environ.get("ORDERWEAVE_STORE") else (DATA_DIR / "orderweave.rl")
STATIC_DIR = APP_DIR / "static"
