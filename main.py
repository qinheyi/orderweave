"""ASGI / CLI entrypoint for local runs and container hosts."""

from __future__ import annotations

import os

from orderweave.api import app

__all__ = ["app"]


if __name__ == "__main__":
    import uvicorn

    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8765"))
    uvicorn.run("main:app", host=host, port=port, factory=False)
