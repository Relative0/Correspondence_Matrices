# Fair Linux feature-model benchmark: completed

The accepted corrected run passed **1,050/1,050 cells**, comprising **2,100 fresh
workers**, on 42 saved slices from seven histories at widths 8, 12 and 16.
All cold, warm and reloaded outputs agreed with an independent exhaustive scalar
oracle. Independent replay verified all 166 distinct saved structures. All
2,100 worker diagnostic logs were empty, and all four Linux contract tests passed.
The accepted study took 354.70 seconds (5.91 minutes).

## What the measurements show

Each number below is **baseline time divided by CM time**, calculated from
per-case medians with equal weighting across histories. Above 1 favors CM;
below 1 favors the baseline. These are descriptive results, not confidence
intervals or a universal ranking.

| Baseline | Cold first output | Warm recomputation | Fresh reload | Build/save/reload/cleanup |
| --- | ---: | ---: | ---: | ---: |
| cse | 0.7917 | 1.3560 | 0.9992 | 0.8826 |
| cnf | 0.0055 | 0.6477 | 0.0089 | 0.0086 |
| cudd_fixed | 1.2839 | 0.3952 | 1.6357 | 1.4463 |
| cudd_sift | 1.2918 | 0.3978 | 1.6358 | 1.4514 |

CM warm recomputation was 1.36 times
as fast as CSE, but its cold first-output time was
1.26 times CSE's. Fresh CM/CSE reload
was approximately equal. Direct CNF and both CUDD variants beat CM on warm
recomputation. CM beat CUDD on this adapter's charged cold/reload obligations.
These different results are why warm ratios must not substitute for lifecycle costs.

Cold measurements include per-arm dependency imports. Direct CNF needs neither
NumPy nor CUDD, so it has especially small measured cold costs on this bounded,
sparse cohort. Those large internal cold ratios are not whole-process speedups:
the parent also incurs interpreter startup, supervision and result handling.
Parent-wall medians include timed-wait exit-observation overhead and are too
coarse for interpreting the near-zero CM/CSE differences as a precise gain.

## Scope and limits

- All arms produce the same complete truth vector, not unlike scalar-count and
  vector tasks. Input begins at frozen conditioned residual CNF JSON. Full-model
  parsing, witness search and conditioning are excluded equally.
- Five counterbalanced fresh build/reload blocks; five unbatched warm
  recomputations per worker. Warm samples are not independent experimental units.
- Artifacts contain structure and explicit variable universes, never answers.
  CUDD fixed order is explicitly disabled for reordering; the sifted arm charges
  automatic reordering and final explicit sifting. Its actual graph and final
  named variable order are preserved and correctly restored.
- Serialization, first query, reload, explicit cleanup, and whole-parent wall
  are retained separately. OS file-cache state is uncontrolled.
- These are exposed historical slices, not held-out confirmation. Thirty-two
  have one satisfying assignment; the other ten have two or four. Most paired
  revisions are unchanged. The 4,096-clause admission cap excludes six large
  Linux incidence candidates; eligible hash slices retain that history.
- d4 scalar counting, full-model execution, meaningful revision reuse, and real
  consumer traces remain separate studies. This does not close every M01–M13
  qualification and does not justify changing production defaults.

## Memory and artifacts

| Arm | Build worker RSS highwater, median KiB | Serialized bundle range, bytes |
| --- | ---: | ---: |
| cm | 40384 | 388–5186 |
| cse | 36526 | 406–5115 |
| cnf | 24616 | 204–2885 |
| cudd_fixed | 44916 | 279–504 |
| cudd_sift | 44940 | 278–503 |

RSS is Linux process highwater over the entire worker lifecycle, including
imports, warm work and serialization. A pre-import highwater is also retained;
subtracting it is not interpreted as incremental peak. Bundle sizes describe
these canonical JSON adapters, not intrinsic representation compactness or
native DDDMP size. All artifacts are self-describing for the same bounded task.

## Attempts, correction, cost and cleanup

1. Unexecuted v1 preparation was superseded after input-size preflight; no
   timing informed the admission change. Its draft receipts are historical.
2. Attempt 001 (v2) produced exact results but all 840 CUDD workers emitted
   shutdown assertions. Recursive closures retained native-node references.
   It is preserved as superseded evidence, not included in accepted statistics.
3. V3 releases those references, explicitly closes every engine, charges cleanup,
   and rejects worker diagnostic output. Inputs and schedule are identical to v2;
   no timing-based tuning or reselection occurred.
4. Attempts 002 and 003 could not get a ready endpoint on the same RunPod machine;
   neither started benchmark cells. Both pods were deleted.
5. Attempt 004 requested AP-JP-1, ran the unchanged v3 bundle on another machine,
   and passed. Result retrieval was delayed after the approximately six-minute
   computation; recorded cost includes the entire allocation through deletion.

All four owned pods are now absent in both API inventories. Conservative estimated
total cost: **$0.04688**; posted billing is
unavailable. **$2.00 was reserved** across four attempts under conservative
nonrefunded reservation accounting. The authorized $5 ceiling was not needed.

## Evidence and reproduction

- Accepted package: `packages/fair-feature-model-v3.zip`; region retry has identical bytes.
- Frozen protocol and measured source: `source-v3/PROTOCOL.json` and `source-v3/`.
- Accepted raw ledger/artifacts: `attempt-004/evidence/study/`.
- Independent verification, all medians and source/file hashes: `VERIFICATION-v3.json`.
- Native tests and host/dependency receipts: `attempt-004/evidence/transport/`.
- Earlier execution: `VERIFICATION.json`, `V2-DISPOSITION.json`, and prior attempt directories.
- Budget and fresh cleanup check: `COST-AND-CLEANUP.json`.

Verification was run with the project virtualenv against the frozen v3 verifier:

```text
python -X utf8 -B scripts/cm_fair_feature_model_verify.py --output ../attempt-004/evidence/study --protocol PROTOCOL.json --destination ../VERIFICATION-v3.json
```

No production source defaults, commits, pushes, or website publication were made.
The root's 31 pre-existing tracked modifications remain unrelated and untouched.

The next useful step is a concise website update explaining these separate cold,
warm and reload results and preserving the sparse-cohort limitation. Further
compute should wait for a materially different consumer workload or reuse question.
