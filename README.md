# OrderWeave

An e-commerce operations assistant that stores orders, SKUs, suppliers, warehouses, shipments, tickets, and policies in a **persistent [Relate](https://relatedb.ai/) graph**. Questions about blast radius — *why is this failing, and what else is hit?* — are answered by parameterized Cypher traversals, not by stuffing order history into a prompt.

Built for the [Relate by Neo4j Hackathon](https://relate.devpost.com/) (topic: `relate`). Copyright 2026 Heyi Qin. Licensed under Apache-2.0.

**Live demo:** [https://orderweave.vercel.app](https://orderweave.vercel.app) — try the Chinese/English question chips. The graph answers work with no API key.

## Flagship question

> 为什么蓝色水壶最近退款变多？
> Why have refunds for the blue kettle increased recently?

Expected traversal, all from graph data:

**SKU (Blue Kettle) → recent refunded orders → rust / leak / quality tickets → supplier batch `B-2026-11` (Harbor Metals Co., coating defect) → other affected SKU (Slate Tea Flask) and fulfillment warehouses.**

The answer always names batch `B-2026-11` and at least one other affected SKU. The optional MiniMax call may only *rephrase* those structured facts. If no API key is present, the deterministic answer still works.

## How Relate is used

- **Python embed:** `relate-db==1.5.0` (`import relate`). The API process opens a read-only, **thread-local** connection to the store (a Relate connection is thread-affine).
- **Persistent single-file store:** `data/orderweave.rl`, rebuilt from checked-in `data/seed.json` by `python seed.py`.
- **CLI inspectability:** judges can open the same file with the official `relate` binary. Writes are never interpolated into Cypher; every query binds `$params`.

Official safe defaults (also in [AGENTS.md](AGENTS.md)):

```bash
relate --database ./data/orderweave.rl --read-only --mode envelope \
  "MATCH (n) RETURN count(n) AS n"
```

Add `--safe` when exploring ad-hoc reads. Always `--read-only` on the committed store unless you intend to rebuild it.

## Requirements

- Python 3.9+ (developed on 3.13)
- Official `relate` CLI 1.5.0 on `PATH` (optional, for inspection): see [install docs](https://relatedb.ai/docs/get-started/install)
- The Python engine ships inside `relate-db`; you do not need a database server

## Install and run

From this directory (`app/` if you are looking at the contest folder):

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Recreate the inspectable store from the checked-in synthetic dataset
python seed.py

# Tests (no MiniMax key required)
pytest

# Demo UI + API
uvicorn orderweave.api:app --host 127.0.0.1 --port 8765
```

Open [http://127.0.0.1:8765/](http://127.0.0.1:8765/), or use the hosted demo at [https://orderweave.vercel.app](https://orderweave.vercel.app). Try the Chinese and English chips.

### HTTP

- `GET /health` — process + store stats
- `GET /stats` — node / relationship counts
- `POST /ask` — `{ "question": "...", "context": {"sku_id": "...", "batch_id": "..."}, "rephrase": false }`
- `GET /ask?q=...` — same, useful for a quick curl
- `GET /graph?sku_id=SKU-KETTLE-BLUE&batch_id=B-2026-11` — neighborhood payload
- `GET /` — single-page ops UI

Flagship curl:

```bash
curl -sS http://127.0.0.1:8765/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"为什么蓝色水壶最近退款变多？"}'
```

Follow-up questions in the UI keep the last SKU and batch in session context, so “Which other SKUs share that batch?” continues the same traversal.

## Optional MiniMax key

The demo does **not** need a paid model. If you want the answer rephrased:

1. Copy `.env.example` to `.env` (do not commit it).
2. Set `MINIMAX_API_KEY` in the environment (China domestic OpenAI-compatible API).
3. Optional: `MINIMAX_BASE_URL` (default `https://api.minimax.cn/v1`) and `MINIMAX_MODEL` (default `MiniMax-M3.1-Flash`).
4. Send `"rephrase": true` on `POST /ask`.

If the key is missing or the call fails, the graph-built answer is returned unchanged. **Never put a real key in the repo or the `.rl` store.**

Docs: [platform.minimax.cn](https://platform.minimax.cn/).

## Dataset (synthetic, no PII)

`data/seed.json` is a late-2026 tea & drinkware catalog. There are no customer names, emails, addresses, or payment details.

- 9 SKUs, including **Blue Kettle / 蓝色水壶** and **Slate Tea Flask / 岩灰茶瓶**
- 3 suppliers (Harbor Metals Co., Linnea Home Goods, Arita Glassworks)
- 2 warehouses (Shanghai, Rotterdam)
- 69 orders across mid-October to 3 December 2026
- Refunds for the Blue Kettle stay low on batches `B-2026-09` / `B-2026-10`, then spike on Harbor batch **`B-2026-11`** (interior enamel underspec: rust and pinhole leaks). The same batch packed the Slate Tea Flask, which shows a parallel quality-refund pattern.
- Tickets (rust / leak / quality) and two policy nodes, including the 30-day quality-defect refund policy

To recreate the store after changing the JSON:

```bash
python seed.py          # deletes data/orderweave.rl and rebuilds it
```

The generator that originally wrote the JSON (optional) lives at `scripts/generate_seed.py`. The checked-in JSON is the source of truth.

## Project layout

```
data/seed.json            checked-in synthetic graph
data/orderweave.rl        persistent Relate single-file store
seed.py                   rebuild the store
orderweave/               FastAPI app, router, Cypher, explanations
static/                   dark ops UI (answer, paths, node cards, SVG graph)
tests/                    pytest; no API key required
AGENTS.md                 Relate CLI / Python safe defaults
```

## License

Apache License 2.0. Copyright 2026 Heyi Qin.
