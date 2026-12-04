from __future__ import annotations

from orderweave.queries import graph_stats
from orderweave.seed import load_seed


def test_seed_json_is_coherent():
    seed = load_seed()
    sku_ids = {s["id"] for s in seed["skus"]}
    assert "SKU-KETTLE-BLUE" in sku_ids
    assert "SKU-FLASK-SLATE" in sku_ids
    assert len(seed["skus"]) >= 8
    assert len(seed["suppliers"]) >= 2
    assert len(seed["warehouses"]) >= 2
    assert 30 <= len(seed["orders"]) <= 80
    assert any(b["id"] == "B-2026-11" and "SKU-KETTLE-BLUE" in b["sku_ids"] and "SKU-FLASK-SLATE" in b["sku_ids"] for b in seed["batches"])
    names = {s["name"].lower() for s in seed["skus"]} | {s["name_zh"] for s in seed["skus"]}
    assert "blue kettle" in names
    assert "蓝色水壶" in names


def test_store_counts_in_expected_ranges(seeded_store):
    stats = graph_stats(path=seeded_store)
    assert 150 <= stats["nodes"] <= 250
    assert 300 <= stats["relationships"] <= 600
    labels = stats["labels"]
    assert labels["SKU"] >= 8
    assert labels["Supplier"] >= 2
    assert labels["Warehouse"] >= 2
    assert 30 <= labels["Order"] <= 80
    assert labels["Ticket"] >= 10
    assert labels["Batch"] >= 3
    assert labels["Policy"] >= 1
    assert labels["Shipment"] == labels["Order"]
    rels = stats["relationship_types"]
    for typ in ("CONTAINS", "FILED_ON", "LINKED_TO_BATCH", "INCLUDES", "PRODUCED_BY", "SUPPLIED_BY"):
        assert rels.get(typ, 0) >= 1, typ


def test_seed_is_idempotent_rebuild(seeded_store, tmp_path):
    from orderweave.paths import SEED_PATH
    from orderweave.seed import build_store

    other = tmp_path / "second.rl"
    a = build_store(SEED_PATH, seeded_store)
    b = build_store(SEED_PATH, other)
    assert a["nodes"] == b["nodes"]
    assert a["relationships"] == b["relationships"]
    assert a["labels"] == b["labels"]
