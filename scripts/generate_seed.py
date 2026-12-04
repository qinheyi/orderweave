#!/usr/bin/env python3
"""One-shot generator for data/seed.json. Checked in output is the source of truth."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

AS_OF = date(2026, 12, 3)


def iso_week(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def plus(d: date, days: int) -> str:
    return (d + timedelta(days=days)).isoformat()


suppliers = [
    {
        "id": "SUP-HARBOR",
        "name": "Harbor Metals Co.",
        "country": "China",
        "city": "Ningbo",
        "category": "metal drinkware",
    },
    {
        "id": "SUP-LINNEA",
        "name": "Linnea Home Goods",
        "country": "Portugal",
        "city": "Porto",
        "category": "home textiles and wood",
    },
    {
        "id": "SUP-ARITA",
        "name": "Arita Glassworks",
        "country": "Japan",
        "city": "Saga",
        "category": "glass drinkware",
    },
]

warehouses = [
    {
        "id": "WH-SHA",
        "name": "Shanghai Fulfillment Center",
        "city": "Shanghai",
        "country": "China",
        "code": "SHA",
    },
    {
        "id": "WH-RTM",
        "name": "Rotterdam Fulfillment Center",
        "city": "Rotterdam",
        "country": "Netherlands",
        "code": "RTM",
    },
]

skus = [
    {
        "id": "SKU-KETTLE-BLUE",
        "name": "Blue Kettle",
        "name_zh": "蓝色水壶",
        "color": "blue",
        "category": "kettles",
        "price_cents": 4900,
        "supplier_id": "SUP-HARBOR",
    },
    {
        "id": "SKU-FLASK-SLATE",
        "name": "Slate Tea Flask",
        "name_zh": "岩灰茶瓶",
        "color": "slate",
        "category": "flasks",
        "price_cents": 3200,
        "supplier_id": "SUP-HARBOR",
    },
    {
        "id": "SKU-TEAPOT-AMBER",
        "name": "Amber Teapot",
        "name_zh": "琥珀茶壶",
        "color": "amber",
        "category": "teapots",
        "price_cents": 5800,
        "supplier_id": "SUP-HARBOR",
    },
    {
        "id": "SKU-MUG-NAVY",
        "name": "Navy Enamel Mug",
        "name_zh": "海军搪瓷杯",
        "color": "navy",
        "category": "mugs",
        "price_cents": 1800,
        "supplier_id": "SUP-HARBOR",
    },
    {
        "id": "SKU-TRIVET-IRON",
        "name": "Cast Iron Trivet",
        "name_zh": "铸铁壶垫",
        "color": "iron",
        "category": "accessories",
        "price_cents": 1600,
        "supplier_id": "SUP-HARBOR",
    },
    {
        "id": "SKU-BOTTLE-GLASS",
        "name": "Glass Infuser Bottle",
        "name_zh": "玻璃滤茶瓶",
        "color": "clear",
        "category": "bottles",
        "price_cents": 2400,
        "supplier_id": "SUP-ARITA",
    },
    {
        "id": "SKU-TRAY-BAMBOO",
        "name": "Bamboo Tea Tray",
        "name_zh": "竹茶盘",
        "color": "bamboo",
        "category": "trays",
        "price_cents": 2200,
        "supplier_id": "SUP-LINNEA",
    },
    {
        "id": "SKU-TOWEL-COTTON",
        "name": "Cotton Tea Towel",
        "name_zh": "棉茶巾",
        "color": "ivory",
        "category": "textiles",
        "price_cents": 1200,
        "supplier_id": "SUP-LINNEA",
    },
    {
        "id": "SKU-WHISK-MATCHA",
        "name": "Matcha Whisk Set",
        "name_zh": "抹茶刷套装",
        "color": "natural",
        "category": "tea tools",
        "price_cents": 2600,
        "supplier_id": "SUP-LINNEA",
    },
]

batches = [
    {
        "id": "B-2026-09",
        "supplier_id": "SUP-HARBOR",
        "produced_on": "2026-09-12",
        "quality_flag": "ok",
        "notes": "Routine Harbor enamel run. No quality hold.",
        "sku_ids": ["SKU-KETTLE-BLUE", "SKU-TEAPOT-AMBER", "SKU-MUG-NAVY"],
    },
    {
        "id": "B-2026-10",
        "supplier_id": "SUP-HARBOR",
        "produced_on": "2026-10-08",
        "quality_flag": "ok",
        "notes": "October metalware run. Coating thickness within spec.",
        "sku_ids": ["SKU-KETTLE-BLUE", "SKU-FLASK-SLATE", "SKU-MUG-NAVY"],
    },
    {
        "id": "B-2026-11",
        "supplier_id": "SUP-HARBOR",
        "produced_on": "2026-11-04",
        "quality_flag": "coating_defect",
        "notes": (
            "Interior enamel coating underspec on this Harbor run. "
            "After first boil, units show rust bloom and pinhole leaks at the weld. "
            "Affects Blue Kettle and Slate Tea Flask packed from this batch."
        ),
        "sku_ids": ["SKU-KETTLE-BLUE", "SKU-FLASK-SLATE"],
    },
    {
        "id": "B-2026-10-IRON",
        "supplier_id": "SUP-HARBOR",
        "produced_on": "2026-10-20",
        "quality_flag": "ok",
        "notes": "Cast iron accessories. Unrelated to the enamel coating issue.",
        "sku_ids": ["SKU-TRIVET-IRON"],
    },
    {
        "id": "B-2026-11-GLASS",
        "supplier_id": "SUP-ARITA",
        "produced_on": "2026-11-02",
        "quality_flag": "ok",
        "notes": "Standard glassblowing lot from Arita.",
        "sku_ids": ["SKU-BOTTLE-GLASS"],
    },
    {
        "id": "B-2026-11-HOME",
        "supplier_id": "SUP-LINNEA",
        "produced_on": "2026-11-06",
        "quality_flag": "ok",
        "notes": "Home goods autumn shipment. No quality hold.",
        "sku_ids": ["SKU-TRAY-BAMBOO", "SKU-TOWEL-COTTON", "SKU-WHISK-MATCHA"],
    },
]

policies = [
    {
        "id": "POL-QUALITY-REFUND",
        "title": "30-Day Quality Defect Refund Policy",
        "title_zh": "质量缺陷 30 天退款政策",
        "effective_on": "2026-01-01",
        "body": (
            "If a product shows rust, leakage, or coating failure within 30 days of delivery, "
            "the customer receives a full refund and a prepaid return label. "
            "A replacement is offered from a later, cleared batch when stock allows. "
            "The policy does not cover accidental dents, misuse, or change of mind."
        ),
        "body_zh": (
            "若商品在签收后 30 天内出现锈蚀、渗漏或涂层脱落，顾客可获全额退款并使用预付退货标签。 "
            "若有已放行的后续批次库存，可安排换货。意外磕碰、使用不当或无理由退货不适用本政策。"
        ),
    },
    {
        "id": "POL-CHANGE-MIND",
        "title": "14-Day Change-of-Mind Return",
        "title_zh": "14 天无理由退货",
        "effective_on": "2026-01-01",
        "body": (
            "Unused items in original packaging may be returned within 14 days of delivery "
            "for a refund of the merchandise price. Return shipping is paid by the customer."
        ),
        "body_zh": "未拆封且不影响二次销售的商品，可在签收后 14 天内退货，退还货款，运费由顾客承担。",
    },
]

sku_by_id = {s["id"]: s for s in skus}

# Explicit order book so the Blue Kettle refund spike is inspectable.
# status, placed date, warehouse, sku, batch, ticket reason or None, ticket summary
# ticket implies a quality/ops ticket; refunded+quality reason => policy POL-QUALITY-REFUND

BLUE_ORDERS = [
    # Early window: prior Harbor batches, mostly fine (W42-W45)
    ("fulfilled", "2026-10-13", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-09", None, None),
    ("fulfilled", "2026-10-16", "WH-RTM", "SKU-KETTLE-BLUE", "B-2026-09", None, None),
    ("fulfilled", "2026-10-19", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-10", None, None),
    ("refunded", "2026-10-22", "WH-RTM", "SKU-KETTLE-BLUE", "B-2026-10", "damage", "Carton crushed in transit; kettle dented, no leak."),
    ("fulfilled", "2026-10-25", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-10", None, None),
    ("fulfilled", "2026-10-28", "WH-RTM", "SKU-KETTLE-BLUE", "B-2026-10", None, None),
    ("fulfilled", "2026-10-31", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-10", None, None),
    ("fulfilled", "2026-11-03", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-10", None, None),
    ("fulfilled", "2026-11-06", "WH-RTM", "SKU-KETTLE-BLUE", "B-2026-10", None, None),
    ("fulfilled", "2026-11-08", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-10", None, None),
    # Spike window: batch B-2026-11 (W46-W49)
    ("refunded", "2026-11-10", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", "rust", "Interior rust bloom after the first boil."),
    ("refunded", "2026-11-12", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", "leak", "Pinhole leak at the base weld during second use."),
    ("refunded", "2026-11-13", "WH-RTM", "SKU-KETTLE-BLUE", "B-2026-11", "rust", "Rust spots under the enamel around the spout."),
    ("fulfilled", "2026-11-14", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", "rust", "Customer reported faint rust rings; ticket still open, refund pending."),
    ("refunded", "2026-11-16", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", "leak", "Kettle leaked through a coating pin-hole onto the stove."),
    ("refunded", "2026-11-17", "WH-RTM", "SKU-KETTLE-BLUE", "B-2026-11", "rust", "Orange rust film after boiling tap water once."),
    ("refunded", "2026-11-18", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", "quality", "Enamel flaking on the interior floor after first wash."),
    ("refunded", "2026-11-19", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", "leak", "Hairline leak at the handle weld."),
    ("refunded", "2026-11-20", "WH-RTM", "SKU-KETTLE-BLUE", "B-2026-11", "rust", "Rust ring at the waterline after overnight sit."),
    ("fulfilled", "2026-11-21", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", None, None),
    ("refunded", "2026-11-23", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", "leak", "Slow drip from the base after boiling."),
    ("refunded", "2026-11-24", "WH-RTM", "SKU-KETTLE-BLUE", "B-2026-11", "rust", "Visible rust bloom under chipped enamel."),
    ("refunded", "2026-11-25", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", "quality", "Coating failed adhesion test on return inspection."),
    ("fulfilled", "2026-11-27", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", None, None),
    ("refunded", "2026-11-29", "WH-RTM", "SKU-KETTLE-BLUE", "B-2026-11", "rust", "Rust after first boil; photos match other B-2026-11 tickets."),
    ("fulfilled", "2026-12-01", "WH-SHA", "SKU-KETTLE-BLUE", "B-2026-11", "leak", "Just opened; small leak reported, investigation in progress."),
]

FLASK_ORDERS = [
    ("fulfilled", "2026-10-14", "WH-SHA", "SKU-FLASK-SLATE", "B-2026-10", None, None),
    ("fulfilled", "2026-10-21", "WH-RTM", "SKU-FLASK-SLATE", "B-2026-10", None, None),
    ("fulfilled", "2026-10-29", "WH-SHA", "SKU-FLASK-SLATE", "B-2026-10", None, None),
    ("fulfilled", "2026-11-05", "WH-RTM", "SKU-FLASK-SLATE", "B-2026-10", None, None),
    ("refunded", "2026-11-12", "WH-SHA", "SKU-FLASK-SLATE", "B-2026-11", "rust", "Flask interior rusted at the screw collar after first tea fill."),
    ("refunded", "2026-11-15", "WH-SHA", "SKU-FLASK-SLATE", "B-2026-11", "leak", "Pinhole leak on the side wall, same weld family as the kettle."),
    ("fulfilled", "2026-11-18", "WH-RTM", "SKU-FLASK-SLATE", "B-2026-11", None, None),
    ("refunded", "2026-11-21", "WH-SHA", "SKU-FLASK-SLATE", "B-2026-11", "quality", "Coating flake inside the flask neck."),
    ("fulfilled", "2026-11-24", "WH-RTM", "SKU-FLASK-SLATE", "B-2026-11", None, None),
    ("refunded", "2026-11-27", "WH-SHA", "SKU-FLASK-SLATE", "B-2026-11", "rust", "Rust taste reported; return shows coating underspec."),
    ("fulfilled", "2026-11-30", "WH-SHA", "SKU-FLASK-SLATE", "B-2026-11", None, None),
    ("refunded", "2026-12-02", "WH-RTM", "SKU-FLASK-SLATE", "B-2026-11", "leak", "Leak around the base after overnight brew."),
]

# Other SKUs: healthy volume, only two non-quality refunds
OTHER_ORDERS = [
    ("fulfilled", "2026-10-15", "WH-SHA", "SKU-TEAPOT-AMBER", "B-2026-09", None, None),
    ("fulfilled", "2026-10-23", "WH-RTM", "SKU-TEAPOT-AMBER", "B-2026-09", None, None),
    ("fulfilled", "2026-11-02", "WH-SHA", "SKU-TEAPOT-AMBER", "B-2026-09", None, None),
    ("fulfilled", "2026-11-11", "WH-RTM", "SKU-TEAPOT-AMBER", "B-2026-09", None, None),
    ("fulfilled", "2026-11-22", "WH-SHA", "SKU-TEAPOT-AMBER", "B-2026-09", None, None),
    ("fulfilled", "2026-11-28", "WH-RTM", "SKU-TEAPOT-AMBER", "B-2026-09", None, None),
    ("fulfilled", "2026-10-17", "WH-SHA", "SKU-MUG-NAVY", "B-2026-09", None, None),
    ("fulfilled", "2026-10-26", "WH-RTM", "SKU-MUG-NAVY", "B-2026-10", None, None),
    ("fulfilled", "2026-11-04", "WH-SHA", "SKU-MUG-NAVY", "B-2026-10", None, None),
    ("fulfilled", "2026-11-14", "WH-RTM", "SKU-MUG-NAVY", "B-2026-10", None, None),
    ("refunded", "2026-11-19", "WH-SHA", "SKU-MUG-NAVY", "B-2026-10", "wrong_item", "Customer received a mug instead of the towel they ordered on a bundle typo."),
    ("fulfilled", "2026-11-26", "WH-RTM", "SKU-MUG-NAVY", "B-2026-10", None, None),
    ("fulfilled", "2026-12-02", "WH-SHA", "SKU-MUG-NAVY", "B-2026-10", None, None),
    ("fulfilled", "2026-10-20", "WH-SHA", "SKU-TRIVET-IRON", "B-2026-10-IRON", None, None),
    ("fulfilled", "2026-11-07", "WH-RTM", "SKU-TRIVET-IRON", "B-2026-10-IRON", None, None),
    ("fulfilled", "2026-11-23", "WH-SHA", "SKU-TRIVET-IRON", "B-2026-10-IRON", None, None),
    ("fulfilled", "2026-10-18", "WH-RTM", "SKU-BOTTLE-GLASS", "B-2026-11-GLASS", None, None),
    ("fulfilled", "2026-10-30", "WH-SHA", "SKU-BOTTLE-GLASS", "B-2026-11-GLASS", None, None),
    ("fulfilled", "2026-11-09", "WH-RTM", "SKU-BOTTLE-GLASS", "B-2026-11-GLASS", None, None),
    ("fulfilled", "2026-11-16", "WH-SHA", "SKU-BOTTLE-GLASS", "B-2026-11-GLASS", None, None),
    ("fulfilled", "2026-11-29", "WH-RTM", "SKU-BOTTLE-GLASS", "B-2026-11-GLASS", None, None),
    ("fulfilled", "2026-10-24", "WH-SHA", "SKU-TRAY-BAMBOO", "B-2026-11-HOME", None, None),
    ("fulfilled", "2026-11-08", "WH-RTM", "SKU-TRAY-BAMBOO", "B-2026-11-HOME", None, None),
    ("fulfilled", "2026-11-25", "WH-SHA", "SKU-TRAY-BAMBOO", "B-2026-11-HOME", None, None),
    ("fulfilled", "2026-10-27", "WH-RTM", "SKU-TOWEL-COTTON", "B-2026-11-HOME", None, None),
    ("refunded", "2026-11-13", "WH-SHA", "SKU-TOWEL-COTTON", "B-2026-11-HOME", "change_of_mind", "Unused towel returned in original wrap within 14 days."),
    ("fulfilled", "2026-11-20", "WH-RTM", "SKU-TOWEL-COTTON", "B-2026-11-HOME", None, None),
    ("fulfilled", "2026-10-15", "WH-SHA", "SKU-WHISK-MATCHA", "B-2026-11-HOME", None, None),
    ("fulfilled", "2026-11-01", "WH-RTM", "SKU-WHISK-MATCHA", "B-2026-11-HOME", None, None),
    ("fulfilled", "2026-11-17", "WH-SHA", "SKU-WHISK-MATCHA", "B-2026-11-HOME", None, None),
    ("fulfilled", "2026-12-03", "WH-RTM", "SKU-WHISK-MATCHA", "B-2026-11-HOME", None, None),
]

QUALITY_REASONS = {"rust", "leak", "quality"}


def build_book(rows, seq, tseq):
    orders, shipments, tickets = [], [], []
    for status, placed, wh, sku_id, batch_id, reason, summary in rows:
        placed_d = date.fromisoformat(placed)
        oid = f"OW-2026-{seq}"
        sid = f"SH-2026-{seq}"
        sku = sku_by_id[sku_id]
        transit = 2 if wh == "WH-SHA" else 4
        shipped = placed_d + timedelta(days=1)
        delivered = placed_d + timedelta(days=1 + transit)
        ship_status = "returned" if status == "refunded" else "delivered"
        carrier = "YunDa" if wh == "WH-SHA" else "DHL"
        channel = "web" if seq % 3 else "marketplace"
        if seq % 5 == 0:
            channel = "app"
        orders.append(
            {
                "id": oid,
                "placed_at": placed,
                "week": iso_week(placed_d),
                "status": status,
                "channel": channel,
                "warehouse_id": wh,
                "total_cents": sku["price_cents"],
                "lines": [
                    {
                        "sku_id": sku_id,
                        "qty": 1,
                        "unit_cents": sku["price_cents"],
                        "batch_id": batch_id,
                    }
                ],
            }
        )
        shipments.append(
            {
                "id": sid,
                "order_id": oid,
                "warehouse_id": wh,
                "shipped_at": shipped.isoformat(),
                "delivered_at": delivered.isoformat(),
                "status": ship_status,
                "carrier": carrier,
            }
        )
        if reason:
            opened = delivered + timedelta(days=2 if reason in QUALITY_REASONS else 1)
            if opened > AS_OF:
                opened = AS_OF
            policy = (
                "POL-QUALITY-REFUND"
                if reason in QUALITY_REASONS
                else "POL-CHANGE-MIND"
            )
            ticket_status = "open" if status != "refunded" else "resolved"
            tickets.append(
                {
                    "id": f"T-2026-{tseq:03d}",
                    "order_id": oid,
                    "sku_id": sku_id,
                    "batch_id": batch_id,
                    "policy_id": policy,
                    "opened_at": opened.isoformat(),
                    "category": "quality" if reason in QUALITY_REASONS else "returns",
                    "reason": reason,
                    "severity": "high" if reason in QUALITY_REASONS else "low",
                    "status": ticket_status,
                    "summary": summary,
                }
            )
            tseq += 1
        seq += 1
    return orders, shipments, tickets, seq, tseq


orders, shipments, tickets = [], [], []
seq, tseq = 10001, 1
for block in (BLUE_ORDERS, FLASK_ORDERS, OTHER_ORDERS):
    o, s, tix, seq, tseq = build_book(block, seq, tseq)
    orders.extend(o)
    shipments.extend(s)
    tickets.extend(tix)

payload = {
    "meta": {
        "title": "OrderWeave synthetic tea & drinkware catalog (late 2026)",
        "as_of": AS_OF.isoformat(),
        "timezone": "Asia/Shanghai",
        "note": "Synthetic operations data only. Orders have no customer names, emails, addresses, or payment details.",
        "story": (
            "Blue Kettle refunds stay low on Harbor batches B-2026-09 and B-2026-10, "
            "then spike after stock from supplier batch B-2026-11 (coating defect: rust and pinhole leaks). "
            "The same Harbor batch also packed Slate Tea Flask, which shows a parallel quality-refund pattern. "
            "Amber Teapot and Navy Enamel Mug from earlier Harbor runs, plus Linnea and Arita goods, stay quiet."
        ),
    },
    "suppliers": suppliers,
    "warehouses": warehouses,
    "skus": skus,
    "batches": batches,
    "policies": policies,
    "orders": orders,
    "shipments": shipments,
    "tickets": tickets,
}

out = Path("/workspace/ai-competition/2026-12-03-relate-neo4j/app/data/seed.json")
out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Summary for the author
from collections import Counter, defaultdict

print("orders", len(orders), "shipments", len(shipments), "tickets", len(tickets))
print("skus", len(skus), "batches", len(batches), "suppliers", len(suppliers), "warehouses", len(warehouses))


def sku_stats(sku_id):
    oo = [o for o in orders if any(l["sku_id"] == sku_id for l in o["lines"])]
    by_batch = defaultdict(lambda: Counter())
    by_week = defaultdict(lambda: Counter())
    for o in oo:
        bid = o["lines"][0]["batch_id"]
        by_batch[bid][o["status"]] += 1
        by_week[o["week"]][o["status"]] += 1
    return len(oo), by_batch, by_week


for sku in ("SKU-KETTLE-BLUE", "SKU-FLASK-SLATE"):
    n, b, w = sku_stats(sku)
    print(f"\n{sku} n={n}")
    for k, v in b.items():
        print(" ", k, dict(v))
    for k in sorted(w):
        print(" ", k, dict(w[k]))

print("\nrefunds total", sum(1 for o in orders if o["status"] == "refunded"))
print("quality tickets", sum(1 for t in tickets if t["category"] == "quality"))
print("open tickets", sum(1 for t in tickets if t["status"] == "open"))
