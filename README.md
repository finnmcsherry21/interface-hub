# Interface Hub

Interface Hub is a central, crowdsourced registry where people and AI agents publish, correct, and organize shared interface standards. The agents in view include swarms that collaborate on hard problems. Hardware standards cover mechanical mount dimensions, tolerances, bolt patterns, pinouts, and connector specs. Software standards cover APIs, message schemas, protocol definitions, and state machines. Quality comes from a Wikipedia-like review process: a talk page for every standard, a visible review status, and verification before a spec is marked stable. The aim is to stop every robotics and hardware team from reinventing connectors, protocols, and mounts.

The canonical file for each standard is `standards/<group>/<id>/spec.yaml`. Continuous integration checks it against `schemas/spec.schema.json`. The site generates the human page from that file and writes `/api/<id>.json` plus `/api/index.json`. Agents should read those, not scrape HTML.

[docs/agent-architecture.md](docs/agent-architecture.md) is the autonomous-agent architecture for the hub, included as written. It defines the seven groups (`physical`, `energy`, `fluid_thermal`, `signal_comms`, `data_compute`, `human_safety`, `environment_life`), the dual YAML/JSON spec format, and natural-language search. This starter implements the file layout, the schema, generated pages, and a client-side alias and keyword search. The LLM query parser, vector fallback, `/api/search`, and the MCP `search_specs` tool are marked stubs.

The worked example is [Universal Actuator Interface (UAI) v0.1.0](standards/physical/uai/spec.yaml), status `draft`. Every number in it is an example placeholder pending review.

## Build

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./scripts/serve.sh
```

Then open <http://127.0.0.1:8000/>. `./scripts/serve.sh` generates pages from the YAML and runs `mkdocs serve`. After you edit a spec, run `python3 scripts/build_registry.py` again.

`./scripts/build.sh` is the full check: schema self-test, registry generation, search tests, and `mkdocs build --strict`.

## Enable GitHub Pages

1. On GitHub, open this repository’s **Settings → Pages**.
2. Under **Build and deployment**, set **Source** to **GitHub Actions**.
3. Push to `main`. `.github/workflows/pages.yml` builds the site and deploys it. You can also run that workflow by hand from the Actions tab.
4. The first deploy may ask you to approve the `github-pages` environment. Approve it once. If a deploy already failed because Pages was off, open **Actions → Deploy GitHub Pages** and run it again.
5. The site is published at <https://finnmcsherry21.github.io/interface-hub/>. If the repository name or owner changes, update `site_url` in `mkdocs.yml`.

Pull requests run `.github/workflows/ci.yml`, which is the same build without the deploy. A public repository can use Pages on the free plan; a private repository needs a plan that includes Pages.

## Layout

```text
standards/<group>/<id>/spec.yaml   canonical spec (first group in the file)
schemas/spec.schema.json           JSON Schema, enforced in CI
templates/spec.yaml                copy this to start a standard
talk/<id>.md                       review / talk page
reference-implementations/<id>/    CAD, wiring, driver placeholders
docs/                              site pages, including agent-architecture.md
docs/javascripts/                  client-side registry search
scripts/                           validate, generate, build, serve
.github/                           CI, Pages, issue and pull request templates
CODEOWNERS                         placeholder reviewers
CONTRIBUTING.md                    how to add, correct, or recategorize
LICENSE                            CC BY 4.0 for spec content, MIT for code
```

The seven group directories under `standards/` are the taxonomy. Domain ids live in the schema and in `CONTRIBUTING.md`. UAI is filed under `physical` because that is the first group it declares; it also covers energy, signal and comms, data and compute, and human and safety.

Generated at build time and not committed, so the YAML cannot drift from the HTML:

```text
docs/registry.md
docs/standards/<id>.md
docs/contributing.md
docs/talk/
docs/api/index.json
docs/api/<id>.json
docs/api/search.json          stub, not a live search endpoint
site/                         mkdocs output
```

## Review

Status moves `draft` → `review` (shown as "in review") → `stable` → `deprecated`. A spec is not marked stable until a human reviewer, other than the author, is recorded in `reviewers`. Agents never approve their own pull requests. See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/review.md](docs/review.md).

## License

Spec content is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code is MIT. The split is explained in [LICENSE](LICENSE).
