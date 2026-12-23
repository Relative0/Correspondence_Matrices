# September evidence completion

These directories hold raw results, test records and research code from September
2026 that published summaries relied on but that had not been committed. File
contents are unchanged. [`FILES.sha256`](FILES.sha256) lists the SHA-256 of every
file added; check it from the repository root with:

```text
sha256sum -c --quiet docs/audits/2026-12-23-cm-evidence-completion/FILES.sha256
```

| Directory | Contents |
| --- | --- |
| `2026-09-13-cm-fair-feature-model` | Accepted run (`attempt-004/evidence.zip`), its verification and manifest, the runner sources and the report |
| `2026-09-12-cm-component-execution` | 180-cell component comparison, the disjoint-partition exact count and its inputs |
| `2026-09-12-component-diagnostics` | Protocols, test records, replay package and the research code under `source/` |
| `2026-09-11-cm-bucket-counts`, `2026-09-11-cm-scalar-research` | Raw cells, protocols, public input models with their upstream licenses, and reports |
| `2026-09-11-cm-continuation`, `2026-09-11-cm-runpod-continuation` | Packed-query and native raw results and protocols |
| `2026-09-12-cm-local-windows-replay` | Ten historical Windows checks |
| `2026-09-13-cm-benchmark-campaign/input-freeze-009` | Input identities only; the 601 MB of third-party inputs are not included |
| `2026-09-15-cm-sympy-*` | Development gate, including its no-go decision, and claim-cleanup inputs |
| `docs/recognition/c39*`, `c40*`, `c41*` | Freeze records and result manifests |

## What is not here

The original `FINAL-MANIFEST.json` files describe complete local audit folders, so
they also list files that are not published: cloud-machine control and cleanup
records, cost and authorization records, some rejected or failed attempts, and
duplicate source copies. An entry with no matching file here is one of those.

`source/` under `2026-09-12-component-diagnostics` is an archived research
snapshot. It is kept apart because the released count closure is bound to the
exact bytes of the current `cmbench/comparative/component_counts.py`.

## Re-checking the component comparison

`component-paired-replay.zip` is self-contained. Extract it to an empty directory
and run, with NumPy 2.3.2 and pytest installed:

```text
python -m pytest -q -p no:cacheprovider tests
python -m scripts.cm_component_diagnostics_study validate
```

The other scripts and tests in `source/` expect to be copied over a checkout
located at `build/cm-diag` inside another checkout of this repository.
