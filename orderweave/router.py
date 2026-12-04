"""Deterministic question routing from keywords and session context."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

SKU_ALIASES: dict[str, list[str]] = {
    "SKU-KETTLE-BLUE": [
        "blue kettle",
        "the kettle",
        "the blue kettle",
        "蓝色水壶",
        "蓝水壶",
        "水壶",
        "sku-kettle-blue",
    ],
    "SKU-FLASK-SLATE": [
        "slate tea flask",
        "slate flask",
        "tea flask",
        "岩灰茶瓶",
        "茶瓶",
        "sku-flask-slate",
    ],
    "SKU-TEAPOT-AMBER": ["amber teapot", "琥珀茶壶", "sku-teapot-amber"],
    "SKU-MUG-NAVY": ["navy enamel mug", "navy mug", "海军搪瓷杯", "搪瓷杯", "sku-mug-navy"],
    "SKU-TRIVET-IRON": ["cast iron trivet", "trivet", "铸铁壶垫", "sku-trivet-iron"],
    "SKU-BOTTLE-GLASS": ["glass infuser bottle", "infuser bottle", "玻璃滤茶瓶", "sku-bottle-glass"],
    "SKU-TRAY-BAMBOO": ["bamboo tea tray", "bamboo tray", "竹茶盘", "sku-tray-bamboo"],
    "SKU-TOWEL-COTTON": ["cotton tea towel", "tea towel", "棉茶巾", "sku-towel-cotton"],
    "SKU-WHISK-MATCHA": ["matcha whisk set", "matcha whisk", "抹茶刷套装", "抹茶刷", "sku-whisk-matcha"],
}

# Longer aliases first so "blue kettle" wins over a short token.
_ALIAS_FLAT: list[tuple[str, str]] = []
for _sku_id, names in SKU_ALIASES.items():
    for name in names:
        _ALIAS_FLAT.append((name.lower(), _sku_id))
_ALIAS_FLAT.sort(key=lambda kv: len(kv[0]), reverse=True)

BATCH_RE = re.compile(r"\bB-2026-[0-9A-Z-]+\b", re.IGNORECASE)

WAREHOUSE_ALIASES = {
    "WH-SHA": ["shanghai", "上海", "wh-sha", "sha"],
    "WH-RTM": ["rotterdam", "鹿特丹", "wh-rtm", "rtm"],
}

SUPPLIER_ALIASES = {
    "SUP-HARBOR": ["harbor metals", "harbor", "港湾", "sup-harbor"],
    "SUP-LINNEA": ["linnea", "sup-linnea"],
    "SUP-ARITA": ["arita", "arita glassworks", "sup-arita"],
}

ZH_RE = re.compile(r"[\u4e00-\u9fff]")


def has_chinese(text: str) -> bool:
    return bool(ZH_RE.search(text or ""))


def language_of(text: str) -> str:
    return "zh" if has_chinese(text) else "en"


def _contains(haystack: str, needles: list[str]) -> bool:
    return any(n in haystack for n in needles)


@dataclass
class Route:
    intent: str
    language: str
    sku_id: Optional[str] = None
    batch_id: Optional[str] = None
    warehouse_id: Optional[str] = None
    supplier_id: Optional[str] = None
    used_context: list[str] = field(default_factory=list)
    question: str = ""


def extract_sku(text: str) -> Optional[str]:
    low = text.lower()
    for alias, sku_id in _ALIAS_FLAT:
        if alias in low:
            return sku_id
    return None


def extract_batch(text: str) -> Optional[str]:
    m = BATCH_RE.search(text)
    if m:
        return m.group(0).upper()
    return None


def extract_warehouse(text: str) -> Optional[str]:
    low = text.lower()
    for wid, names in WAREHOUSE_ALIASES.items():
        if any(n in low for n in names):
            return wid
    return None


def extract_supplier(text: str) -> Optional[str]:
    low = text.lower()
    for sid, names in SUPPLIER_ALIASES.items():
        if any(n in low for n in names):
            return sid
    return None


def route(question: str, context: Optional[dict] = None) -> Route:
    q = (question or "").strip()
    low = q.lower()
    ctx = context or {}
    r = Route(intent="help", language=language_of(q), question=q)

    r.sku_id = extract_sku(q)
    r.batch_id = extract_batch(q)
    r.warehouse_id = extract_warehouse(q)
    r.supplier_id = extract_supplier(q)

    if not r.sku_id and ctx.get("sku_id"):
        r.sku_id = ctx["sku_id"]
        r.used_context.append("sku_id")
    if not r.batch_id and ctx.get("batch_id"):
        # Only inherit batch when the question refers back to it, or is a follow-up.
        if _contains(low, ["batch", "该批次", "这个批次", "同一批次", "那一批", "同一批", "that batch", "this batch", "the batch", "same batch", "affected", "受影响", "其他 sku", "other sku"]):
            r.batch_id = ctx["batch_id"]
            r.used_context.append("batch_id")
        elif not r.sku_id and not extract_sku(q):
            # keep available for later but don't force intent
            pass

    refundish = _contains(low, ["refund", "退款", "退货", "return rate", "退货率"])
    whyish = _contains(low, ["why", "为什么", "为何", "cause", "原因", "spike", "变多", "增加", "increased", "rising", "blast", "影响半径"])
    policyish = _contains(low, ["policy", "政策", "规则"])
    ticketish = _contains(low, ["ticket", "工单", "rust", "leak", "锈", "漏", "涂层", "coating", "quality defect", "质量"])
    warehouseish = _contains(low, ["warehouse", "仓库", "fulfillment", "履约", "哪个仓"])
    batchish = _contains(low, ["batch", "批次", "lot"]) or bool(r.batch_id) or _contains(low, ["other sku", "其他 sku", "其他sku", "受影响", "affected", "same supplier"])
    supplierish = _contains(low, ["supplier", "供应商", "vendor"])
    statsish = _contains(low, ["stats", "how many", "多少", "概览", "overview", "health", "graph"])

    # Flagship path: a refund "why / spike" question, optionally with a SKU.
    if refundish and (whyish or r.sku_id or ticketish):
        r.intent = "refund_spike"
        if not r.sku_id and ctx.get("sku_id"):
            r.sku_id = ctx["sku_id"]
            r.used_context.append("sku_id")
        return r

    if policyish:
        r.intent = "policy"
        return r

    if warehouseish and (r.sku_id or r.batch_id or refundish or ctx.get("sku_id") or ctx.get("batch_id")):
        r.intent = "warehouse_impact"
        if not r.batch_id and ctx.get("batch_id"):
            r.batch_id = ctx["batch_id"]
            r.used_context.append("batch_id")
        if not r.sku_id and ctx.get("sku_id"):
            r.sku_id = ctx["sku_id"]
            r.used_context.append("sku_id")
        return r

    if batchish and not supplierish:
        r.intent = "batch_impact"
        if not r.batch_id and ctx.get("batch_id"):
            r.batch_id = ctx["batch_id"]
            r.used_context.append("batch_id")
        if not r.sku_id and ctx.get("sku_id"):
            r.sku_id = ctx["sku_id"]
            r.used_context.append("sku_id")
        return r

    if supplierish:
        r.intent = "supplier"
        return r

    if ticketish:
        r.intent = "tickets"
        return r

    if r.sku_id:
        r.intent = "sku_overview"
        return r

    if statsish:
        r.intent = "stats"
        return r

    # Bare follow-up like "and the warehouse?" after the flagship answer.
    if warehouseish and ctx.get("sku_id"):
        r.intent = "warehouse_impact"
        r.sku_id = ctx["sku_id"]
        r.batch_id = r.batch_id or ctx.get("batch_id")
        r.used_context.append("sku_id")
        return r

    return r
