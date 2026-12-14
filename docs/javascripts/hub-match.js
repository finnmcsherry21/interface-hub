/* Registry search over /api/index.json.
   Starter behavior: alias and keyword matching on structured fields.
   TODO: LLM query parser (stubs/llm-query-parser.md).
   TODO: vector fallback (stubs/vector-fallback.md).
   TODO: /api/search (stubs/api-search.md).
   TODO: MCP search_specs (stubs/mcp-search_specs.md). */
(function (root, factory) {
  var api = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  root.HubMatch = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var STOP = {
    interface: true,
    between: true,
    with: true,
    and: true,
    the: true,
    for: true,
    from: true,
    that: true,
    this: true,
    your: true,
    into: true,
    onto: true,
    my: true
  };

  function norm(value) {
    return String(value || "")
      .toLowerCase()
      .replace(/[_/+-]+/g, " ")
      .replace(/[^a-z0-9\s]+/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function tokensOf(query) {
    return norm(query)
      .split(" ")
      .filter(function (token) {
        return token.length >= 2 && !STOP[token];
      });
  }

  function hasToken(text, token) {
    if (!text) return false;
    if (text === token) return true;
    return text.split(" ").indexOf(token) !== -1 || text.indexOf(token) !== -1;
  }

  function scoreSpec(spec, query) {
    var q = norm(query);
    if (!q) return 0;
    var tokens = tokensOf(query);
    var id = norm(spec.id);
    var title = norm(spec.title);
    var summary = norm(spec.summary);
    var iface = norm(spec.interface_type);
    var aliases = (spec.aliases || []).map(norm);
    var components = (spec.components || []).map(norm);
    var groups = (spec.group || []).map(norm);
    var domains = (spec.domain || []).map(norm);
    var score = 0;

    if (id && id === q) score += 80;
    if (aliases.some(function (alias) { return alias === q; })) score += 100;
    if (components.some(function (component) { return component === q; })) score += 60;
    if (iface && iface === q) score += 60;
    if (groups.some(function (group) { return group === q; })) score += 40;
    if (domains.some(function (domain) { return domain === q; })) score += 40;
    if (norm(spec.status) === q) score += 15;
    if (norm(spec.version) === q) score += 15;

    tokens.forEach(function (token) {
      if (hasToken(id, token)) score += 20;
      if (title.split(" ").indexOf(token) !== -1) score += 14;
      else if (title.indexOf(token) !== -1) score += 8;
      if (summary.indexOf(token) !== -1) score += 8;
      if (iface.split(" ").indexOf(token) !== -1) score += 12;
      if (aliases.some(function (alias) { return alias === token; })) score += 30;
      else if (aliases.some(function (alias) { return alias.indexOf(token) !== -1; })) score += 16;
      if (components.some(function (component) { return hasToken(component, token); })) score += 22;
      if (groups.some(function (group) { return hasToken(group, token); })) score += 10;
      if (domains.some(function (domain) { return hasToken(domain, token); })) score += 10;
    });
    return score;
  }

  function rank(standards, query) {
    return (standards || [])
      .map(function (spec) {
        return { spec: spec, score: scoreSpec(spec, query) };
      })
      .filter(function (hit) { return hit.score > 0; })
      .sort(function (a, b) {
        if (b.score !== a.score) return b.score - a.score;
        return norm(a.spec.title).localeCompare(norm(b.spec.title));
      });
  }

  return { norm: norm, scoreSpec: scoreSpec, rank: rank };
});
