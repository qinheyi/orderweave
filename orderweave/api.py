"""FastAPI app: health, stats, ask, and a small graph neighborhood payload."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .explain import ask as run_ask
from . import paths
from .paths import STATIC_DIR
from .queries import graph_stats, neighborhood
from .store import close_thread_connections

app = FastAPI(
    title="OrderWeave",
    version=__version__,
    description="E-commerce operations assistant over a persistent Relate graph.",
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    context: Optional[dict[str, Any]] = None
    rephrase: bool = False


class AskResponse(BaseModel):
    ok: bool
    question: str
    language: str
    intent: str
    answer: str
    answer_rephrased: Optional[str] = None
    used_llm: bool = False
    facts: dict[str, Any] = Field(default_factory=dict)
    nodes: list[dict[str, Any]] = Field(default_factory=list)
    edges: list[dict[str, Any]] = Field(default_factory=list)
    paths: list[list[str]] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    route: dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


@app.on_event("shutdown")
def _shutdown() -> None:
    close_thread_connections()


@app.get("/health")
def health() -> dict[str, Any]:
    exists = paths.STORE_PATH.is_file()
    stats = None
    if exists:
        try:
            stats = graph_stats()
        except Exception as exc:  # pragma: no cover - surfaced to the client
            return {"ok": False, "store": str(paths.STORE_PATH), "store_exists": True, "error": str(exc)}
    return {
        "ok": exists and bool(stats and stats.get("nodes")),
        "service": "orderweave",
        "version": __version__,
        "store": str(paths.STORE_PATH),
        "store_exists": exists,
        "stats": stats,
    }


@app.get("/stats")
def stats() -> dict[str, Any]:
    if not paths.STORE_PATH.is_file():
        raise HTTPException(status_code=503, detail=f"Relate store missing at {paths.STORE_PATH}. Run python seed.py")
    payload = graph_stats()
    payload["ok"] = True
    payload["store"] = str(paths.STORE_PATH)
    return payload


@app.get("/graph")
def graph(
    sku_id: Optional[str] = Query(default=None),
    batch_id: Optional[str] = Query(default=None),
) -> dict[str, Any]:
    if not paths.STORE_PATH.is_file():
        raise HTTPException(status_code=503, detail="Relate store missing. Run python seed.py")
    payload = neighborhood(sku_id=sku_id, batch_id=batch_id)
    payload["ok"] = True
    return payload


def _run_question(question: str, context: Optional[dict], rephrase: bool) -> dict[str, Any]:
    if not paths.STORE_PATH.is_file():
        raise HTTPException(status_code=503, detail="Relate store missing. Run python seed.py")
    return run_ask(question, context, rephrase=rephrase)


@app.post("/ask", response_model=AskResponse)
def ask_post(body: AskRequest) -> dict[str, Any]:
    return _run_question(body.question, body.context, body.rephrase)


@app.get("/ask", response_model=AskResponse)
def ask_get(
    q: str = Query(..., min_length=1, description="Question text"),
    rephrase: bool = False,
    sku_id: Optional[str] = None,
    batch_id: Optional[str] = None,
) -> dict[str, Any]:
    context = {}
    if sku_id:
        context["sku_id"] = sku_id
    if batch_id:
        context["batch_id"] = batch_id
    return _run_question(q, context or None, rephrase)


@app.get("/")
def index() -> FileResponse:
    page = STATIC_DIR / "index.html"
    if not page.is_file():
        raise HTTPException(status_code=404, detail="UI not packaged")
    return FileResponse(page)


if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
