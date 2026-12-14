# Standards

One canonical file per standard:

```text
standards/<group>/<id>/spec.yaml
```

`<group>` is the first entry in the spec's `group` array. It is one of `physical`, `energy`, `fluid_thermal`, `signal_comms`, `data_compute`, `human_safety`, or `environment_life`.

The empty group directories are reserved so a new spec has a place to land. The worked example is `physical/uai/spec.yaml`. Copy `templates/spec.yaml` to start another.
