# CM scalar research continuation — 11 September 2026

Two separate opt-in APIs now support broader exact scalar queries: support-factorized counting across all existing Boolean operators, and affine constraint counting over GF(2). Profiling also led to indexed fixed-variable validation. Existing dispatch, full-output contracts and three earlier sealed audits remain intact. Across three completed RunPod attempts, **3,744 timing cells, 33,696 cold/warm query assertions and 117 fresh-process memory checks passed**. The final source passed **330 regular tests plus four subtests**. All 13 public matrices were checked against native FLINT, and the M4RI control passed its 15 upstream tests plus 432 random-context and three ABI guard checks, repeated after the binding fix.

The largest gains occur when a scalar answer avoids a complete truth vector. They are general Boolean/algebraic improvements available through raw-expression and CM ingress, not evidence of a new CM-specific complexity result or production adoption. All three pods were terminated and both API inventories verified empty. The conservative elapsed-rate cost estimate is **$0.026**, with **$0.54 reserved** against the renewed **$5** authorization; billing records have not yet posted.

## Execution map and measured bottlenecks

The scalar boundary now has these explicit alternatives:

| Path | Preparation and query behavior | Main cost exposed here |
| --- | --- | --- |
| Current CSE packed control | Decode expression DAG → compile CSE flat program → bind improved positional masks → execute → bit count → JSON scalar delivery | Building and traversing a complete live-support truth vector, even though only its count is needed |
| Existing AND-only plan | Decode/compile → group conjunction operands by overlapping support → packed component counts → multiply | An OR/XOR/mixed root can leave a wide packed component |
| New `FactorizedCountPlan` | Decode/compile → calculate supports → group overlap → exact zero/one arithmetic with packed fallback | Small-input preparation overhead; exponential packed work remains for inseparable components |
| New `AffineConstraintPlan` | Validate packed rows, or recognize affine conjuncts from expression/CM → substitute fixed values → packed elimination → consistency/rank → integer count | Input conversion and context handling can exceed elimination; CM ingress is material |
| Native controls | CUDD natural/grouped/dynamic ordering; FLINT dense construction and residual rank/augmented rank | Symbolic preparation and ordering, or dense conversion and matrix construction |

There is no implicit selector. The caller selects a scalar contract. Complete vectors still require work proportional to their exponential output size. Reused plans retain structure, while query bindings and elimination workspaces are private to each call. The [API guide](../../research/CM_SCALAR_QUERY_APIS_2026_09_11.md) documents exact semantics, refusal rules and memory-accounting limits.

## Prospective factorized-count panel

Sixteen synthetic fixtures cover OR, XOR, mixed operators and an inseparable cycle at development widths 12/16 and untouched confirmation widths 22/24. Every fixture remains in the results. Nine alternating-order repetitions compare seven arms at q1 and q8. The packed incumbent uses the improved positional mask builder with a 96 MiB admission budget; it is not the old NumPy mask implementation. All resident totals charge serialized ingress, conversion, construction, binding, scalar delivery and release. Warm batches are separate.

Representative n24 medians, milliseconds:

| Fixture / requests | CSE packed | AND-only | Factorized expression | Factorized CM | Fastest measured CUDD cold arm |
| --- | ---: | ---: | ---: | ---: | ---: |
| OR / 1 | 101.817 | 102.348 | **0.560** | 1.011 | 10.691 |
| XOR / 1 | 102.342 | 104.029 | **0.578** | 1.056 | 9.521 |
| Mixed / 1 | 104.684 | 106.097 | **0.598** | 1.058 | 10.885 |
| Inseparable cycle / 1 | 127.608 | 128.152 | 128.482 | 132.458 | **9.483** |
| OR / 8 | 24.630 | 24.967 | **0.782** | 1.263 | 13.239 |

The OR q1 paired geometric speedup over CSE is **188.10×**, with a paired bootstrap 95% interval **178.55–197.47×**. Ratios of medians differ from paired geometric ratios. q8 fixes three variables in each request, so its smaller live widths can make the batch cheaper than one unrestricted q1 request; these are different query shapes, not a throughput scaling claim.

Negative results matter: factorized expression counting loses in 16 of the 32 case/request combinations, mostly small fixtures and cycle controls. Its worst paired ratio is 0.753×. It also does not dominate prepared symbolic reuse: on n24 OR q8, warm factorized queries take 0.283 ms versus 0.130 ms for grouped CUDD. The grouped order uses known fixture grouping, and the dynamic arm charges an explicit reorder. These are three useful controls, not a claim to have found optimal orders.

Fresh-child OR q1 memory/time: CSE **113.38 MiB / 310.93 ms**, factorized expression **37.96 MiB / 196.46 ms**. The resident gain is much larger than the process-lifetime gain because interpreter/library startup remains. The cycle fallback retains approximately 147 MiB and gives no memory improvement. Linux `/proc/self/status` VmHWM is an approximate process high-water mark, including interpreter/libraries; it is not an exact allocation budget.

## Affine query corpus and initial controls

