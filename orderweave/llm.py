"""Optional MiniMax rephrasing of graph-derived answers.

The model may only rewrite the deterministic text. It must not invent
SKUs, batches, warehouses, ticket ids, or numbers. Missing keys or HTTP
errors return None and the caller keeps the graph-built answer.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Optional

DEFAULT_BASE = "https://api.minimax.cn/v1"
DEFAULT_MODEL = "MiniMax-M3.1-Flash"


def _key() -> Optional[str]:
    key = os.environ.get("MINIMAX_API_KEY", "").strip()
    return key or None


def maybe_rephrase(question: str, answer: str, facts: dict[str, Any], timeout: float = 8.0) -> Optional[str]:
    key = _key()
    if not key or not answer:
        return None
    base = os.environ.get("MINIMAX_BASE_URL", DEFAULT_BASE).rstrip("/")
    model = os.environ.get("MINIMAX_MODEL", DEFAULT_MODEL)
    # Facts are already structured; send a compact JSON view, not secrets.
    compact = json.dumps(facts, ensure_ascii=False, default=str)
    if len(compact) > 6000:
        compact = compact[:6000] + "…"
    prompt = (
        "You rephrase an operations briefing that was computed from a graph database.\n"
        "Rules:\n"
        "- Rewrite the provided answer more clearly. Keep the same language as the answer.\n"
        "- Do not add SKUs, batch ids, warehouses, suppliers, ticket ids, dates, or numbers "
        "that are not present in the answer or the facts JSON.\n"
        "- Do not invent causes. If the facts are silent, stay silent.\n"
        "- Return only the rephrased briefing, with no preamble.\n\n"
        f"Question:\n{question}\n\nAnswer:\n{answer}\n\nFacts JSON:\n{compact}\n"
    )
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a careful operations editor. You never invent facts."},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 400,
        "temperature": 0.2,
    }
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, OSError):
        return None
    try:
        text = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None
    if not isinstance(text, str):
        return None
    text = text.strip()
    return text or None
