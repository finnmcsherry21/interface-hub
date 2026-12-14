## New standard

- Id:
- Path: `standards/<group>/<id>/spec.yaml`
- Talk page: `talk/<id>.md`

## Checklist

- [ ] The only spec content added is `spec.yaml` (plus a talk page and any placeholder reference notes)
- [ ] `python3 scripts/validate_specs.py` passes
- [ ] `summary`, `components` (two ids), `interface_type`, and `aliases` are filled in
- [ ] Every number has a unit and a source. Dimensions use `tol: [min, max]`
- [ ] Uncertainty is marked. Placeholders stay `status: draft`
- [ ] `agent_contributed` matches the authors
- [ ] I am not approving my own pull request
