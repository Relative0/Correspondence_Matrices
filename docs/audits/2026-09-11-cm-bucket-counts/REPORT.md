# Exact counting across overlapping CNF constraints

Implemented and validated two opt-in counters that address the preceding scalar audit's remaining low-width constraint opportunity: bounded Python bucket elimination and exact NumPy object-array execution. Min-fill admitted **10 of 11 full public CNFs**, including models with up to 176 declared variables. Arrays substantially improve larger-table queries, but lose on many narrow inputs and do not displace native CUDD generally. The default execution paths remain unchanged.

Both RunPod attempts completed without a remote failure or timeout. The final suite passed **386 tests plus four subtests**. All **6,858 scheduled cells** were reconstructed: 5,616 completed and 1,242 explicit resource refusals. **50,544 measured cold/warm outputs** matched independent references; 168 fresh memory children supplied additional checks. Four earlier audits, containing 681 artifacts and their owned sources, remain unchanged.

## Mechanism and measured bottleneck

| Path | Preparation → query → delivery | Consequence |
| --- | --- | --- |
| Existing CSE/factorized controls | Compile Boolean program → allocate/evaluate packed live support → bit count → JSON integer | An inseparable component still requires exponential packed work even for a scalar result. |
| `BucketCNFCountPlan` | Parse full CNF / compile syntactic CM CNF → propagate units → select bounded elimination schedule → exact sum-product factors → JSON integer | Work follows the chosen bucket widths; overlap alone no longer forces a full-support vector. Python projection loops can dominate. |
| `NumpyBucketCNFCountPlan` | Build the same plan → admit/convert read-only object arrays → broadcast/multiply/reduce private factors → JSON integer | Removes per-assignment Python projection loops; retains arbitrary-precision integers. Conversion and array calls can lose on small factors. |
| Native CUDD | Declare all axes → build raw CNF under natural or dynamic order → restrict → exact integer traversal → JSON integer | Strong compact count control; ordering affects both construction and prepared query cost. |

