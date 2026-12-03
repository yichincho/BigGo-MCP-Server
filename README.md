# BigGo MCP Server (fork)

Fork of [Funmula-Corp/BigGo-MCP-Server](https://github.com/Funmula-Corp/BigGo-MCP-Server)
v0.2.0 (MIT, commit `53390963`, last upstream commit 2025-04-30). Upstream has
not been updated since 2025-04-30; the BigGo APIs drifted in the meantime and
broke parts of it. This fork fixes the breakage and adds Shopee-first search.
Full patch list with root causes and live verification: [PATCHES.md](PATCHES.md).

## What changed

- `product_search` gains a `platform` argument. `platform="shopee"` runs two
  extra keyword queries (`"<query> 蝦皮"` = Shopee Mall only, `"<query> shopee"`
  = Shopee marketplace sellers only) and merges + dedupes them, because the
  BigGo API ignores page/size/nindex params and a plain query returns only
  the first 30 of e.g. 1411 hits, with Shopee absent.
- Search results now expose `total` / `total_page` / `size` (they were
  commented out of the response model, so callers could not tell a 30-item
  list was page 1 of 57).
- Price history tools restored: `price_history_graph` and
  `price_history_with_history_id` are registered again (4 live tools total).
- Fixed `price_history_with_history_id` / `price_history_with_url`: the API
  stopped returning the `state` field, and the model required it, so every
  price-history call failed validation.
- Fixed `price_history_with_url`: the domain-lookup API changed its response
  shape (`{"result": true, "nindex": ...}` instead of `{"biggo": [{"id": ...}]}`),
  so it always answered "No price history found".
- All `aiohttp.ClientSession()` calls use `trust_env=True`, so the server
  honours the egress proxy from the environment instead of needing a
  monkeypatch wrapper to launch.
- Dependencies fixed: `pydantic-settings` declared, `mcp` pinned `<2`
  (mcp 2.x removed FastMCP).

## What was NOT restored

Spec search (`spec_indexes`, `spec_mapping`, `spec_search`) stays off: it
needs a BigGo certification key and spec comparison is disabled upstream
(>= v0.1.28). The README no longer claims 8 tools.

## Live tools (verified 2026-12-03)

`product_search`, `price_history_with_url`, `price_history_with_history_id`,
`price_history_graph`. No key needed for any of them.

## Install

```bash
pip install -e .   # from this directory, Python >= 3.10
```

No `client_id` / `client_secret` needed for product search or price history.
