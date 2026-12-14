/* Binds the search form rendered on every page.
   Matching is HubMatch over /api/index.json (alias and keyword only). */
(function () {
  "use strict";

  function siteRoot() {
    var base = window.HUB_BASE_URL || ".";
    if (base.charAt(base.length - 1) !== "/") base += "/";
    return new URL(base, window.location.href);
  }

  function fromRoot(rel) {
    return new URL(rel, siteRoot()).href;
  }

  function escapeText(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function escapeAttr(value) {
    return escapeText(value).replace(/"/g, "&quot;");
  }

  var indexPromise = null;

  function loadIndex() {
    if (!indexPromise) {
      indexPromise = fetch(fromRoot("api/index.json")).then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      });
    }
    return indexPromise;
  }

  function renderHits(results, hits) {
    var html = hits.slice(0, 20).map(function (hit) {
      var spec = hit.spec;
      var title = spec.title || spec.id;
      var page = fromRoot(spec.page || ("standards/" + spec.id + "/"));
      var api = fromRoot(spec.api || ("api/" + spec.id + ".json"));
      var status = spec.status === "review" ? "in review" : (spec.status || "");
      return (
        '<article class="hub-result">' +
          '<a class="hub-page" href="' + escapeAttr(page) + '">' + escapeText(title) + "</a> " +
          '<span class="hub-status">' + escapeText(status) + " · v" + escapeText(spec.version || "") + "</span>" +
          '<p class="hub-summary">' + escapeText(spec.summary || "") + "</p>" +
          '<a class="hub-api" href="' + escapeAttr(api) + '">/api/' + escapeText(spec.id) + ".json</a>" +
        "</article>"
      );
    }).join("");
    results.innerHTML = html;
  }

  function boot() {
    var form = document.getElementById("hub-search");
    if (!form || form.getAttribute("data-bound") === "1" || !window.HubMatch) return;
    form.setAttribute("data-bound", "1");
    var input = document.getElementById("hub-q");
    var results = document.getElementById("hub-results");
    if (!input || !results) return;

    function show(html) {
      results.innerHTML = html;
    }

    function run() {
      var query = input.value;
      if (!query.trim()) {
        show("");
        return;
      }
      loadIndex().then(function (data) {
        var standards = Array.isArray(data) ? data : (data.standards || []);
        var hits = window.HubMatch.rank(standards, query);
        if (!hits.length) {
          show(
            '<p class="hub-empty">No structured match in the registry.</p>' +
            '<p class="hub-todo">TODO: log this gap so the orchestrator can spawn a spec. ' +
            "TODO: vector fallback is not implemented.</p>"
          );
          return;
        }
        renderHits(results, hits);
      }).catch(function (error) {
        show('<p class="hub-empty">Could not load /api/index.json (' + escapeText(error.message) + ").</p>");
      });
    }

    var timer = 0;
    input.addEventListener("input", function () {
      window.clearTimeout(timer);
      timer = window.setTimeout(run, 60);
    });
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      run();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
