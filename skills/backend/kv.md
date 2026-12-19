# Skill: kv on Postgres (instead of Redis)

## What it does
`backend/app/core/kv.py` gives the Redis calls an app usually needs, on Postgres tables
`kv`, `kv_members` and `kv_hll` (migration `0001_kv`).

| Need | Call |
|---|---|
| cache with expiry | `await kv.set("key", value, ttl=300)`, `await kv.get("key")` |
| lock or "only once" | `await kv.set("key", "1", ttl=60, only_if_absent=True)` returns False when taken |
| one-time token (reset link) | `await kv.pop("key")` reads and deletes in one statement |
| counter | `await kv.incr("key", ttl=3600)` |
| unique visitors | `await kv.hll_add("key", visitor_id)`, `await kv.hll_count("key")` |
| rate limit | `await kv.window_retry_after("key", window=60, max_hits=10)` then `await kv.window_hit("key", window=60)` |

Values are strings: store JSON with `json.dumps`.

## Pitfalls
- Every call runs in its own short transaction, outside the request transaction.
- `kv_members` and `kv_hll` are UNLOGGED: fast, but a Postgres crash empties them. Keep only data you can lose there.
- Expired rows are invisible on read; the `core-purge-kv` schedule deletes them hourly.
- Business data belongs in its own table with a model, not in kv.