The source rule was fixed before downloads/timing: GNU Radio commit `aee9fd3f79389c4282a98e8d62c8405c73fd91df`, all `gr-fec/ldpc_alist/n_*.alist` except generator-matrix files. All 13 admitted matrices passed both-direction alist validation and eight partial-assignment comparisons against native FLINT. The lexicographically last file at each distinct column dimension supplies eight timing cases, spanning 100–1,800 variables. Source URLs, hashes and upstream license are retained in `CORPUS.json` and `corpus/`.

These are public coding matrices, with derived exact codeword/erasure-context counts. They are not captured decoder requests or a decoder benchmark. The largest matrix has 898 independent constraints and 902 free dimensions, giving exactly `2**902` unrestricted solutions. Complete truth-vector enumeration is outside the width-24 guard; native algebra is the task-matched reference.

Largest-case medians, milliseconds:

| Requests | Packed rows | Expression ingress | CM ingress | Native dense FLINT |
| --- | ---: | ---: | ---: | ---: |
| 1 | **12.493** | 57.851 | 208.805 | 559.514 |
| 8 | **104.366** | 153.072 | 307.029 | 3,715.531 |

Packed rows beat FLINT in all 16 public case/request combinations; the q1 largest-case paired ratio is 44.04×, interval 43.09–44.85×. This alone does not establish a win over specialized packed binary algebra. Expression ingress loses on the smallest q1 case, and CM ingress loses in five public combinations. Reconstructing a large CM for a scalar algebraic query can erase much of the benefit; reuse or direct row ingress is a distinct, cheaper contract.

The q8 affine contexts include unrestricted, fully fixed zero/one, and deterministic partially fixed assignments at several densities. Contradictions and consistency are checked exactly. Largest-case fresh-child peak memory is 38.82 MiB for packed rows and 98.18 MiB for FLINT; lifecycle medians are 211.04 ms and 820.09 ms respectively.

## Stronger native control: the FLINT gain is not a universal native win

M4RI 20240729 was built from a pinned upstream source archive on a separate EPYC 7702P host (`22jfq9er60xf`). Its 15 upstream tests passed. A bounded packed-byte C adapter supplied native rank and augmented-rank checks, including conversion, matrix construction and release. This is a serial research control, not a promoted production backend.

On the same eight previously selected matrices, 432 additional timing cells and 3,888 cold/warm query outputs were exact. M4RI was faster than Python packed rows in only **5 of 16** case/request combinations, by at most **1.14×** in ratios of medians. On the largest matrix, q1 medians were **11.872 ms M4RI vs 12.969 ms Python**, but q8 was **127.539 ms M4RI vs 108.658 ms Python**. Both used about 38.16 MiB in fresh children. Therefore the earlier 44× FLINT comparison principally supports avoiding that dense input/conversion path; it does not justify a native-backend switch. Repeated corpus use here is explicitly diagnostic, not held-out confirmation.

## Implemented follow-through: eliminate repeated basis scans

Separate profiles found `_fixed` taking 81 ms in Python's 110 ms of count calls and 103 ms in M4RI's 155 ms of count calls for the largest q8 case. It checked each fixed name by searching a tuple of all basis names. The affine plan already had a name-to-position dictionary, so the final implementation validates through that dictionary with the same Boolean-value and unknown-variable checks. Packed elimination and basis order are unchanged. The original source is preserved byte-for-byte in `revisions/pre-binding/` and in both earlier payloads.

The ablation compares the exact original Python source, current indexed Python source, original native control and an equally indexed native control. It includes all eight public cases plus fresh synthetic 1,024/2,048-variable fixtures, with 720 prospective cells and 6,480 cold/warm exact outputs. On the EPYC 7713 host, q8 medians were:

| Case | Original Python | Indexed Python | Original M4RI | Indexed M4RI |
| --- | ---: | ---: | ---: | ---: |
| Public 1,800 variables | 103.910 ms | **28.962 ms** | 114.458 ms | 41.435 ms |
| Fresh synthetic 1,024 | 47.797 ms | **21.004 ms** | 50.382 ms | 23.665 ms |
| Fresh synthetic 2,048 | 151.736 ms | **54.442 ms** | 158.272 ms | 62.556 ms |

The public Python paired gain is **3.583×**, interval **3.567–3.599×**. Fresh n2048 confirmation gives **2.742×**, interval **2.647–2.809×**. Unrestricted q1 requests do not exercise the expensive name checks and show approximately unchanged performance, including small noise-level regressions. Current Python warm q8 is 13.067 ms on the public n1800 case, versus 87.735 ms previously. Native indexed validation benefits too; Python still wins these measured mixed-context batches.

Fresh n2048 q8 process lifetime improves from **361.27 ms to 271.22 ms**, with peak memory effectively unchanged at **39.75–39.77 MiB**. The full 330-test/four-subtest regression suite passed again on the final source, along with all public-corpus and native checks. Within-host uncertainty is retained in `BINDING-PAIRED-COMPARISONS.json`; these experiments do not establish universal hardware or workload portability.

