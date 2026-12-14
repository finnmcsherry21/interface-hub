# How search works

The search bar at the top of every page is a starter. It loads `/api/index.json` in the browser and ranks standards by alias and keyword overlap on the structured fields: `id`, `title`, `summary`, `aliases`, `components`, `interface_type`, `group`, `domain`, `status`, and `version`.

An exact alias or id ranks above a component or interface-type match, which ranks above a keyword in the summary. Common words such as "interface" and "between" are ignored so a query like "interface between a NEMA 17 motor and a cycloidal gearbox" can still prefer a spec whose components are `nema_17_motor` and `cycloidal_gearbox`. This repository does not contain that coupling yet, so the bar reports no structured match and points at the gap TODO.

Each result shows the spec page, the one-line `summary`, and the `/api/<id>.json` link.

The bar does not call a model, does not embed spec text, and does not log queries. Those pieces are stubs:

- [LLM query parser](stubs/llm-query-parser.md) turns a sentence into filters.
- [Vector fallback](stubs/vector-fallback.md) searches spec text when filters miss, and labels the hit approximate.
- [GET /api/search](stubs/api-search.md) is the same search for agents. The static file [`/api/search.json`](api/search.json) only says it is not implemented.
- [MCP `search_specs`](stubs/mcp-search_specs.md) is the tool form of that endpoint.

A query with no good match should eventually be logged so the orchestrator can spawn a missing spec. The starter does not write that log. It only shows the TODO under an empty result list.
