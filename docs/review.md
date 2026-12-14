# Review workflow

Review here is the Wikipedia pattern: each standard has a talk page, a visible status, and a human sign-off before it is marked stable. The [agent architecture](agent-architecture.md) describes a later gate (signed agent submissions, separate checkers, an arbiter, no human gate on submission). That gate is not built in this starter. Until it exists, the rules on this page are the ones CI enforces.

## Status

| Status | Shown as | Meaning |
|---|---|---|
| `draft` | draft | Incomplete. Example placeholders are allowed only here. |
| `review` | in review | Ready for challenge on the talk page. Placeholders must be gone. |
| `stable` | stable | A human reviewer who is not an author has signed off. |
| `deprecated` | deprecated | Still published. The changelog says what replaced it. |

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> review: sources are real
  review --> draft: changes requested
  review --> stable: human reviewer signs off
  stable --> deprecated: superseded
```

CI rejects `example_placeholders: true` unless status is `draft`. CI rejects `stable` unless `reviewers` contains a person (`human: true`) whose name is not an author. CI rejects a reviewer who is also an author. That is the "never self-approve" rule for both people and agents.

Signing is reserved. `provenance.sig` stays null. Do not invent an Ed25519 signature. `provenance.agent` stays null unless a real agent id is recording the draft.

## Talk pages

Every spec names `talk/<id>.md`. The UAI talk page is [talk/uai.md](talk/uai.md) in the published site, and `talk/uai.md` in the repository. Use it for open questions and challenges. Do not paste a second copy of the dimension tables there. Correct the YAML, then note the change on the talk page.

A reviewer looking at a move to `stable` should check:

- The schema passes, including units, `[min, max]` tolerances, and a source on every number.
- The sources are real documents, not `example.invalid`.
- `summary`, `components`, `interface_type`, and `aliases` describe the interface someone would search for.
- The talk page shows the review, not an empty file.
- Conformance tests are named, and any result the reviewer is relying on is recorded in the spec.

## Issues and pull requests

GitHub issue forms:

- New standard
- Correction
- Discussion

Pull request checklists are in `.github/PULL_REQUEST_TEMPLATE/`. Select one by opening the pull request with `template=new-standard.md`, `template=correction.md`, or `template=discussion.md`.

[CODEOWNERS](https://github.com/finnmcsherry21/interface-hub/blob/main/CODEOWNERS) is a placeholder reviewer list. It applies when the repository enables code owners.