The transfer follows [Dechter's bucket-elimination framework](https://www.sciencedirect.com/science/article/pii/S0004370299000594): combine factors mentioning a variable, then sum that variable out. Min-fill is a bounded heuristic, not an optimal-width solver. This is a general constraint-counting technique made accessible through CM ingress, not a CM-specific asymptotic advantage or a complete-vector optimization.

A short Windows profile of public printer model09 found 0.129 seconds in count calls, including 0.092 seconds in projection sums under profiler overhead. That diagnosed a concrete follow-up; those profiled times are not Linux benchmark results. [NumPy broadcasting](https://numpy.org/doc/2.3/user/basics.broadcasting.html) supplies aligned factor multiplication, and [Fortran-order reshape](https://numpy.org/doc/2.3/reference/generated/numpy.reshape.html) preserves the least-significant-bit row convention. Object entries keep Python integers, including intermediate values above 64 bits; this is not a floating-point or SIMD integer approximation.

Both plans preserve forced and unused-variable accounting, fixed contexts, basis ordering, empty/contradictory clauses and private query scratch. The complete base schedule is admitted before allocating count tables. Arrays add a separate conservative entry budget before array conversion; base-plan allocation has already passed its own guard. Entry/work limits are not RSS limits or aggregate concurrent-service bounds. The [API guide](../../research/CM_BUCKET_COUNT_API_2026_09_11.md) specifies these contracts and refusal behavior.

## Corpus and prospective comparisons

The public source is [SoftVarE-Group's feature-model benchmark](https://github.com/SoftVarE-Group/feature-model-benchmark/tree/afa60ee2c836e7bdc4068e0f4f128ea31158d2ad). The rule was recorded before downloads: smallest CNF file per domain/system, then the first 12 systems ordered by file size and path. Strict admission required 1–512 variables and at most 3,000 clauses. One zero-variable conversion was excluded; the two-variable forced model01 remains an explicit degenerate control. Corpus URLs, hashes, candidate metadata and upstream MIT license are retained. This small-file cohort is not representative of the repository.

Counts cover **all declared CNF variables**, including auxiliaries and unused variables. They are not claimed to be projected feature-product counts. Inputs were not sliced. This closes the earlier full-CNF feasibility gap without assuming a consumer's projection contract.

The first panel combines 11 public models with 18 synthetic cycle, band and dense-width controls. The n22/n24 equality-cycle functions were previously consumed negative controls; they are not fresh functions. The array extension retains all 29 cases as diagnostics and adds six predefined complemented exclusion-band fixtures: n28/48/96 crossed with distances 4/8. These are new formulas within one narrow family, not six independent application domains. Analytic cycle/dense counts and an exclusion recurrence supplement the independent CUDD oracle.

Both runs use q1 unrestricted and q8 seeded contexts fixing up to three distinct variables, nine alternating paired repetitions, cold parse/convert/plan/query/deliver/release totals and separate warm batches. Contradictions are retained. q8 changes live constraints as well as batch size, so these are not pure throughput-scaling measurements. Each case has a fresh process, a 3 GiB address-space bound and a 180-second timeout. Both native natural and dynamic CUDD are retained; the follow-up declares natural CUDD as its baseline. The first panel's stored summaries use CSE at n≤24 and dynamic CUDD otherwise, so its dynamic-relative ratios must not be read as superiority to every native ordering.

Campaign bounds are width14, table/work262144 and two million ordering pair checks; the array bound is another 262144 entries. No limit was raised to admit a failed fixture. All six dense fixtures and all three distance8 fresh cases are refused rather than omitted; exact reasons remain per cell. Native CUDD completes these controls.

## Initial algorithm result

On n24 band constraints, cold medians were **114.561 ms CSE**, **0.760 ms Python min-fill**, **2.046 ms CM ingress**, and **1.429 ms natural CUDD**. The Python-to-CSE paired gain was **152.19×**, 95% paired-bootstrap interval **150.45–154.04×**. Warm queries were 0.187 ms Python versus 0.122 ms natural CUDD. Thus avoiding full expansion wins strongly against packed scalar counting, while prepared native reuse remains strong.

The n24 equality cycle changes the earlier inseparable-fallback outcome: Python min-fill cold 0.756 ms versus CSE109.446 ms and natural CUDD1.411 ms. This reused negative control demonstrates the different mechanism, not independent application validation. Dense n24 constraints exceed bucket admission; CUDD natural takes 3.525 ms while CSE takes 483.686 ms. Wider support alone does not justify a bucket backend.

Natural bucket ordering admits only two public models. Min-fill and CM ingress admit ten, with maximum bucket widths 0–12. Model08 is refused because an input clause exceeds width14. The following follow-up table includes every admitted public input and its refusal, with cold and warm medians in milliseconds. All columns come from the same second-host run.

| ID / system | Variables | Bucket width | Python cold | Arrays cold / warm | CUDD natural cold / warm |
| --- | ---: | ---: | ---: | ---: | ---: |
| 01 BusyBox (forced) | 2 | 0 | 0.062 | 0.069 / 0.008 | 0.849 / 0.028 |
| 02 Routefinding | 103 | 4 | 3.348 | 3.675 / 0.437 | 2.130 / 0.237 |
| 03 xtext | 137 | 2 | 7.380 | 8.563 / 1.034 | 3.622 / 0.699 |
| 04 Soletta | 99 | 6 | 8.380 | 8.230 / 0.911 | 9.074 / 1.922 |
| 05 e-shop | 173 | 2 | 7.854 | 8.453 / 0.981 | 4.352 / 0.479 |
| 06 Bank | 176 | 10 | 20.929 | 15.161 / 1.405 | 3.301 / 0.449 |
| 07 Subsea control | 145 | 8 | 27.424 | 19.672 / 1.953 | 6.591 / 0.953 |
| 08 Decisional | 142 | — | refused | refused | 162.185 / 112.414 |
| 09 Printer | 172 | 12 | 48.103 | 25.431 / 1.496 | 4.024 / 0.426 |
| 10 FRSCS | 158 | 11 | 49.834 | 27.530 / 2.778 | 44.454 / 15.233 |
| 11 CVE | 108 | 11 | 30.327 | 13.568 / 2.070 | 4.094 / 0.629 |

## Array ablation, regressions and native comparison

Public printer model09 q8 improves from **121.169 ms Python to 29.762 ms arrays**, paired **4.072×** (95% interval **4.031–4.129×**). Its unrestricted warm query improves from **24.492 to 1.496 ms**, paired **16.32×** (16.05–16.63×). Preparation still dominates its array cold total: 23.781 of 25.431 ms. Natural CUDD is much faster there, at 4.024 ms cold and 0.426 ms warm q1.

Fresh n96 distance4 q8 confirms the array mechanism within a new structured fixture: **70.623 → 33.474 ms**, paired **2.117×** (2.094–2.152×). Natural CUDD still takes only 16.602 ms. Distance8 fixtures at every new width are refused by the work guard and remain in the accounting.

Across the 50 admitted case/query comparisons, arrays beat Python in 18 paired point estimates and lose in 32; 31 losses have intervals wholly below1. The worst ratio is **0.752×** on public model03 q8. Even n24 band regresses from **0.787 to 0.921 ms** cold and **0.196 to 0.231 ms** warm. Array execution is not a universal improvement, and no threshold selector is inferred from this panel.

Arrays beat natural CUDD in only six of the twenty admitted public case/query comparisons: two each for degenerate model01, model04 and model10. Model10 q8 is 38.166 ms arrays versus 67.232 ms natural CUDD; CM array ingress takes 56.808 ms. However, dynamic CUDD's model10 warm q1 is 2.724 ms versus array2.778 ms, while its cold build is expensive. Selecting only a favorable order or lifecycle would overstate the result. The public corpus was already consumed before the ablation and remains diagnostic.

Fresh-process measurements are smaller gains than resident kernel ratios. For printer model09, Python and arrays use approximately **37.59/37.58 MiB** peak process memory, while total child lifetime changes **204.82 → 183.24 ms**. Natural CUDD uses **57.07 MiB / 277.49 ms** in that fresh-child measurement, despite its lower resident latency. This includes interpreter/import costs and is not a pure algorithm-memory comparison. Memory comes from Linux `/proc` high-water marks (KiB converted to bytes), includes libraries, and does not establish retained-service or concurrent peak memory. Full maximum-observed timings are retained in `ARRAY-ANALYSIS.json`; nine repetitions do not estimate production service tails.

## Validation, lineage and cost

Tests include randomized full partial-assignment enumeration against brute force, expression/CM ingress, units/constants, arbitrary basis order, connected-factor counts above machine precision, unknown/invalid fixed values, concurrent read calls and preallocation refusal. The native helper traverses [dd/CUDD](https://github.com/tulip-control/dd) with explicit complemented-edge accounting and exact Python arithmetic, avoiding floating-point rounding such as `2**100-1`.

Initial correctness: 368 tests plus four subtests. Final correctness: 386 plus four, no failures/skips. Both frozen payloads and all extracted result members match hashes; schedules, exact outputs, timing arithmetic and memory checks were reconstructed locally by `scripts/cm_bucket_evidence_verify.py`. The original and follow-up sources remain unchanged after their respective freezes. One local array test initially used unsupported expression variable names; its fixture was corrected. A final read-only billing parser was adjusted for the API's `records` wrapper. Neither required a paid rerun; both remote attempts completed on their first run.

The two RunPod placements were separate EPYC9654 machines, `vgo3kozfa8jr` and `9f97iy6mki9m`, each allocated two vCPUs and 8 GB RAM, with library thread limits1. Host-visible cores/RAM are not the allocation. The image is pinned Python3.13.15 Bookworm; NumPy2.3.2 and dd0.6.0 wheels are hash-bound. These paired within-host comparisons do not establish broader hardware portability. Remote placement receipts confirm no API credential was present on either pod.

Both pods were deleted and both API inventories rechecked empty. New elapsed-rate cost estimates, including the controller's storage margin, total **$0.012667**. Carrying the preceding scalar campaign forward gives **$0.038642 estimated cost** and **$0.90 cumulative reservations** against the same renewed **$5 authorization**. Billing queries returned no owned records yet; this is not a zero-cost invoice. See `COST-AND-CLEANUP.json` and per-attempt ownership/watchdog receipts.

Reproduction: local short checks use `.venv\Scripts\python.exe -B -m pytest tests/test_bucket_counts.py tests/test_bucket_numpy.py -q -p no:cacheprovider`. Full Linux commands, dependencies, inputs and source manifests are in `payload.zip` and `NUMPY-payload.zip`. Read-only reconstruction uses `.venv\Scripts\python.exe -B -m scripts.cm_bucket_evidence_verify`. Replay paid workloads only into a new audit/attempt with the existing budget and ownership controls; do not overwrite frozen evidence.

`FINAL-MANIFEST.json` seals this audit's artifacts, owned sources, prior-manifest identities and closeout receipts. Git status/diff review shows the same 15 previously modified tracked files; this continuation adds separate untracked files. Git reported an inaccessible user-level ignore file, while both status and diff inspection completed. No unrelated tracked change is attributed to this work.

## Ranked remaining work

| Priority | Disposition | Activation condition |
| --- | --- | --- |
| 1 | Retain bounded Python and array count APIs as explicit options. The overlapping-CNF implementation branch is complete. | A real count/existence consumer, declared basis/projection contract, limits and request lifetime; compare its end-to-end behavior with both native orders. |
| 2 | Preserve factorized/affine plans, streaming sinks and bounded caches with their earlier evidence. | An actual service trace exposing reuse, cache misses, invalidation, I/O or simultaneous workspace costs. |
| 3 | Richer compilation and projected counting remain hypotheses. | An independently selected workload and explicit smaller-output contract showing headroom beyond the tested native controls. |
| 4 | Earlier incremental, hardware-cone, rewrite, batching and router gates remain closed. | Materially different admitted workloads or mechanisms; no repeated threshold tuning of failed candidates. |

The [updated remaining-work ledger](../../research/CM_REMAINING_RESEARCH_GATES_2026_09_11.md) carries these prerequisites forward. No commits, pushes, publication, automatic routing or background cloud work were performed. Unrelated website/test edits and the earlier mask-builder change remain in the existing dirty worktree.
