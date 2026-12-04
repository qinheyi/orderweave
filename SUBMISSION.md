# OrderWeave — Devpost submission draft

Official hackathon: https://relate.devpost.com/
Submit / manage: https://devpost.com/submit-to/32024-relate-by-neo4j-hackathon/manage/submissions
Cutoff: 2026-12-11 18:00 PST = Beijing 2026-12-12 10:00

## Links

- Public GitHub (topic `relate`): https://github.com/qinheyi/orderweave
- Live demo: https://orderweave.vercel.app
- Entrant: Heyi Qin / qinheyi (Devpost qinheyi267)

## Suggested Devpost fields

**Project name:** OrderWeave

**Tagline:** An e-commerce ops assistant that traces refund spikes through a persistent Relate graph.

**Demo link:** https://orderweave.vercel.app

**GitHub repo:** https://github.com/qinheyi/orderweave

**Built with:** Relate, Python, FastAPI, Uvicorn, (optional) MiniMax

## Description (paste into Devpost)

OrderWeave is an e-commerce operations assistant. It stores orders, SKUs, suppliers, warehouses, shipments, tickets, and refund policies in a persistent [Relate](https://relatedb.ai/) graph, then answers blast-radius questions with parameterized Cypher traversals instead of stuffing order history into a prompt.

Flagship question: “Why have refunds for the blue kettle increased recently?” / 「为什么蓝色水壶最近退款变多？」

The app walks: Blue Kettle SKU → recent refunded orders and quality tickets → supplier Harbor Metals batch **B-2026-11** (coating defect) → the other SKU packed from that batch, **Slate Tea Flask / 岩灰茶瓶**, plus the fulfillment warehouses that handled the refunds.

Open the live demo, click a question chip, and you get the same structured path every time. No API key is required. An optional MiniMax call can only rephrase those graph-backed facts; if the key is missing, the deterministic answer is unchanged.

The checked-in store `data/orderweave.rl` is a single-file persistent Relate database (182 nodes, 430 relationships in the current seed). Judges can also inspect it with the official `relate` CLI:

```bash
relate --database ./data/orderweave.rl --read-only --mode envelope \
  "MATCH (n) RETURN count(n) AS n"
```

## How Relate is used

- Python embed: `relate-db==1.5.0` (`import relate`)
- Persistent single-file store: `data/orderweave.rl`, rebuilt from checked-in `data/seed.json` by `python seed.py`
- Read-only, thread-local connections (a Relate connection is thread-affine)
- Every query binds `$params`; values are never interpolated into Cypher

## Third-party and AI tools

- FastAPI / Uvicorn for the API and single-page ops UI
- Optional MiniMax (`MiniMax-M3.1-Flash`) only to rephrase already-computed facts. Judges do not need a key. Never commit a real key.
- Dataset is synthetic tea & drinkware data (no customer PII)

## How to run locally

```bash
git clone https://github.com/qinheyi/orderweave.git
cd orderweave
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python seed.py   # optional; the committed store is already in data/
pytest
uvicorn orderweave.api:app --host 127.0.0.1 --port 8765
```

Then open http://127.0.0.1:8765/ or use the hosted demo.

This project was started during the official building window (on or after 2026-11-11). No pre-existing product code was reused.
