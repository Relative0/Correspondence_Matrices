# SymPy/CM development-gain gate: no-go

No Y02--Y05 lane demonstrates a **correctly attributed** CM development gain of at least 5% in caller-observed total-session time. No confirmation corpus was frozen or timed.

## Instance-level results

Each frozen case/output contract is one independent unit. The three repetitions are collapsed to a within-instance median before paired ratios and exact paired-instance bootstrap intervals are computed. Candidate/incumbent ratios below 0.95 pass the raw point threshold; they do not by themselves establish CM attribution.

| Family/task | Candidate | Incumbent | Instances | Total-session ratio | 95% instance bootstrap | Raw 5% point gate | Attributed |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| Y02 / `complete_relation` | `cm_packed` | `sympy_truth_table` | 4 | 1.0384 | 0.9203--1.1767 | fail | no |
| Y03 / `assignment_batch` | `cm_ir_batch` | `sympy_lambdify_cse_off` | 4 | 0.6923 | 0.6160--0.7744 | pass | no |
| Y03 / `assignment_batch` | `cm_ir_batch` | `sympy_lambdify_cse_on` | 4 | 0.7043 | 0.5526--0.8004 | pass | no |
| Y04 / `sat_status` | `cm_packed_sat` | `sympy_satisfiable` | 4 | 0.9383 | 0.9204--0.9616 | pass | no |
| Y04 / `sat_status` | `cm_packed_sat` | `pysat_tseitin` | 4 | 0.9076 | 0.8443--0.9756 | pass | no |
| Y04 / `equivalence_status` | `cm_packed_equivalence` | `sympy_difference_sat` | 4 | 0.9942 | 0.9743--1.0287 | fail | no |
| Y04 / `equivalence_status` | `cm_packed_equivalence` | `pysat_tseitin_miter` | 4 | 0.9843 | 0.9107--1.0629 | fail | no |
| Y05 / `simplified_expression` | `cm_truth_sympy_minimizer` | `sympy_simplify_default` | 6 | 0.9129 | 0.7540--1.0911 | pass | no |
| Y05 / `simplified_expression` | `cm_truth_sympy_minimizer` | `sympy_simplify_forced` | 6 | 1.0073 | 0.9183--1.1187 | fail | no |

## Contract and fairness audit

- Output accounting: all 186 cells completed and matched their exact semantic oracle; Y02 fully consumed the generator, Y03 delivered every assignment answer, Y04 delivered exact Boolean statuses with validated witnesses, and Y05 delivered complete equivalent expressions with quality metrics.
- Preparation/caching: every cell used a fresh process, all compared runtimes were preloaded before the worker task timer, task preparation/compilation was charged, and cross-cell caches were unavailable. Caller totals include startup, imports, transport, and shutdown.
- Failure accounting: 186 ok, zero mismatch, timeout, error, or not-run results. The executor had cell/study/output limits, but the completed run had **no enforced hard memory ceiling**.
- Ordering: arms and their three repetitions were run in fixed blocks, not counterbalanced. This is retained as a design limitation rather than repaired with post-hoc timing choices.
- Independence: repetitions measure timing variation only. Effective sample sizes are four cases for Y02/Y03/Y04 and six case-form contracts for Y05.

## Attribution decision

Some raw point comparisons clear 5%, notably Y03 assignment batches and parts of Y04 SAT. They are not CM-specific gains: each candidate changes both representation and evaluator. The development study contains no raw-AST or structural-CSE input running through the same batch/packed evaluator, and no direct-versus-CM ingress ablation. Y04 additionally compares explicit enumeration with DPLL/CDCL-style solving; Y05 compares different simplification pipelines. Those are algorithm/comparator differences, not isolated CM contributions.

Because no lane satisfies both the 5% total-session gate and the attribution gate, the correct decision is **no-go and stop**. Creating fresh heldout inputs would spend the confirmation reserve without a qualifying development mechanism, so no confirmation corpus, acceptance test, or new timing run was created.

## Provenance

Review-plan SHA-256: `67ccb6416ea503a4fd0514e6487d21633040fbfc78bf7c23791e260444e41249`. Verified source-binding SHA-256: `64760eeff78b53b3556b3409737b6bfc6bd4ffd80949b1a026728247aa77b693`. The sealed source audit and its historical evidence remain unchanged.