## Ranked transfers and remaining research gates

| Priority | Opportunity / code | Evidence and applicability | Tradeoff or next activation condition |
| --- | --- | --- | --- |
| 1 | Explicit factorized scalar counts — `cmbench/backends/factorized_counts.py` | Validated large gains through expression and CM ingress on disjoint OR/XOR/mixed structures | Keep opt-in. Admit a real hierarchical count consumer; small or inseparable inputs can lose. |
| 2 | Explicit affine counts and indexed validation — `cmbench/backends/affine_constraints.py` | Exact public-matrix task; native FLINT/M4RI controls; fresh confirmation of the validation fix | Charge ingress. M4RI does not dominate the mixed batches, so keep native integration experimental. No general ANF screening claim. |
| 3 | Reuse scalar plans at the consumer boundary | Warm measurements separate preparation from repeated queries | A real request lifetime and retained-memory trace are required before cache/routing changes. |
| 4 | Tree-decomposition or richer knowledge compilation | Published theory handles useful constraint families beyond CNF | Requires a low-width workload and conversion budget. The present support arithmetic is not a d-DNNF/CFLOBDD implementation. |
| 5 | Incremental revisions / hardware changed cones / compact keys | Earlier activation/profile gates remain negative | Need independently admitted active revision traces or a demonstrated preparation bottleneck; do not rerun unchanged failed candidates. |
| 6 | Native batching / GPU / threads / automatic selector | Earlier native q96 gate missed 1.10×; these scalar tasks now avoid much of the expansion | No second-host promotion of the failed batch candidate. Require a large admitted task that amortizes transfer/launch and a validated selection signal. |

Earlier packed streaming and byte-budgeted cache implementations remain available with their sealed evidence. The sink/cancellation work from the preceding campaign is already complete. New consumer admission, rather than more synthetic tuning, is the next prerequisite for those facilities. Other prior rejections are preserved in the [research dispositions](../../research/CM_CONTINUATION_RESEARCH_DISPOSITIONS_2026_09_11.md).

## Sources and transfer limits

[Compilation and Fast Model Counting beyond CNF](https://arxiv.org/abs/2502.00434) establishes useful compilation/counting results for constraint families including parity, while exposing treewidth and representation-size limitations. It motivates the query boundary; we do not implement its full compiler or claim its bounds for arbitrary CM inputs.

[GNU Radio's parity-check documentation](https://wiki.gnuradio.org/index.php?title=LDPC_Parity_Check_Matrix) and the [pinned matrix directory](https://github.com/gnuradio/gnuradio/tree/aee9fd3f79389c4282a98e8d62c8405c73fd91df/gr-fec/ldpc_alist) establish the corpus provenance. [python-flint's nmod_mat reference](https://python-flint.readthedocs.io/en/latest/nmod_mat.html) supplies the native prime-modulus rank interface; modulus 2 is used here. [The dd implementation](https://github.com/tulip-control/dd) and [CUDD's manual source](https://github.com/johnyf/cudd/blob/main/doc/cudd.tex.in) document the symbolic controls and reordering facilities.

The stronger packed-native extension follows [M4RI's implementation](https://github.com/malb/m4ri) and [Efficient Dense Gaussian Elimination over the Finite Field with Two Elements](https://arxiv.org/abs/1111.6549). Its separate protocol identifies it as a post-panel diagnostic on an already consumed corpus.

## Reproduction and audit boundaries

The initial pod used two allocated vCPUs and 8 GB RAM on an AMD EPYC 7713 host, machine `52izyrj03ple`. Host-visible core counts are not the allocation. The pinned Python 3.13.15 Bookworm image, dependency hashes, placement, thread limits and install receipts are preserved with the evidence. Nine within-host repetitions do not establish cross-hardware portability.

Local short correctness command: `.venv\Scripts\python.exe -B -m pytest tests/test_scalar_research.py -q -p no:cacheprovider`. Heavy commands and exact source closure are in each uploaded bundle's `COMMANDS.json` and `SOURCE_MANIFEST.json`. The original source is available even if future workspace edits differ. Do not overwrite this campaign to rerun it; replay the frozen payload in a new audit with its own explicit budget ledger and owned-resource cleanup.

All earlier audit artifacts and owned source hashes were rechecked in `PRIOR-AUDITS-VERIFIED.json`: 54 + 101 + 335 artifacts unchanged. `LOCAL-EVIDENCE-VERIFICATION.json` reconstructs all three payload/evidence identities, schedules, output agreements and version differences. The current affine file intentionally differs from the first two payloads; the third payload matches the current implementation. Unrelated website/test edits and the earlier mask-builder change remain in the dirty worktree; they are not attributed to this campaign. No commits, pushes or publication were performed.

All three paid attempts completed on their first run. Two initial local guard-test examples were corrected after they proved decomposable under flattening; there were no remote test failures. Remaining work is gated by real consumer/session admission or a materially new workload, as listed above. No default integration, hardware routing or repeated tuning of closed candidates is warranted by this evidence alone.
