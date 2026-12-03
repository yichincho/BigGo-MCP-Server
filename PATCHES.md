# PATCHES.md — BigGo-MCP-Server fork (base: v0.2.0, commit 53390963, 2025-04-30)

Why a fork: upstream stopped updating on 2025-04-30 (last commit PR #35,
price history). The BigGo APIs drifted after that and broke parts of the
server; the README also claims 8 tools while only 2 are registered. All
patches below were verified live on 2026-12-03 against api.biggo.com /
extension.biggo.com. Nothing here needs a BigGo key.

## 1. Shopee platform search — `services/product_search.py`, `tools/product_search.py`

- Problem: `product_search` takes only `query`, calls
  `GET /api/v1/spa/search/{query}/product` with no params, and returns the
  first 30 items. Verified: `?page=2`, `?size=100`, `?nindex=...` are all
  ignored (same 30 items back). For "花王蒸氣眼罩" the API reports
  total 1411 / 57 pages, 1299 of them bid listings — Shopee is absent from
  the top 30 even though 44 Shopee Mall + 1154 Shopee seller hits exist.
- Fix: `ProductSearchService.search(query, platform=None)`; the MCP tool
  gains an optional `platform` argument. `platform="shopee"` runs two extra
  keyword queries and merges + dedupes by `(nindex, oid)`:
  `"<query> 蝦皮"` returns only `tw_mall_shopeemall` (Shopee Mall),
  `"<query> shopee"` returns only `tw_bid_shopee` (marketplace sellers).
  The two indexes are disjoint, so the summed `total` is the approximate
  Shopee-only total.
- Verified: eye mask → total 2352, 50 items (25 mall + 25 sellers);
  soybean → total 500, 43 items, includes OTER 1000g $95 (蝦皮商城).
- Note: this is a workaround for a missing server-side filter, not a real
  pagination API. If BigGo ever documents `page`/`nindex` params, replace
  the keyword trick with them.

## 2. Expose totals — `types/api_ret/product_search.py`

- Problem: `total`, `total_page`, `pure_total`, `ec_count`, `mall_count`,
  `bid_count`, `size`, `took` were commented out of `ProductSearchAPIRet`,
  so callers could not tell a 30-item list was page 1 of 57. The raw API
  still returns all of them.
- Fix: uncommented as fields with `= 0` defaults.

## 3. Restore price-history tools — `lib/server_setup.py`

- Problem: `price_history_graph` and `price_history_with_history_id` were
  commented out of the registration; only `product_search` and
  `price_history_with_url` were live.
- Fix: registered both. Verified live: graph URL builds, history by ID for
  momo 10362698 returns current $1411, 180-day min $1199 / max $2340.
- Spec tools stay commented out (need a key; disabled upstream ≥ v0.1.28).

## 4. Price history validation — `types/api_ret/price_history.py`

- Problem: `PriceHistoryAttributes.state` was required, but the current API
  response has no `state` field. Every price-history call failed pydantic
  validation (`Field required [type=missing, ... state]`).
- Fix: `state: str = ""`. The response still carries `current_price`,
  `title`, `statistics` (days7–730 min/max) and `price_history`.

## 5. Domain lookup shape change — `types/api_ret/ninde_from_url.py`, `lib/utils.py`

- Problem: `price_history_with_url` always answered "No price history
  found", even for URLs that have history (same product works by history
  ID). Root cause: `get_nindex_from_url` expected
  `{"biggo": [{"id": ..., "region": ...}]}`, but the API now returns
  `{"result": true, "nindex": "tw_pec_momoshop", "region": "tw"}` — so
  `.nindex` was always `None`, the product ID lookup was skipped, and the
  history call was made with an empty ID.
- Fix: model accepts both shapes (`nindex` field + legacy `biggo` list);
  `resolved_nindex` property prefers the new field. `utils.py` calls it.
- Verified: `price_history_with_url` for
  `https://www.momoshop.com.tw/product/10362698` now returns the history
  (current $1411). Note `expand_url` still gets a 403 from momo's bot
  protection, but the returned URL is unchanged so ID parsing still works.

## 6. Proxy handling in-process — `services/product_search.py`, `services/price_history.py`, `lib/utils.py`

- Problem: bare `ClientSession()` defaults to `trust_env=False`, so the
  server ignores proxy settings from the environment and every call fails
  with `SSL WRONG_VERSION_NUMBER` behind an egress proxy. The installed
  setup worked around this with a `run_server.py` monkeypatch wrapper.
- Fix: `ClientSession(trust_env=True)` at all 6 call sites (1 + 1 + 4).
  The wrapper is no longer needed for the fork (kept for the installed
  0.2.0 in `custom.biggo/bin/run_server.py`). No proxy address or
  credential is stored anywhere; values come from the runtime environment.

## 7. Dependencies — `pyproject.toml` (new file; upstream ships no fork copy)

- `pydantic-settings` added: `types/setting.py` imports it, upstream never
  declared it (`No module named 'pydantic_settings'` on a clean install).
- `mcp[cli]>=1.2.1,<2`: upstream declares no upper bound; mcp 2.x removed
  `FastMCP`, which this server imports (`No module named
  'mcp.server.fastmcp'`).
- Verified working set: BigGo-MCP-Server 0.2.0+fork.1, mcp 1.30.0,
  pydantic-settings 2.16.3, Python 3.12.

## Not changed

- `services/spec_search.py` / spec tools: need a BigGo certification key;
  out of scope, left disabled.
- `lib/access_token.py`: only used by spec search; untouched.
- No credentials, keys, tokens or proxy values are stored in this fork.
