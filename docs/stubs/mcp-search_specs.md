# TODO: MCP search_specs

Not implemented.

Agents should eventually call an MCP tool:

```text
search_specs
  input:  { "query": string }
  output: the same ranked cards as GET /api/search
```

No MCP server is in this repository. The tool name is reserved in `/api/search.json` as `mcp_tool`. Until it exists, an agent reads `standards/<group>/<id>/spec.yaml` or `/api/index.json` and `/api/<id>.json`.
