# Relate — safe defaults for OrderWeave

This project embeds Relate 1.5.0 (`relate-db` / official `relate` CLI). Follow these defaults when inspecting or extending the graph.

## Store

- Persistent single-file store: `data/orderweave.rl`
- Recreate only with `python seed.py` (it deletes and rebuilds from `data/seed.json`)
- For exploration, always open read-only so the committed store is not checkpointed or migrated by accident

## CLI

```bash
# Official inspect command used in this repo
relate --database ./data/orderweave.rl --read-only --mode envelope \
  "MATCH (n) RETURN count(n) AS n"

# Count relationships
relate --database ./data/orderweave.rl --read-only --mode envelope \
  "MATCH ()-[r]->() RETURN count(r) AS n"

# Bind parameters; never interpolate values into Cypher
relate --database ./data/orderweave.rl --read-only --mode envelope \
  --param sku=SKU-KETTLE-BLUE \
  "MATCH (o:Order)-[c:CONTAINS]->(s:SKU {id: \$sku}) RETURN o.status AS status, c.batch_id AS batch, count(*) AS n"
```

Recommendations from the official CLI:

- `--read-only` on any inspect session
- `--mode envelope` for machine-readable results
- `--safe` when sending open-ended `MATCH` reads (refuses an unlabeled create, and a `MATCH` without `LIMIT` or a reducing aggregate)
- Do not point `--database` at a URL

## Python embed

```python
import relate

conn = relate.connect("./data/orderweave.rl", read_only=True)
cur = conn.execute(
    "MATCH (s:SKU {id: $id}) RETURN s.name AS name",
    {"id": "SKU-KETTLE-BLUE"},
)
print(cur.single())
conn.close()
```

- `relate.connect(path)` is thread-affine (`WrongThread` if shared across threads)
- Bind parameters with a dict; never f-string values into Cypher
- Rows are dicts; write summaries live on `cur.stats`
- Close the connection when finished. A `with relate.connect(...)` block also works and checkpoints a writable file store
- This app keeps one **read-only** connection per thread for FastAPI sync routes

## Data rules

- Synthetic catalog only — no real customer PII
- No API keys, tokens, or credentials in the store or the repository
