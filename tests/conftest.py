from __future__ import annotations

import os
from pathlib import Path

import pytest

# Tests must pass without a paid LLM key.
os.environ.pop("MINIMAX_API_KEY", None)

from orderweave.paths import SEED_PATH  # noqa: E402
from orderweave.seed import build_store  # noqa: E402
from orderweave.store import close_thread_connections  # noqa: E402


@pytest.fixture(scope="session")
def seeded_store(tmp_path_factory) -> Path:
    folder = tmp_path_factory.mktemp("orderweave")
    store = folder / "orderweave.rl"
    build_store(SEED_PATH, store)
    return store


@pytest.fixture(autouse=True)
def _close_conns():
    yield
    close_thread_connections()
