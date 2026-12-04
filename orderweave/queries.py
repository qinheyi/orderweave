"""Parameterized Cypher traversals for OrderWeave questions."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from .store import execute, scalar

# Recent window used by the flagship refund-spike question (ISO date strings).
RECENT_SINCE = "2026-11-09"
EARLY_SINCE = "2026-10-13"
EARLY_UNTIL = "2026-11-09"


def graph_stats(path: Path | str | None = None, conn=None) -> dict[str, Any]:
    nodes = scalar("MATCH (n) RETURN count(n) AS n", path=path, conn=conn) or 0
    rels = scalar("MATCH ()-[r]->() RETURN count(r) AS n", path=path, conn=conn) or 0
    labels, _ = execute(
        "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label",
        path=path,
        conn=conn,
    )
    rel_types, _ = execute(
        "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS n ORDER BY type",
        path=path,
        conn=conn,
    )
    return {
        "nodes": nodes,
        "relationships": rels,
        "labels": {row["label"]: row["n"] for row in labels},
        "relationship_types": {row["type"]: row["n"] for row in rel_types},
    }


def find_sku(sku_id: Optional[str] = None, path: Path | str | None = None, conn=None) -> Optional[dict]:
    if not sku_id:
        return None
    rows, _ = execute(
        """
        MATCH (s:SKU {id: $id})
        OPTIONAL MATCH (s)-[:SUPPLIED_BY]->(sup:Supplier)
        RETURN s.id AS id, s.name AS name, s.name_zh AS name_zh,
               s.color AS color, s.category AS category,
               s.price_cents AS price_cents,
               sup.id AS supplier_id, sup.name AS supplier_name
        """,
        {"id": sku_id},
        path=path,
        conn=conn,
    )
    return rows[0] if rows else None


def find_batch(batch_id: Optional[str] = None, path: Path | str | None = None, conn=None) -> Optional[dict]:
    if not batch_id:
        return None
    rows, _ = execute(
        """
        MATCH (b:Batch {id: $id})-[:PRODUCED_BY]->(sup:Supplier)
        RETURN b.id AS id, b.produced_on AS produced_on,
               b.quality_flag AS quality_flag, b.notes AS notes,
               sup.id AS supplier_id, sup.name AS supplier_name
        """,
        {"id": batch_id},
        path=path,
        conn=conn,
    )
    return rows[0] if rows else None


def sku_weekly(sku_id: str, path: Path | str | None = None, conn=None) -> list[dict]:
    rows, _ = execute(
        """
        MATCH (o:Order)-[c:CONTAINS]->(s:SKU {id: $sku_id})
        RETURN o.week AS week,
               count(o) AS orders,
               sum(CASE WHEN o.status = 'refunded' THEN 1 ELSE 0 END) AS refunds,
               collect(DISTINCT c.batch_id) AS batches
        ORDER BY week
        """,
        {"sku_id": sku_id},
        path=path,
        conn=conn,
    )
    return rows


def sku_batch_mix(sku_id: str, path: Path | str | None = None, conn=None) -> list[dict]:
    rows, _ = execute(
        """
        MATCH (o:Order)-[c:CONTAINS]->(s:SKU {id: $sku_id})
        RETURN c.batch_id AS batch_id,
               count(o) AS orders,
               sum(CASE WHEN o.status = 'refunded' THEN 1 ELSE 0 END) AS refunds
        ORDER BY refunds DESC, orders DESC
        """,
        {"sku_id": sku_id},
        path=path,
        conn=conn,
    )
    return rows


def recent_refund_paths(sku_id: str, since: str = RECENT_SINCE, path: Path | str | None = None, conn=None) -> list[dict]:
    """SKU → recent refunded (and open-ticket) orders → tickets → batch → supplier → warehouse."""
    rows, _ = execute(
        """
        MATCH (o:Order)-[c:CONTAINS]->(s:SKU {id: $sku_id})
        WHERE o.placed_at >= $since AND (o.status = 'refunded' OR exists { MATCH (:Ticket)-[:FILED_ON]->(o) })
        OPTIONAL MATCH (t:Ticket)-[:FILED_ON]->(o)
        OPTIONAL MATCH (t)-[:ABOUT]->(s)
        OPTIONAL MATCH (t)-[:LINKED_TO_BATCH]->(b:Batch)
        OPTIONAL MATCH (b)-[:PRODUCED_BY]->(sup:Supplier)
        OPTIONAL MATCH (o)-[:FULFILLED_FROM]->(w:Warehouse)
        OPTIONAL MATCH (t)-[:GOVERNED_BY]->(p:Policy)
        RETURN o.id AS order_id, o.placed_at AS placed_at, o.week AS week,
               o.status AS order_status, c.batch_id AS line_batch_id,
               t.id AS ticket_id, t.reason AS reason, t.summary AS summary,
               t.status AS ticket_status, t.category AS ticket_category,
               coalesce(b.id, c.batch_id) AS batch_id,
               b.quality_flag AS quality_flag, b.notes AS batch_notes,
               b.produced_on AS produced_on,
               sup.id AS supplier_id, sup.name AS supplier_name,
               w.id AS warehouse_id, w.name AS warehouse_name,
               p.id AS policy_id, p.title AS policy_title, p.title_zh AS policy_title_zh
        ORDER BY o.placed_at, t.id
        """,
        {"sku_id": sku_id, "since": since},
        path=path,
        conn=conn,
    )
    return rows


def cohort_counts(sku_id: str, path: Path | str | None = None, conn=None) -> dict[str, Any]:
    """Compare the early (pre-spike) window with the recent window for one SKU."""
    rows, _ = execute(
        """
        MATCH (o:Order)-[c:CONTAINS]->(s:SKU {id: $sku_id})
        WITH o, c,
             CASE
               WHEN o.placed_at < $cut THEN 'early'
               ELSE 'recent'
             END AS window
        RETURN window,
               count(o) AS orders,
               sum(CASE WHEN o.status = 'refunded' THEN 1 ELSE 0 END) AS refunds
        """,
        {"sku_id": sku_id, "cut": EARLY_UNTIL},
        path=path,
        conn=conn,
    )
    out = {
        "early": {"orders": 0, "refunds": 0},
        "recent": {"orders": 0, "refunds": 0},
        "cut": EARLY_UNTIL,
    }
    for row in rows:
        out[row["window"]] = {"orders": row["orders"], "refunds": row["refunds"]}
    return out


def other_skus_in_batch(batch_id: str, exclude_sku: Optional[str] = None, path: Path | str | None = None, conn=None) -> list[dict]:
    rows, _ = execute(
        """
        MATCH (b:Batch {id: $batch_id})-[:INCLUDES]->(s:SKU)
        WHERE $exclude_sku IS NULL OR s.id <> $exclude_sku
        OPTIONAL MATCH (o:Order)-[c:CONTAINS {batch_id: $batch_id}]->(s)
        WITH s, count(o) AS orders,
             sum(CASE WHEN o.status = 'refunded' THEN 1 ELSE 0 END) AS refunds
        OPTIONAL MATCH (t:Ticket {batch_id: $batch_id})-[:ABOUT]->(s)
        RETURN s.id AS id, s.name AS name, s.name_zh AS name_zh,
               orders, refunds, count(DISTINCT t) AS tickets
        ORDER BY refunds DESC, name
        """,
        {"batch_id": batch_id, "exclude_sku": exclude_sku},
        path=path,
        conn=conn,
    )
    return rows


def included_skus(batch_id: str, path: Path | str | None = None, conn=None) -> list[dict]:
    rows, _ = execute(
        """
        MATCH (b:Batch {id: $batch_id})-[:INCLUDES]->(s:SKU)
        RETURN s.id AS id, s.name AS name, s.name_zh AS name_zh
        ORDER BY s.name
        """,
        {"batch_id": batch_id},
        path=path,
        conn=conn,
    )
    return rows


def warehouse_breakdown(
    sku_id: Optional[str] = None,
    batch_id: Optional[str] = None,
    since: str = RECENT_SINCE,
    path: Path | str | None = None,
    conn=None,
) -> list[dict]:
    rows, _ = execute(
        """
        MATCH (o:Order)-[c:CONTAINS]->(s:SKU)
        MATCH (o)-[:FULFILLED_FROM]->(w:Warehouse)
        WHERE o.placed_at >= $since
          AND ($sku_id IS NULL OR s.id = $sku_id)
          AND ($batch_id IS NULL OR c.batch_id = $batch_id)
        RETURN w.id AS warehouse_id, w.name AS warehouse_name, w.city AS city,
               count(o) AS orders,
               sum(CASE WHEN o.status = 'refunded' THEN 1 ELSE 0 END) AS refunds
        ORDER BY refunds DESC, orders DESC
        """,
        {"sku_id": sku_id, "batch_id": batch_id, "since": since},
        path=path,
        conn=conn,
    )
    return rows


def tickets_for(
    sku_id: Optional[str] = None,
    batch_id: Optional[str] = None,
    limit: int = 20,
    path: Path | str | None = None,
    conn=None,
) -> list[dict]:
    rows, _ = execute(
        """
        MATCH (t:Ticket)
        WHERE ($sku_id IS NULL OR t.sku_id = $sku_id)
          AND ($batch_id IS NULL OR t.batch_id = $batch_id)
        OPTIONAL MATCH (t)-[:ABOUT]->(s:SKU)
        OPTIONAL MATCH (t)-[:FILED_ON]->(o:Order)
        OPTIONAL MATCH (t)-[:LINKED_TO_BATCH]->(b:Batch)
        RETURN t.id AS id, t.opened_at AS opened_at, t.reason AS reason,
               t.category AS category, t.severity AS severity,
               t.status AS status, t.summary AS summary,
               s.id AS sku_id, s.name AS sku_name, s.name_zh AS sku_name_zh,
               o.id AS order_id, b.id AS batch_id, b.quality_flag AS quality_flag
        ORDER BY t.opened_at DESC
        LIMIT $limit
        """,
        {"sku_id": sku_id, "batch_id": batch_id, "limit": limit},
        path=path,
        conn=conn,
    )
    return rows


def policies(path: Path | str | None = None, conn=None) -> list[dict]:
    rows, _ = execute(
        """
        MATCH (p:Policy)
        OPTIONAL MATCH (t:Ticket)-[:GOVERNED_BY]->(p)
        RETURN p.id AS id, p.title AS title, p.title_zh AS title_zh,
               p.effective_on AS effective_on, p.body AS body, p.body_zh AS body_zh,
               count(t) AS tickets
        ORDER BY p.id
        """,
        path=path,
        conn=conn,
    )
    return rows


def supplier_overview(supplier_id: Optional[str] = None, path: Path | str | None = None, conn=None) -> list[dict]:
    rows, _ = execute(
        """
        MATCH (sup:Supplier)
        WHERE $supplier_id IS NULL OR sup.id = $supplier_id
        OPTIONAL MATCH (s:SKU)-[:SUPPLIED_BY]->(sup)
        OPTIONAL MATCH (b:Batch)-[:PRODUCED_BY]->(sup)
        RETURN sup.id AS id, sup.name AS name, sup.city AS city,
               sup.country AS country, sup.category AS category,
               collect(DISTINCT s.name) AS skus,
               collect(DISTINCT {id: b.id, quality_flag: b.quality_flag, produced_on: b.produced_on}) AS batches
        ORDER BY sup.name
        """,
        {"supplier_id": supplier_id},
        path=path,
        conn=conn,
    )
    return rows


def _add_node(nodes: dict, nid, ntype: str, label: str, **props):
    if not nid:
        return
    if nid not in nodes:
        nodes[nid] = {
            "id": nid,
            "type": ntype,
            "label": label,
            "props": {k: v for k, v in props.items() if v is not None},
        }
    else:
        nodes[nid]["props"].update({k: v for k, v in props.items() if v is not None})


def _add_edge(edges: list, seen: set, src, dst, typ: str):
    if not src or not dst:
        return
    key = (src, dst, typ)
    if key in seen:
        return
    seen.add(key)
    edges.append({"source": src, "target": dst, "type": typ})


def neighborhood(
    sku_id: Optional[str] = None,
    batch_id: Optional[str] = None,
    limit_orders: int = 14,
    path: Path | str | None = None,
    conn=None,
) -> dict[str, Any]:
    """A compact node/edge payload for the UI visualization."""
    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    seen: set = set()

    sku = find_sku(sku_id, path=path, conn=conn) if sku_id else None
    if sku:
        _add_node(nodes, sku["id"], "SKU", sku["name"], name_zh=sku.get("name_zh"), color=sku.get("color"))
        _add_node(nodes, sku.get("supplier_id"), "Supplier", sku.get("supplier_name") or "")
        _add_edge(edges, seen, sku["id"], sku.get("supplier_id"), "SUPPLIED_BY")

    batch = find_batch(batch_id, path=path, conn=conn) if batch_id else None
    if not batch and sku_id:
        mix = sku_batch_mix(sku_id, path=path, conn=conn)
        # Prefer the batch with the most refunds.
        if mix:
            batch = find_batch(mix[0]["batch_id"], path=path, conn=conn)
            batch_id = mix[0]["batch_id"]
    if batch:
        _add_node(
            nodes,
            batch["id"],
            "Batch",
            batch["id"],
            quality_flag=batch.get("quality_flag"),
            notes=batch.get("notes"),
            produced_on=batch.get("produced_on"),
        )
        _add_node(nodes, batch.get("supplier_id"), "Supplier", batch.get("supplier_name") or "")
        _add_edge(edges, seen, batch["id"], batch.get("supplier_id"), "PRODUCED_BY")
        if sku_id:
            _add_edge(edges, seen, batch["id"], sku_id, "INCLUDES")
        for sib in other_skus_in_batch(batch["id"], exclude_sku=sku_id, path=path, conn=conn):
            _add_node(nodes, sib["id"], "SKU", sib["name"], name_zh=sib.get("name_zh"), refunds=sib.get("refunds"))
            _add_edge(edges, seen, batch["id"], sib["id"], "INCLUDES")

    if sku_id:
        rows, _ = execute(
            """
            MATCH (o:Order)-[c:CONTAINS]->(s:SKU {id: $sku_id})
            WHERE ($batch_id IS NULL OR c.batch_id = $batch_id)
              AND (o.status = 'refunded' OR o.placed_at >= $since)
            OPTIONAL MATCH (o)-[:FULFILLED_FROM]->(w:Warehouse)
            OPTIONAL MATCH (t:Ticket)-[:FILED_ON]->(o)
            OPTIONAL MATCH (t)-[:GOVERNED_BY]->(p:Policy)
            RETURN o.id AS order_id, o.status AS order_status, o.placed_at AS placed_at,
                   c.batch_id AS line_batch_id,
                   w.id AS warehouse_id, w.name AS warehouse_name,
                   t.id AS ticket_id, t.reason AS reason, t.summary AS summary,
                   p.id AS policy_id, p.title AS policy_title, p.title_zh AS policy_title_zh
            ORDER BY o.placed_at DESC
            LIMIT $limit_orders
            """,
            {
                "sku_id": sku_id,
                "batch_id": batch_id,
                "since": RECENT_SINCE,
                "limit_orders": limit_orders,
            },
            path=path,
            conn=conn,
        )
        for row in rows:
            _add_node(
                nodes,
                row["order_id"],
                "Order",
                row["order_id"],
                status=row.get("order_status"),
                placed_at=row.get("placed_at"),
            )
            _add_edge(edges, seen, row["order_id"], sku_id, "CONTAINS")
            if row.get("line_batch_id"):
                _add_edge(edges, seen, row["order_id"], row["line_batch_id"], "FROM_BATCH")
            _add_node(nodes, row.get("warehouse_id"), "Warehouse", row.get("warehouse_name") or "")
            _add_edge(edges, seen, row["order_id"], row.get("warehouse_id"), "FULFILLED_FROM")
            if row.get("ticket_id"):
                _add_node(
                    nodes,
                    row["ticket_id"],
                    "Ticket",
                    row["ticket_id"],
                    reason=row.get("reason"),
                    summary=row.get("summary"),
                )
                _add_edge(edges, seen, row["ticket_id"], row["order_id"], "FILED_ON")
                if sku_id:
                    _add_edge(edges, seen, row["ticket_id"], sku_id, "ABOUT")
                if batch_id or row.get("line_batch_id"):
                    _add_edge(edges, seen, row["ticket_id"], batch_id or row.get("line_batch_id"), "LINKED_TO_BATCH")
            if row.get("policy_id"):
                _add_node(nodes, row["policy_id"], "Policy", row.get("policy_title") or row["policy_id"])
                if row.get("ticket_id"):
                    _add_edge(edges, seen, row["ticket_id"], row["policy_id"], "GOVERNED_BY")

    return {
        "nodes": list(nodes.values()),
        "edges": edges,
        "focus": {"sku_id": sku_id, "batch_id": batch_id},
    }
