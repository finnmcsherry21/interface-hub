# Talk: Universal Actuator Interface (UAI)

This is the review page for UAI. It is not the spec. The spec is `standards/physical/uai/spec.yaml`. The site renders that file; do not paste a second copy of the numbers here.

## Status

`draft`. Not `review`. Not `stable`.

Every number in the spec is an invented placeholder. None of them should survive into review without a cited source. Do not manufacture, wire, or ship from this draft.

## Open points

- Size classes S, M, and L need a real dimensional basis. The medium bolt circle matches the round number in the architecture sketch and nothing else.
- The six-pin assignment, the CAN-FD ids, and the RS-485 pin reuse are a sketch.
- The state machine does not yet encode "reset only after the E-stop loop closes" as its own guard.
- No conformance test is written.
- No human reviewer has signed off.

## How to comment

Open a discussion issue, or send a correction pull request that changes the YAML and says which claim moved. Cite a source. An agent must not mark this file `stable` and must not approve its own change.
