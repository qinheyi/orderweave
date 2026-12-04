from __future__ import annotations

import os

from orderweave.explain import ask
from orderweave.router import route


def _has_batch_and_sibling(payload: dict) -> None:
    blob = " ".join(
        [
            payload.get("answer") or "",
            str(payload.get("facts") or ""),
            str(payload.get("context") or ""),
        ]
    )
    assert "B-2026-11" in blob
    assert "SKU-FLASK-SLATE" in blob or "Slate Tea Flask" in blob or "岩灰茶瓶" in blob
    assert payload.get("ok") is not False
    facts = payload.get("facts") or {}
    batch = (facts.get("batch") or {})
    assert batch.get("id") == "B-2026-11"
    siblings = facts.get("other_affected_skus") or facts.get("skus") or []
    assert any(s.get("id") == "SKU-FLASK-SLATE" or s.get("name") == "Slate Tea Flask" for s in siblings)


def test_flagship_chinese(seeded_store):
    payload = ask("为什么蓝色水壶最近退款变多？", path=seeded_store, rephrase=False)
    assert payload["intent"] == "refund_spike"
    assert payload["used_llm"] is False
    assert payload["language"] == "zh"
    _has_batch_and_sibling(payload)
    assert "岩灰茶瓶" in payload["answer"] or "Slate Tea Flask" in payload["answer"]
    assert "B-2026-11" in payload["answer"]
    assert payload["context"]["sku_id"] == "SKU-KETTLE-BLUE"
    assert payload["context"]["batch_id"] == "B-2026-11"


def test_flagship_english(seeded_store):
    payload = ask("Why have refunds for the blue kettle increased recently?", path=seeded_store, rephrase=False)
    assert payload["intent"] == "refund_spike"
    assert payload["used_llm"] is False
    _has_batch_and_sibling(payload)
    assert "B-2026-11" in payload["answer"]
    assert "Slate Tea Flask" in payload["answer"]
    assert "Harbor Metals" in payload["answer"]


def test_followup_uses_last_batch(seeded_store):
    first = ask("为什么蓝色水壶最近退款变多？", path=seeded_store)
    follow = ask("Which other SKUs share that batch?", context=first["context"], path=seeded_store)
    assert follow["intent"] == "batch_impact"
    assert follow["route"]["used_context"]
    assert "SKU-FLASK-SLATE" in follow["answer"] or "Slate Tea Flask" in follow["answer"]
    assert "B-2026-11" in follow["answer"]


def test_router_keywords():
    r = route("为什么蓝色水壶最近退款变多？")
    assert r.intent == "refund_spike"
    assert r.sku_id == "SKU-KETTLE-BLUE"
    r2 = route("What does the quality refund policy say?")
    assert r2.intent == "policy"


def test_no_minimax_key_required(seeded_store):
    assert "MINIMAX_API_KEY" not in os.environ
    payload = ask("Why have refunds for the blue kettle increased recently?", path=seeded_store, rephrase=True)
    assert payload["used_llm"] is False
    assert payload["answer_rephrased"] is None
    assert "B-2026-11" in payload["answer"]
