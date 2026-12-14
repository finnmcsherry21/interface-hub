# TODO: /api/search

Not implemented.

The live endpoint should be `GET /api/search?q=` on a small server that runs the parser and, when needed, the vector fallback. GitHub Pages only has static files. This build writes [`/api/search.json`](../api/search.json) so the path exists and states that it is a stub.

Response the real endpoint should grow into:

```json
{
  "query": "rotary actuator CAN",
  "filters": {},
  "results": [],
  "approximate": false
}
```

Each result should carry the spec page URL, the `summary`, and the `/api/<id>.json` URL. Agents can keep using `/api/index.json` directly until then.
