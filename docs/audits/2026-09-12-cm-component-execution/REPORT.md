# Component implementation and historical recovery results

The component candidate preserves exact counts and reduces measured call-lifecycle
time on all seven completed cases. The exact missing historical backend has been
recovered, eight more historical test IDs pass in restored snapshots, and Ganak
now independently confirms the last Decisionmaking count. All 120 fixed admitted
contexts have agreement between independently implemented counters.

Work remains uncommitted in the isolated `build/cm-diag` checkout and new execution
scripts under the root. The production default and published evidence were not
changed. The existing root worktree's 31 tracked modifications were left alone.

## Component comparison

The sealed four-arm protocol ran all 180 cells on one RunPod Linux CPU host:
15 exposed cases, three repetitions, original code, instrumented reference,
candidate, and candidate with clocks. Each cell used a new process, the original
15-second deadline, 2 GiB address-space limit, and unchanged conservative work
accounting. Caches remained fresh for every cold and warm query.

Every arm completed the same seven cases: 21 complete cells and 24 refusals.
Six refusals per arm reached the node cap and 18 reached the work cap. There were
no failed cells, mismatched counts, or worker timeouts. All **1,344 completed
cold/warm query outputs** matched their independently checked reference values.
Coverage remains **7/15**.

The only counter optimization remains the previously frozen single clause pass
for satisfaction checking and residual construction. Paired median time ratios
over three repetitions show these changes:

| Case | Original median lifecycle, ms | Candidate median lifecycle, ms | Paired lifecycle reduction | Paired parent-wall reduction |
| --- | ---: | ---: | ---: | ---: |
| additional-01 | 32.27 | 26.56 | 18.4% | <0.1% |
| additional-02 | 52.36 | 45.50 | 13.7% | <0.1% |
| additional-03 | 219.38 | 182.41 | 16.8% | 14.0% |
| additional-04 | 1,763.63 | 1,305.20 | 25.1% | 22.3% |
| additional-05 | 566.82 | 427.08 | 25.2% | 21.2% |
| additional-06 | 182.12 | 141.45 | 22.3% | 15.0% |
| additional-08 | 2,298.64 | 1,804.51 | 21.8% | 21.6% |

Lifecycle time is the protocol's measured setup, sum of cold query calls, and
cleanup. It excludes journal IO and common process/input startup; parent wall
time includes those costs and warm replay. Ratios are medians of paired ratios,
so they need not equal ratios of the displayed medians. Small cases show why
counting-time improvements must not be presented as equivalent end-to-end gains.

Across all complete and refused cells, candidate parent wall time was 179.05 s
versus 240.90 s for the original, a 25.7% reduction on this host. Clock-enabled
candidate runs added 12.7% to aggregate parent wall time. Peak RSS did not improve
uniformly: complete-case paired ratios ranged approximately 0.95–1.08.

First-cold-query diagnostics, including refusals, retained the same 226,373,295
satisfaction-pass visits and eliminated 221,114,115 separate reduction-pass
visits. Conditioning phase time fell from 178.03 s to 106.58 s, about 40.1%,
between the two clock-enabled arms. Other phase totals remained close. This
supports the targeted mechanism without claiming improved search coverage.

`COMPONENT-ANALYSIS.json` verifies schedule, oracle identities, every journaled
completion, refusal reasons, cache bounds, charged-work sums, and timing sums.
`COMPONENT-INTERPRETATION.json` retains the comparison table and overheads.
These are reused development cases on one host, not prospective validation or
grounds for changing the production default.

## Historical backend and replay

The missing backend was found at
`docs/audits/2026-09-11-cm-performance/baseline_bitset_backend.py` under the root.
Its original **38,464 bytes** have SHA-256
`4b80a27fa4de67bf35fb13d76ea9d6cd679bfb6dafc8b554741f4987c49bcbdc`.
The recovery is byte-for-byte: **891 CRLF and 80 bare LF endings**. Converting
the file entirely to LF or CRLF changes the hash. The earlier same-name search
and normalized Git versions therefore missed this separately named copy.

The expanded search checked new root/reflog history and unreachable snapshots
before inspecting alternate filenames. Intermediate negative receipts remain
intact; `BACKEND-RECOVERY.json` supersedes their missing-backend conclusion.
No expected hash was changed and no approximate reconstruction was used.

Eight additional original historical IDs passed:

- The architecture, cross-machine, and retry package source-exact assertions.
- The original ladder package's deliberately retained source-drift assertion.
- The native-portfolio retained artifact verifier.
- The C38 byte-identical verifier replay.
- The ladder freeze/counterbalance verifier.
- The H6 deterministic freeze verifier.

