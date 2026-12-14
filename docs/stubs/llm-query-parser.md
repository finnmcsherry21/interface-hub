# TODO: LLM query parser

Not implemented.

The target parser is a small fast model with an alias-dictionary fallback. It turns a free-form query into filters. Two examples from the architecture note:

```json
{
  "query": "interface between a NEMA 17 motor and a cycloidal gearbox",
  "filters": {
    "group": "physical",
    "domain": ["mechanical", "electromechanical"],
    "component_a": "nema_17_motor",
    "component_b": "cycloidal_gearbox",
    "interface_type": "shaft_coupling"
  }
}
```

```json
{
  "query": "ROS 2 with my existing C++ codebase",
  "filters": {
    "group": "data_compute",
    "component_a": "ros2",
    "component_b": "cpp_application",
    "interface_type": "api_binding"
  }
}
```

The spec file stores the two sides as `components: [a, b]`, not as `component_a` / `component_b`. The parser output uses those names; a matcher would compare them to the array.

Until this exists, the page runs alias and keyword matching in `docs/javascripts/hub-match.js` over `/api/index.json`.
