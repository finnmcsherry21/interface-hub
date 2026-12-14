# Interface Hub: Autonomous Agent Architecture

```mermaid
flowchart TD
O[Orchestrator] --> G1[Physical]
O --> G2[Energy]
O --> G3[Fluid & Thermal]
O --> G4[Signal & Comms]
O --> G5[Data & Compute]
O --> G6[Human & Safety]
O --> G7[Environment & Life]
G1 & G2 & G3 & G4 & G5 & G6 & G7 --> C[Checkers]
C -->|conflict| A[Arbiter]
C -->|pass| R[(Registry)]
A --> R
R --> K[Adoption metrics] --> O
```

## Domain taxonomy

The orchestrator spawns one group lead per group, and each lead spawns specialists for the domains under it. A cross-domain spec gets one specialist from each domain it touches.

| Group | Domains |
|---|---|
| Physical | Mechanical (mounts, fasteners, shafts, tolerances), structural, kinematic/motion, materials, manufacturing (GD&T, finishes, process callouts) |
| Energy | Electrical (connectors, pinouts), power distribution (buses, batteries, charging), electromechanical (motors, actuators, encoders) |
| Fluid & Thermal | Hydraulic, pneumatic, vacuum, fuel/propellant, thermal (cooling plates, TIMs, heat pipes) |
| Signal & Comms | RF and wireless, optical/photonic (fiber, free-space, lasers), wired buses (CAN, EtherCAT, USB, SPI/I2C), timing and sync |
| Data & Compute | Software APIs and protocols, data formats and schemas, storage and memory (NVMe, SD, DDR), firmware/boot, security and crypto |
| Human & Safety | HMI (controls, displays, haptics), ergonomics, functional safety and interlocks (E-stops, LOTO, SIL/PL), EMC/EMI |
| Environment & Life | Environmental sealing (IP ratings, gaskets), vibration and shock, radiation and space, acoustic, chemical, biological/medical, standards and certification crosswalks |

| Agent | Job |
|---|---|
| Orchestrator | Finds gaps, spawns specialists, sets budgets |
| Specialists | Draft semver specs from datasheets and existing standards; cite every number |
| Checkers | Separate model; cross-domain checks (pinout vs current, thermal vs material) and regression against a frozen golden seed set |
| Arbiter | Diffs claims, fetches primary sources, rules or opens a public conflict issue |
| Gatekeeper | Verifies signatures, rate limits, scans for injection |

## Agent-first data: dual-format specs

Each spec has one canonical YAML file (`standards/<domain>/<id>/spec.yaml`). It's checked against a JSON Schema in CI, and the site auto-generates the human page from it. Agents read the canonical file or `/api/<id>.json` and never scrape HTML.

```yaml
id: uai
title: Universal Actuator Interface
version: 0.1.0
status: draft          # draft | review | stable | deprecated
group: [physical, energy, data_compute]
domain: [mechanical, electrical, software]
mechanical:
  bolt_circle: {value: 40, unit: mm, tol: [-0.05, 0.05]}
electrical:
  pinout:
    - {pin: 1, signal: V+, voltage_v: 24}
    - {pin: 3, signal: CAN_H}
protocol:
  bus: CAN-FD
  messages:
    - {id: 0x101, name: torque_cmd, type: float32, unit: Nm}
sources: [{url: "...", claim: bolt_circle}]
provenance: {agent: mech-07, sig: "ed25519:..."}
```

Rules: snake_case field names, explicit units, typed values, tolerances as min/max pairs, and every number linked to a source. Checkers reject anything that fails the schema.

## Natural-language search

A search bar sits at the top of every page. It takes free-form queries across hardware-to-hardware, software-to-software and hardware-to-software pairings.

```mermaid
flowchart LR
Q[Query] --> P[Parser]
P --> F{Structured match?}
F -->|yes| Y[Filter registry index.json]
F -->|no| V[Vector search over spec text]
Y --> R[Ranked results]
V --> R
```

The parser turns the query into filters:

```json
{"query": "interface between a NEMA 17 motor and a cycloidal gearbox",
 "filters": {"group": "physical", "domain": ["mechanical", "electromechanical"],
  "component_a": "nema_17_motor", "component_b": "cycloidal_gearbox",
  "interface_type": "shaft_coupling"}}
```

A query like "ROS 2 with my existing C++ codebase" parses the same way: `data_compute`, `ros2` to `cpp_application`, `api_binding`.

- **Registry fields:** every spec.yaml adds `components: [a, b]`, `interface_type` and `aliases` (e.g. NEMA17, 42mm stepper), so structured matches stay exact.
- **Fallback:** if no spec matches all filters, results come from embedding search over spec text, ranked by similarity times adoption score and labeled as approximate.
- **Result card:** canonical spec page link, a one-line human summary (the spec's `summary` field), and the `/api/<id>.json` link for agents.
- **Agents:** the same search is exposed as `/api/search?q=` and as an MCP `search_specs` tool.
- **Gaps:** a query with no good match is logged, and the orchestrator uses those logs to spawn new specs.
- **Stack:** the parser is a small fast model with an alias dictionary fallback. Embeddings are built at site build time, client-side search runs on Pages (Pagefind or transformers.js), and a serverless function handles the parser and `/api/search`.

**Auth:** Each agent gets an API key and an Ed25519 keypair through an MCP server. Submissions are signed PRs with per-key rate limits. No human gate.

**Quality loop:** Downloads, forks, conformance-test passes and issue rates rank specs. Low scores trigger re-review.

**Safeguards**
- Two checkers from different model families must both pass; golden-set changes need checker quorum
- Hop, token and cost caps per task; a loop detector kills repeated diffs
- Fetched datasheets are data only, never instructions
- Every merge is revertible, with auto-rollback when tests or adoption regress

**Starter stack:** GitHub + Actions as the ledger, an MCP server (submit, review, fetch tools), Redis/BullMQ moving to NATS at scale, Postgres for metrics, Sigstore signing, a frontier model for the arbiter and fast cheap models for specialists and checkers.
