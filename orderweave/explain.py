"""Build structured facts and a deterministic plain-language answer from graph rows."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any, Optional

from . import queries
from .router import Route, route
from .store import close_thread_connections, thread_connection


def _rate(refunds: int, orders: int) -> float:
    if not orders:
        return 0.0
    return round(100.0 * refunds / orders, 1)


def _reason_counts(rows: list[dict]) -> list[dict]:
    c: Counter[str] = Counter()
    for row in rows:
        reason = row.get("reason")
        if reason:
            c[reason] += 1
    return [{"reason": k, "count": v} for k, v in c.most_common()]


def _unique(rows: list[dict], key: str) -> list[Any]:
    seen = []
    for row in rows:
        val = row.get(key)
        if val is not None and val not in seen:
            seen.append(val)
    return seen


def _paths_from_refund_rows(sku: dict, rows: list[dict], siblings: list[dict]) -> list[list[str]]:
    paths = []
    for row in rows:
        path = [sku["id"]]
        if row.get("order_id"):
            path.append(row["order_id"])
        if row.get("ticket_id"):
            path.append(row["ticket_id"])
        if row.get("batch_id"):
            path.append(row["batch_id"])
        if row.get("supplier_id"):
            path.append(row["supplier_id"])
        if path not in paths:
            paths.append(path)
        if len(paths) >= 8:
            break
    if siblings:
        batch = next((row.get("batch_id") for row in rows if row.get("batch_id")), None)
        if batch:
            paths.append([sku["id"], batch, siblings[0]["id"]])
    return paths


def explain_refund_spike(sku_id: str, *, path: Path | str | None = None, conn=None, language: str = "en") -> dict[str, Any]:
    sku = queries.find_sku(sku_id, path=path, conn=conn)
    if not sku:
        return {"ok": False, "error": f"SKU not found: {sku_id}"}

    weekly = queries.sku_weekly(sku_id, path=path, conn=conn)
    mix = queries.sku_batch_mix(sku_id, path=path, conn=conn)
    cohort = queries.cohort_counts(sku_id, path=path, conn=conn)
    rows = queries.recent_refund_paths(sku_id, path=path, conn=conn)

    # Dominant recent batch: highest refunds in the mix, preferring a defective flag.
    batch_id = None
    if mix:
        batch_id = mix[0]["batch_id"]
    # Prefer a coating-defect batch if present in recent refund rows.
    flagged = [r.get("batch_id") for r in rows if r.get("quality_flag") and r.get("quality_flag") != "ok"]
    if flagged:
        batch_id = flagged[0]

    batch = queries.find_batch(batch_id, path=path, conn=conn) if batch_id else None
    siblings = queries.other_skus_in_batch(batch_id, exclude_sku=sku_id, path=path, conn=conn) if batch_id else []
    warehouses = queries.warehouse_breakdown(sku_id=sku_id, batch_id=batch_id, path=path, conn=conn)
    tickets = queries.tickets_for(sku_id=sku_id, batch_id=batch_id, path=path, conn=conn)
    policy = None
    for row in rows:
        if row.get("policy_id"):
            policy = {
                "id": row["policy_id"],
                "title": row.get("policy_title"),
                "title_zh": row.get("policy_title_zh"),
            }
            break

    early = cohort["early"]
    recent = cohort["recent"]
    early_rate = _rate(early["refunds"], early["orders"])
    recent_rate = _rate(recent["refunds"], recent["orders"])

    reasons = _reason_counts(rows)
    reason_names = [r["reason"] for r in reasons]
    supplier_name = (batch or {}).get("supplier_name") or sku.get("supplier_name")
    supplier_id = (batch or {}).get("supplier_id") or sku.get("supplier_id")
    quality_flag = (batch or {}).get("quality_flag")
    notes = (batch or {}).get("notes")
    produced_on = (batch or {}).get("produced_on")
    top_wh = warehouses[0] if warehouses else None
    sibling = siblings[0] if siblings else None

    sku_label = sku["name_zh"] if language == "zh" and sku.get("name_zh") else sku["name"]
    sibling_label = None
    if sibling:
        sibling_label = sibling["name_zh"] if language == "zh" and sibling.get("name_zh") else sibling["name"]

    if language == "zh":
        reason_zh = {"rust": "锈蚀", "leak": "渗漏", "quality": "涂层/品质", "damage": "运输损伤"}
        reason_text = "、".join(reason_zh.get(r, r) for r in reason_names) or "品质问题"
        answer = (
            f"{sku_label}（{sku['id']}）的退款在 {cohort['cut']} 之后明显上升："
            f"此前 {early['orders']} 笔订单中有 {early['refunds']} 笔退款（{early_rate}%），"
            f"近窗 {recent['orders']} 笔订单中有 {recent['refunds']} 笔退款（{recent_rate}%）。"
            f"图遍历显示，近窗退款集中在供应商{supplier_name}的批次 {batch_id}"
            + (f"（质检标记：{quality_flag}，生产于 {produced_on}）" if quality_flag else "")
            + f"。相关工单主要是{reason_text}。"
        )
        if notes:
            punct = "" if str(notes).endswith(("。", ".", "！", "!", "？", "?")) else "。"
            answer += f"批次说明：{notes}{punct}"
        if sibling_label:
            answer += (
                f"同一批次还包含{sibling_label}（{sibling['id']}），"
                f"该 SKU 在此批次已有 {sibling.get('refunds', 0)} 笔退款、{sibling.get('tickets', 0)} 张工单。"
            )
        if top_wh:
            answer += (
                f"履约仓库方面，{top_wh['warehouse_name']} 的相关退款最多"
                f"（{top_wh['refunds']} / {top_wh['orders']}）。"
            )
        if policy:
            title = policy.get("title_zh") or policy.get("title")
            answer += f"处理依据是《{title}》。"
    else:
        reason_text = ", ".join(reason_names) or "quality defects"
        answer = (
            f"Refunds for {sku_label} ({sku['id']}) rose after {cohort['cut']}: "
            f"{early['refunds']} refund(s) in {early['orders']} earlier orders ({early_rate}%), "
            f"versus {recent['refunds']} refund(s) in {recent['orders']} recent orders ({recent_rate}%). "
            f"Graph traversal ties the recent refunds to supplier {supplier_name} batch {batch_id}"
            + (f" (quality flag: {quality_flag}, produced {produced_on})" if quality_flag else "")
            + f". Related tickets are mostly about {reason_text}."
        )
        if notes:
            answer += f" Batch notes: {notes}"
        if sibling_label:
            answer += (
                f" The same batch also packed {sibling_label} ({sibling['id']}), "
                f"which already has {sibling.get('refunds', 0)} refund(s) and "
                f"{sibling.get('tickets', 0)} ticket(s) from this lot."
            )
        if top_wh:
            answer += (
                f" {top_wh['warehouse_name']} fulfilled the most of these refunds "
                f"({top_wh['refunds']} / {top_wh['orders']})."
            )
        if policy:
            answer += f" Refunds are governed by “{policy.get('title')}”."

    graph = queries.neighborhood(sku_id=sku_id, batch_id=batch_id, path=path, conn=conn)

    facts = {
        "sku": sku,
        "batch": batch,
        "supplier": {"id": supplier_id, "name": supplier_name},
        "other_affected_skus": siblings,
        "weekly": weekly,
        "batch_mix": mix,
        "cohort": cohort,
        "reasons": reasons,
        "warehouses": warehouses,
        "tickets": tickets[:12],
        "policy": policy,
        "early_rate": early_rate,
        "recent_rate": recent_rate,
    }
    return {
        "ok": True,
        "intent": "refund_spike",
        "answer": answer,
        "facts": facts,
        "nodes": graph["nodes"],
        "edges": graph["edges"],
        "paths": _paths_from_refund_rows(sku, rows, siblings),
        "context": {
            "sku_id": sku_id,
            "sku_name": sku["name"],
            "batch_id": batch_id,
            "supplier_id": supplier_id,
        },
    }


def explain_batch(batch_id: Optional[str], sku_id: Optional[str] = None, *, path=None, conn=None, language="en") -> dict[str, Any]:
    if not batch_id:
        msg = "没有指定批次。请提到批次编号，或先问一个 SKU 的退款问题。" if language == "zh" else "No batch was specified. Name a batch id, or ask about a SKU's refunds first."
        return {"ok": False, "error": msg, "answer": msg, "facts": {}, "nodes": [], "edges": [], "paths": [], "context": {}}
    batch = queries.find_batch(batch_id, path=path, conn=conn)
    if not batch:
        msg = f"未找到批次 {batch_id}。" if language == "zh" else f"Batch {batch_id} was not found."
        return {"ok": False, "error": msg, "answer": msg, "facts": {}, "nodes": [], "edges": [], "paths": [], "context": {}}
    skus = queries.other_skus_in_batch(batch_id, exclude_sku=None, path=path, conn=conn)
    warehouses = queries.warehouse_breakdown(batch_id=batch_id, path=path, conn=conn)
    tickets = queries.tickets_for(batch_id=batch_id, path=path, conn=conn)
    names = []
    for s in skus:
        label = s["name_zh"] if language == "zh" and s.get("name_zh") else s["name"]
        names.append(f"{label} ({s['id']}, {s.get('refunds', 0)} refunds)")
    if language == "zh":
        answer = (
            f"批次 {batch['id']} 由 {batch['supplier_name']} 于 {batch['produced_on']} 生产，"
            f"质检标记为 {batch['quality_flag']}。包含 SKU：{'；'.join(names)}。"
        )
        if batch.get("notes"):
            answer += f"说明：{batch['notes']}"
    else:
        answer = (
            f"Batch {batch['id']} was produced by {batch['supplier_name']} on {batch['produced_on']} "
            f"with quality flag “{batch['quality_flag']}”. It includes: {'; '.join(names)}."
        )
        if batch.get("notes"):
            answer += f" Notes: {batch['notes']}"
    graph = queries.neighborhood(sku_id=sku_id or (skus[0]["id"] if skus else None), batch_id=batch_id, path=path, conn=conn)
    paths = [[batch["id"], s["id"]] for s in skus]
    return {
        "ok": True,
        "intent": "batch_impact",
        "answer": answer,
        "facts": {"batch": batch, "skus": skus, "warehouses": warehouses, "tickets": tickets[:12]},
        "nodes": graph["nodes"],
        "edges": graph["edges"],
        "paths": paths,
        "context": {
            "sku_id": sku_id or (skus[0]["id"] if skus else None),
            "batch_id": batch_id,
            "supplier_id": batch.get("supplier_id"),
        },
    }


def explain_warehouse(sku_id, batch_id, *, path=None, conn=None, language="en") -> dict[str, Any]:
    rows = queries.warehouse_breakdown(sku_id=sku_id, batch_id=batch_id, path=path, conn=conn)
    if not rows:
        msg = "没有匹配的仓库退款记录。" if language == "zh" else "No matching warehouse refund rows."
        return {"ok": True, "intent": "warehouse_impact", "answer": msg, "facts": {"warehouses": []}, "nodes": [], "edges": [], "paths": [], "context": {"sku_id": sku_id, "batch_id": batch_id}}
    bits = []
    for r in rows:
        bits.append(f"{r['warehouse_name']} ({r['city']}): {r['refunds']} refunds / {r['orders']} orders")
    scope = []
    if sku_id:
        scope.append(sku_id)
    if batch_id:
        scope.append(batch_id)
    scope_txt = " / ".join(scope) if scope else "recent orders"
    if language == "zh":
        answer = f"针对 {scope_txt} 的近窗履约分布：" + "；".join(bits) + "。"
        answer += f"退款最多的是 {rows[0]['warehouse_name']}。"
    else:
        answer = f"Recent fulfillment for {scope_txt}: " + "; ".join(bits) + f". Most refunds went through {rows[0]['warehouse_name']}."
    graph = queries.neighborhood(sku_id=sku_id, batch_id=batch_id, path=path, conn=conn)
    return {
        "ok": True,
        "intent": "warehouse_impact",
        "answer": answer,
        "facts": {"warehouses": rows},
        "nodes": graph["nodes"],
        "edges": graph["edges"],
        "paths": [[sku_id or batch_id or "", r["warehouse_id"]] for r in rows],
        "context": {"sku_id": sku_id, "batch_id": batch_id},
    }


def explain_policy(*, path=None, conn=None, language="en") -> dict[str, Any]:
    rows = queries.policies(path=path, conn=conn)
    if language == "zh":
        parts = []
        for p in rows:
            parts.append(f"《{p.get('title_zh') or p['title']}》（{p['id']}，已关联 {p['tickets']} 张工单）：{p.get('body_zh') or p['body']}")
        answer = "目录中的政策如下。" + "".join(parts)
    else:
        parts = []
        for p in rows:
            parts.append(f"{p['title']} ({p['id']}, cited by {p['tickets']} tickets): {p['body']}")
        answer = "Catalog policies: " + " ".join(parts)
    nodes = [{"id": p["id"], "type": "Policy", "label": p["title"], "props": {"tickets": p["tickets"]}} for p in rows]
    return {
        "ok": True,
        "intent": "policy",
        "answer": answer,
        "facts": {"policies": rows},
        "nodes": nodes,
        "edges": [],
        "paths": [[p["id"]] for p in rows],
        "context": {},
    }


def explain_tickets(sku_id=None, batch_id=None, *, path=None, conn=None, language="en") -> dict[str, Any]:
    rows = queries.tickets_for(sku_id=sku_id, batch_id=batch_id, path=path, conn=conn)
    if not rows:
        msg = "没有匹配的工单。" if language == "zh" else "No matching tickets."
        return {"ok": True, "intent": "tickets", "answer": msg, "facts": {"tickets": []}, "nodes": [], "edges": [], "paths": [], "context": {"sku_id": sku_id, "batch_id": batch_id}}
    reasons = _reason_counts(rows)
    if language == "zh":
        answer = f"共 {len(rows)} 张相关工单。原因分布：" + "、".join(f"{r['reason']} {r['count']}" for r in reasons) + "。"
        answer += "最近：" + "；".join(f"{t['id']} {t['reason']} — {t['summary']}" for t in rows[:5])
    else:
        answer = f"{len(rows)} related tickets. Reasons: " + ", ".join(f"{r['reason']} ×{r['count']}" for r in reasons) + ". "
        answer += "Latest: " + "; ".join(f"{t['id']} ({t['reason']}) — {t['summary']}" for t in rows[:5])
    graph = queries.neighborhood(sku_id=sku_id, batch_id=batch_id, path=path, conn=conn)
    return {
        "ok": True,
        "intent": "tickets",
        "answer": answer,
        "facts": {"tickets": rows, "reasons": reasons},
        "nodes": graph["nodes"],
        "edges": graph["edges"],
        "paths": [[t.get("sku_id") or "", t["id"], t.get("batch_id") or ""] for t in rows[:8]],
        "context": {"sku_id": sku_id or rows[0].get("sku_id"), "batch_id": batch_id or rows[0].get("batch_id")},
    }


def explain_supplier(supplier_id=None, *, path=None, conn=None, language="en") -> dict[str, Any]:
    rows = queries.supplier_overview(supplier_id, path=path, conn=conn)
    if language == "zh":
        parts = [f"{r['name']}（{r['id']}，{r['city']}）供应 {', '.join([s for s in r['skus'] if s])}，批次：{', '.join(b['id'] for b in r['batches'] if b and b.get('id'))}" for r in rows]
        answer = "供应商概览：" + "。".join(parts) + "。"
    else:
        parts = [f"{r['name']} ({r['id']}, {r['city']}) supplies {', '.join([s for s in r['skus'] if s])}; batches: {', '.join(b['id'] for b in r['batches'] if b and b.get('id'))}" for r in rows]
        answer = "Suppliers: " + ". ".join(parts) + "."
    return {
        "ok": True,
        "intent": "supplier",
        "answer": answer,
        "facts": {"suppliers": rows},
        "nodes": [{"id": r["id"], "type": "Supplier", "label": r["name"], "props": {"city": r["city"]}} for r in rows],
        "edges": [],
        "paths": [],
        "context": {"supplier_id": supplier_id or (rows[0]["id"] if rows else None)},
    }


def explain_sku(sku_id: str, *, path=None, conn=None, language="en") -> dict[str, Any]:
    sku = queries.find_sku(sku_id, path=path, conn=conn)
    if not sku:
        msg = f"未找到 SKU {sku_id}。" if language == "zh" else f"SKU {sku_id} was not found."
        return {"ok": False, "error": msg, "answer": msg, "facts": {}, "nodes": [], "edges": [], "paths": [], "context": {}}
    weekly = queries.sku_weekly(sku_id, path=path, conn=conn)
    mix = queries.sku_batch_mix(sku_id, path=path, conn=conn)
    label = sku["name_zh"] if language == "zh" and sku.get("name_zh") else sku["name"]
    total_orders = sum(w["orders"] for w in weekly)
    total_refunds = sum(w["refunds"] for w in weekly)
    if language == "zh":
        answer = (
            f"{label}（{sku['id']}）由 {sku.get('supplier_name')} 供应，目录价 {sku['price_cents'] / 100:.2f} 美元。"
            f"共 {total_orders} 笔订单、{total_refunds} 笔退款。批次分布："
            + "；".join(f"{m['batch_id']} {m['refunds']}/{m['orders']}" for m in mix)
            + "。"
        )
    else:
        answer = (
            f"{label} ({sku['id']}) is supplied by {sku.get('supplier_name')} at ${sku['price_cents'] / 100:.2f}. "
            f"{total_orders} orders, {total_refunds} refunds. By batch: "
            + "; ".join(f"{m['batch_id']} {m['refunds']}/{m['orders']}" for m in mix)
            + "."
        )
    graph = queries.neighborhood(sku_id=sku_id, path=path, conn=conn)
    ctx_batch = mix[0]["batch_id"] if mix else None
    return {
        "ok": True,
        "intent": "sku_overview",
        "answer": answer,
        "facts": {"sku": sku, "weekly": weekly, "batch_mix": mix},
        "nodes": graph["nodes"],
        "edges": graph["edges"],
        "paths": [[sku_id, m["batch_id"]] for m in mix],
        "context": {"sku_id": sku_id, "batch_id": ctx_batch, "supplier_id": sku.get("supplier_id")},
    }


def explain_stats(*, path=None, conn=None, language="en") -> dict[str, Any]:
    stats = queries.graph_stats(path=path, conn=conn)
    if language == "zh":
        answer = f"图中共有 {stats['nodes']} 个节点、{stats['relationships']} 条关系。标签：{stats['labels']}。"
    else:
        answer = f"The graph holds {stats['nodes']} nodes and {stats['relationships']} relationships. Labels: {stats['labels']}."
    return {
        "ok": True,
        "intent": "stats",
        "answer": answer,
        "facts": stats,
        "nodes": [],
        "edges": [],
        "paths": [],
        "context": {},
    }


def explain_help(language="en") -> dict[str, Any]:
    if language == "zh":
        answer = "可以问：为什么蓝色水壶最近退款变多？同一批次还影响了哪些 SKU？哪个仓库的退款最多？质量退款政策是什么？"
    else:
        answer = "Try: “Why have refunds for the blue kettle increased recently?”, “Which other SKUs share that batch?”, “Which warehouse has the most refunds?”, or “What does the quality refund policy say?”"
    return {
        "ok": True,
        "intent": "help",
        "answer": answer,
        "facts": {},
        "nodes": [],
        "edges": [],
        "paths": [],
        "context": {},
    }


def dispatch(rt: Route, *, path: Path | str | None = None, conn=None) -> dict[str, Any]:
    kw = dict(path=path, conn=conn, language=rt.language)
    if rt.intent == "refund_spike":
        if not rt.sku_id:
            # Default the flagship SKU only when the question is clearly about refunds without a name.
            # Safer: ask the user / return help-like guidance but still try Blue Kettle if "kettle" missed.
            payload = explain_help(rt.language)
            payload["answer"] = (
                "请指定一个 SKU，例如蓝色水壶。" if rt.language == "zh" else "Please name a SKU, for example the Blue Kettle."
            )
            return payload
        return explain_refund_spike(rt.sku_id, **kw)
    if rt.intent == "batch_impact":
        return explain_batch(rt.batch_id, rt.sku_id, **kw)
    if rt.intent == "warehouse_impact":
        return explain_warehouse(rt.sku_id, rt.batch_id, **kw)
    if rt.intent == "policy":
        return explain_policy(**kw)
    if rt.intent == "tickets":
        return explain_tickets(rt.sku_id, rt.batch_id, **kw)
    if rt.intent == "supplier":
        return explain_supplier(rt.supplier_id, **kw)
    if rt.intent == "sku_overview":
        return explain_sku(rt.sku_id, **kw)
    if rt.intent == "stats":
        return explain_stats(**kw)
    return explain_help(rt.language)


def ask(
    question: str,
    context: Optional[dict] = None,
    *,
    path: Path | str | None = None,
    rephrase: bool = False,
) -> dict[str, Any]:
    """Route a question, traverse the graph, and return a structured answer.

    The deterministic answer is always produced from Cypher rows. Optional
    MiniMax rephrasing is applied only when requested and a key is present.
    """
    rt = route(question, context)
    conn = thread_connection(path, read_only=True)
    payload = dispatch(rt, path=path, conn=conn)
    payload.setdefault("ok", True)
    payload["question"] = question
    payload["language"] = rt.language
    payload["intent"] = payload.get("intent") or rt.intent
    payload["route"] = {
        "intent": rt.intent,
        "sku_id": rt.sku_id,
        "batch_id": rt.batch_id,
        "warehouse_id": rt.warehouse_id,
        "supplier_id": rt.supplier_id,
        "used_context": rt.used_context,
    }
    payload["used_llm"] = False
    payload["answer_rephrased"] = None
    if rephrase:
        from .llm import maybe_rephrase

        rewritten = maybe_rephrase(question, payload.get("answer") or "", payload.get("facts") or {})
        if rewritten:
            payload["answer_rephrased"] = rewritten
            payload["used_llm"] = True
    return payload
