from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from orderweave import api, paths
from orderweave.store import close_thread_connections


@pytest.fixture
def client(seeded_store):
    original = paths.STORE_PATH
    paths.STORE_PATH = seeded_store
    close_thread_connections()
    with TestClient(api.app) as c:
        yield c
    close_thread_connections()
    paths.STORE_PATH = original


def test_health_and_stats(client):
    h = client.get("/health")
    assert h.status_code == 200
    body = h.json()
    assert body["ok"] is True
    assert body["stats"]["nodes"] > 0
    s = client.get("/stats")
    assert s.status_code == 200
    assert s.json()["relationships"] > 0


def test_ask_flagship_http_chinese(client):
    res = client.post("/ask", json={"question": "为什么蓝色水壶最近退款变多？"})
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is not False
    assert "B-2026-11" in body["answer"]
    assert "SKU-FLASK-SLATE" in body["answer"] or "岩灰茶瓶" in body["answer"] or "Slate Tea Flask" in body["answer"]
    assert body["used_llm"] is False
    assert body["context"]["batch_id"] == "B-2026-11"


def test_ask_flagship_http_english_get(client):
    res = client.get("/ask", params={"q": "Why have refunds for the blue kettle increased recently?"})
    assert res.status_code == 200
    body = res.json()
    assert "B-2026-11" in body["answer"]
    assert "Slate Tea Flask" in body["answer"]


def test_graph_endpoint(client):
    res = client.get("/graph", params={"sku_id": "SKU-KETTLE-BLUE", "batch_id": "B-2026-11"})
    assert res.status_code == 200
    body = res.json()
    ids = {n["id"] for n in body["nodes"]}
    assert "SKU-KETTLE-BLUE" in ids
    assert "B-2026-11" in ids
    assert "SKU-FLASK-SLATE" in ids


def test_ui_index(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "为什么蓝色水壶最近退款变多？" in res.text


def test_api_works_without_key(client):
    assert "MINIMAX_API_KEY" not in os.environ
    res = client.post("/ask", json={"question": "Why have refunds for the blue kettle increased recently?", "rephrase": True})
    assert res.status_code == 200
    assert res.json()["used_llm"] is False