The first five passed in isolated snapshots on local Python 3.13.5 Windows.
The final three passed on Linux Python 3.13.15 using restored source identities
and unchanged assertions; these are source compatibility replays, not claims of
the original Python 3.13.5 runtime. The three previously passing historical drift
checks were preserved and not rerun. Thus **11 of the original 21 IDs have passing
historical snapshots**, with exact dispositions in `HISTORICAL-STATUS.json`.
The published broad current-code suite result is unchanged and was not rerun.

Nine DLL-related IDs still require the recorded Windows environment.
`packages/windows-supervised-replay.zip` binds the original DLL/input identities
and a supervisor that checks Windows 10.0.19045, Python 3.13.5 x64, and NumPy 2.3.2
before execution. It retains the existing Windows Job Object supervisor's stricter
60-second per-ID limit, 2 GiB committed-memory bound, process/output caps, and
verified descendant cleanup. No substantial DLL workload ran locally.

The dependent reassessment exposed further retained-input dependencies. Their
original artifacts and four missing source identities were restored; one exact
requirements file was recovered from Git. The earlier assessment now reproduces
exactly. The full dependent assertion then reached its 6.5-second local deadline,
so it remains pending rather than being called passed.
`packages/reassessment-supervised-replay.zip` prepares only that pending ID for
the matching remote Windows runtime and original interpreter identity/path.
See `WINDOWS-REPLAY.md`. These ten pending checks need an appropriate Windows host;
the authorized Linux RunPod runs cannot supply that runtime.

## Independent Decisionmaking closure

The initial 16-cube decomposition completed 15 leaves; leaf 14 timed out. Unit
propagation within that unresolved cube identified 26 forced assignments and
233 residual clauses, compared with 627 original clauses. Four active counted
axes split only that unresolved cube into 16 children. Fifteen completed; child 2
timed out. Two further active axes split only that child into four, all of which
completed under the unchanged 30-second/2 GiB per-solver limits.

The resulting **34 disjoint terminal leaves** sum to:

```
5258021342267097931021088174763889312881000371897345385842594726515612094958755180192482713403392
```

This equals the earlier d4 count exactly. The offline verifier checked every
leaf's original CNF hash, fixed assignment, raw Ganak integer output, exit status,
and hierarchical replacement. It separately enumerated all **1,024 assignments**
to the ten split axes and verified that each belongs to exactly one terminal
cube. All split axes are counted variables; hidden witnesses were never split.
All 36 leaf solver calls, including two superseded timeouts, and 99 oracle
controls are retained. Previously completed counts were reused without rerunning
their solver workloads.

`INDEPENDENT-COUNT-CLOSURE.json` records the verified new result. This was adaptive
development on an exposed instance, and agreement is not a proof certificate.
The old published single-counter record remains immutable; this new evidence
supplies the independent confirmation. No further count retry is needed.

## Checks, execution failures, and cost

- 49 component/protocol/partition controls passed on the Linux image.
- **26 local checks** passed across execution, supervision, analysis, refinement,
  and serialization, including the two final hierarchical-refinement controls.
  These include a real Windows child/grandchild timeout cleanup test.
- Eight additional historical IDs passed as described above.
- The raw-log/cube reconciliation and all three prior seals verified. The earlier
  preparation's 13 source and 396 artifact bindings remain unchanged.
- The isolated checkout passes `git diff --check`. No commits, pushes, deployment,
  production routing change, or external publication occurred.

Attempt 001 was a no-create failure: the reused watchdog rejected a new name
prefix. The corrected controller uses its required prefix and was checked against
the unchanged validator. Attempt 004 stopped before solver installation because
JSON key sorting changed regenerated CNF unit order. A versioned wrapper recovered
the original order from the bound parent protocol; the existing frozen CNFs and
assignments stayed unchanged. Both attempts and all subsequent results remain
visible. Controller completion is not used as a substitute for scientific checks.

Six nonrefunded reservations total **$3.00 of the new $5.00 allowance**, leaving
**$2.00** available under that allowance. Including the prior $10, cumulative
reservations are $13 of $15 authorized. Five pods were created and all five were
deleted; final inventories are empty. The conservative new compute/storage
estimate is **$0.037537507647275925**, not posted billing or a reservation refund.
The prior $0.7929903217852114 estimate remains separate. `COST-AND-CLEANUP.json`
contains the per-attempt receipts and fresh final inventory check.

The implementation, bounded Linux experiments, independent count closure, and
available historical-source recovery are complete. Remaining execution is the
prepared Windows work. No new natural consumer job arose, so no consumer-use
research or integration claim was manufactured.
