# Exact descriptor-first admission for a bounded Boolean-decomposition artifact portfolio

**Working software note — 2026-09-16**  
**Publication status:** not submitted, peer reviewed, or published

## Abstract

This note describes an implementation optimization in an exact Boolean-function
analysis pipeline. The analyzer enumerates a bounded set of variable partitions
and recognizes four artifact families: disjoint ANF/XOR components, GF(2)-rank
factors, cofactor-block factors, and binary Kronecker factors. The earlier C15
implementation repeatedly laid out a partitioned truth matrix in three artifact
constructors and strictly admitted and reconstructed every valid artifact. The
C16 implementation shares one layout across the partition-based constructors,
constructs and canonically orders exact descriptors for every candidate, and
strictly admits and reconstructs only a bounded leading set.

The implementation preserves the canonical best artifact selected by C15 within
the same enumerated portfolio and objective. A materialization budget of one is
sufficient for winner preservation; the historical value four retains additional
diagnostic artifacts and is not a theoretical constant. On the frozen 40-case
Windows cohort, C16 was 3.5501× faster in analysis and 3.5453× faster over the
whole measured path than the project’s C15 control. A corrected Linux replay
measured 3.1819× and 3.1779×, respectively. These are internal before/after
results. No benchmark against a published decomposition system has been run.

A prospectively frozen C41 ablation over the 20 C40 vectors found that repeating
partition layout was 1.7329× as slow as C16 and eagerly admitting/reconstructing
all unique descriptors was 3.5491× as slow. Replacing bulk descriptor
sorting/deduplication with a linear minimum was 6.76% lower time, while omitting
in-lane strict admission/reconstruction was 2.55% lower time. Every lane selected
the byte-identical artifact and passed post-timing exact reconstruction; these
host-specific ratios are not additive shares of the historical speedup.

A retrospective C21 experiment compared seven proposal and representation paths
over 96 LogikBench cones. Proposal order did not reduce work because every tested
path retained complete descriptor evaluation. This is an empirical result about
the tested completion procedure, not a lower bound on exact decomposition and not
a theorem against branch-and-bound, dominance pruning, or learned guidance.

## 1. Contribution and claim boundary

The strongest defensible contribution is:

> We present and evaluate an exact implementation optimization for a bounded
> Boolean-decomposition artifact portfolio. Sharing partition layouts and
> deferring strict artifact admission and complete reconstruction preserves the
> canonical best artifact selected by our exhaustive implementation. On the
> frozen C16 workload, the screened implementation achieved aggregate whole-path
> speedups of 3.545× on Windows and 3.178× in a corrected Linux confirmation. A
> retrospective C21 study found little benefit from the tested proposal methods
> when they retained complete descriptor evaluation.

The work does not establish a new general Boolean functional-decomposition
theorem, a complete decomposition system, or superiority over published tools.
The contribution is best described as an exact software workflow and its
benchmark evidence.

## 2. Candidate universe and objective

For an input truth vector and a bounded deterministic partition set, the analyzer
recognizes:

1. **ANF-component/XOR artifacts.** Disconnected components of the ANF
   interaction graph are represented as a disjoint XOR composition.
2. **GF(2)-rank artifacts.** A partitioned truth matrix is represented by basis
   rows and row coefficients when that factor payload is smaller than the full
   matrix.
3. **Cofactor-block artifacts.** Equal or complemented row or column patterns are
   represented by canonical representatives and references.
4. **Kronecker artifacts.** A matrix whose blocks are zero or one common nonzero
   block is represented by two binary factors.

The objective key is

\[
(\text{factor bits},\ \text{kind},\ \text{row variables},\ \text{artifact digest}).
\]

“Best” in this note always means the minimum under that key within the declared
partition bound and these four artifact families. It does not mean the globally
smallest Boolean circuit, formula, ACD network, or decomposition over all
representations.

## 3. C15 and C16 workflows

### 3.1 C15 control

For every enumerated partition, C15 calls the rank, cofactor, and Kronecker
artifact constructors separately. Each constructor repeats the truth-matrix
layout. Every valid candidate is converted to a canonical artifact document,
strictly validated, reconstructed to the complete source truth vector, and kept
for final deterministic selection. The optional XOR artifact is constructed on a
separate path.

### 3.2 C16 descriptor-first admission

C16 performs the following steps:

1. lay out each partitioned truth matrix once;
2. run all three partition-based recognizers on that shared layout;
3. store each exact candidate’s complete kind-specific factor payload in a
   descriptor;
4. compute canonical descriptor documents and digests for deduplication and
   deterministic ordering;
5. strictly admit and completely reconstruct only the leading bounded set; and
6. compare the admitted candidates with the optional separately constructed XOR
   artifact.

The descriptors are not payload-free signatures. Rank descriptors contain basis
rows and coefficients, cofactor descriptors contain representatives and
references, and Kronecker descriptors contain both factors. Every descriptor is
canonically hashed before the leading set is chosen. The deferred work is strict
artifact admission, associated document validation/copying, and complete truth
reconstruction.

## 4. Winner-preservation argument

Let \(D\) be the complete set of unique partition-derived descriptors produced by
the C16 screen, and let

\[
d_1 < d_2 < \cdots < d_m
\]

be their order under the complete artifact-selection key. Let \(x\) be the
optional XOR artifact. C15 and C16 use the same candidacy conditions and factor
payloads for the enumerated partition-based constructors. Therefore \(d_1\),
when it exists, is the minimum of every partition-derived artifact that C15 would
accept.

For any budget \(K\ge1\), C16 admits \(d_1\). Final selection is therefore
\(\min(d_1,x)\), with a missing element omitted. That is also C15’s result. If
\(D\) is empty, both results are determined by \(x\) alone. The proof depends on
complete descriptor enumeration and identical deterministic keys; it does not
depend on \(K=4\).

The historical budget four is an implementation setting that retains up to four
partition-derived artifacts for diagnostics. Because XOR is separate, as many as
five artifacts can be returned. The current implementation does not retry a
later descriptor if strict admission of a leading descriptor fails; such a
failure is treated as an invariant violation.

The regression suite checks budget one and budget four on the 12 frozen controls,
and checks budget one on all 260 truth tables with two or three variables. These
tests support the implementation argument but do not replace a machine-checked
proof for arbitrary future changes.

## 5. Evaluation

### 5.1 C16 internal before/after benchmark

The retained Windows run reused the frozen 40-case Yosys-derived C15 cohort and
12 structured/dense functional controls. Timing used three methods and three
balanced rounds over the 40 cases, producing 360 rows. All selected artifacts
matched the C15 control byte-for-byte, and all admitted artifacts reconstructed
the source truth vector.

| Metric | C15-style exhaustive control | C16 descriptor-first | Speedup |
| --- | ---: | ---: | ---: |
| Windows aggregate analysis | 18.7626481 s | 5.2851521 s | 3.5501× |
| Windows aggregate whole path | 18.7726433 s | 5.2950435 s | 3.5453× |
| Windows p95 whole-path comparison | — | — | 3.4777× |
| Corrected Linux analysis | — | — | 3.1819× |
| Corrected Linux whole path | — | — | 3.1779× |
| Corrected Linux p95 comparison | — | — | 3.1180× |

The minimum Windows per-case speedup was 0.8928×, so the optimization was not a
universal per-instance win. The Linux numbers come from the corrected v2 package;
the first remote attempt failed during import bootstrap and produced no scientific
timing result.

These measurements compare two implementations in this repository. They cannot
support a claim of speedup over ABC, a published ACD implementation, a SAT/BDD
bi-decomposition tool, or another public state-of-the-art system.

### 5.2 C21 proposal-ordering experiment

C21 used 96 LogikBench cones from 51 BLIF files, support 3–6, seven methods, and
five balanced fresh-engine single-query rounds. All 3,360 timed executions
returned the same canonical artifact and passed reconstruction. Sums of per-case
median whole-task times were:

| Method | Time | vs C15 control | vs screened baseline |
| --- | ---: | ---: | ---: |
| Source packed ANF | 500.4850 ms | 3.0071× | 1.0064× |
| Compiled screened CM | 501.5783 ms | 3.0006× | 1.0042× |
| Screened CM | 503.6675 ms | 2.9881× | reference |
| Truth-ANF min-cut proposal | 510.0434 ms | 2.9508× | 0.9875× |
| Source-interaction proposal | 517.6697 ms | 2.9073× | 0.9730× |
| C15 exhaustive CM | 1,505.0189 ms | reference | 0.3347× |
| Fresh BDD-level proposal | 2,114.9011 ms | 0.7116× | 0.2382× |

Truth-ANF priority was 1.27% slower than screened CM. Source-interaction proposals
abstained on all 96 cases and were 2.78% slower. The best tested fixed method,
source packed ANF, was only 0.64% faster than screened CM. A post-hoc per-case
oracle over these seven methods had 1.0588× headroom over that best tested fixed
method before selector cost.

The C21 proposal functions reorder partitions and then retain the remainder of
the partition list. The completion path still builds every exact descriptor and
selects the same canonical minimum. C21 therefore supports the narrower finding
that ordering alone did not remove work in this procedure and the proposals added
cost. It does not prove that exact canonical-best selection requires full
descriptor evaluation. Sound lower bounds, dominance relations, incremental
state, or a different output contract could change the result.

### 5.3 C41 individual ablations

C41 froze its implementation closure, the 20 copied C40 truth vectors, 12 new
controls, a five-method/five-round schedule, validity gate, and aggregate
statistic before collecting timing. Production C16 used the correctness-sufficient
budget one. The retained run contains 500 schedule-matched timing rows and 160
pre-timing validity rows; no validity row failed.

| Method | Sum of case medians | Relative duration vs C16 |
| --- | ---: | ---: |
| C16 reference | 589,799,300 ns | 1.0000× |
| No shared layout | 1,022,052,400 ns | 1.7329× |
| Eager admission/reconstruction of all unique descriptors | 2,093,239,700 ns | 3.5491× |
| Linear minimum, no bulk sort/deduplication | 549,940,200 ns | 0.9324× |
| No in-lane strict admission/reconstruction | 574,756,600 ns | 0.9745× |

Shared layout and deferred admission of nonleading descriptors were material
wins on this slice. The ordering/deduplication mechanism was not a speed win at
budget one: the exact linear-minimum lane was 6.76% lower time. The strict-check
ablation was only 2.55% lower time, and the checks remain part of the production
correctness boundary. These substitutions isolate scoped code paths but are not
additive causal fractions, and the Windows warm-process result does not establish
cross-platform effects.

## 6. Prior-art boundary

Boolean functional decomposition, variable-partition search, cofactor analysis,
XOR bi-decomposition, BDD/SAT methods, and truth-table ACD are established areas.
The closest workflow precedent found is Tempia Calvino *et al.*’s practical ACD
system, which first evaluates decomposition feasibility/cost and computes actual
decompositions after cover selection. See [Practical Boolean Decomposition for
Delay-driven LUT Mapping](https://si2.epfl.ch/demichel/publications/archive/2024/Practical.pdf)
and its [ABC implementation at a commit predating
C16](https://github.com/berkeley-abc/abc/tree/baf4ddb16acb94fbfe75ac0fe6a99330ba1e315a/src/map/if/acd).
This prevents a broad novelty claim for “screen first, construct later.”

Other relevant primary sources include:

- Mishchenko’s [disjoint-support decomposition
  approach](https://people.eecs.berkeley.edu/~alanmi/publications/2001/tech01_dsd.pdf),
  which discusses candidate tests and observes that heuristic ordering can help
  early-witness cases while nondecomposable cases may still require all tests.
- Lee, Jiang, and Hung’s [incremental SAT
  bi-decomposition](https://alcom.ee.ntu.edu.tw/assets/publications/dac08-bd.pdf),
  which treats variable-partition search and exact subfunction derivation.
- Zhang *et al.*’s [logic decomposition using cofactor
  relations](https://people.eecs.berkeley.edu/~alanmi/publications/2005/tcad05_lcr.pdf),
  establishing cofactor-relation methods as prior art.
- Albrecht and Pernet’s [dense GF(2) matrix
  decomposition](https://arxiv.org/abs/1006.1744) and the authoritative
  [M4RI implementation](https://github.com/malb/m4ri), establishing optimized
  GF(2) elimination/factorization techniques.
- Van Loan and Pitsianis’s [Kronecker-product approximation
  formulation](https://link.springer.com/chapter/10.1007/978-94-015-8196-7_17),
  relevant to the matrix-factor artifact family.
- Lawler and Wood’s foundational [branch-and-bound
  survey](https://pubsonline.informs.org/doi/10.1287/opre.14.4.699), which makes
  clear that exact global optimization need not imply evaluating every candidate
  when sound bounds are available.
- Abadi *et al.*’s [late-materialization database
  study](https://www.cs.umd.edu/~abadi/papers/abadiicde2007.pdf) and Barbosa *et
  al.*’s [lazy proof-certificate
  generation](https://homepage.divms.uiowa.edu/~ajreynol/acm2023.pdf), showing
  that deferred construction of expensive outputs is a general software pattern.

The exact combination of four artifact families, canonical JSON schema, order
key, and admission budget appears specific to this repository. Current evidence
does not show that this combination creates a new algorithmic capability beyond
the implementation optimization.

## 7. Limitations and required comparisons

The original C15/C16 benchmark had no external implementation baseline. C39
adds a prospectively frozen 19-cone public EPFL slice, phase measurements, and
a public ABC ACD capability lane. On its predefined Windows analysis-only
median-sum statistic, C16 was 3.4615 times faster than the repository’s C15
control while selecting byte-identical artifacts and reconstructing every
frozen source truth vector. The C39 protocol and results are recorded in
[`docs/recognition/c39_gf2_phase_public_freeze_20260916`](../../recognition/c39_gf2_phase_public_freeze_20260916/C39_RESULTS_AND_EXTERNAL_BASELINE.md).

That external lane is not an output-contract-equivalent baseline. ABC receives
the same truth vectors but reports fixed 4-LUT ACD feasibility, cost, and delay
profile; C16 chooses a canonical artifact among different GF(2) families. The
ABC result therefore supports a reproducible capability comparison, not a speed
or quality ranking. The public EPFL selection was frozen before C39 timing and
was new to the C15/C16/C21 cohorts, but the local mirror had been inspected in
unrelated project work. It is not a development-blind confirmation corpus.

The C16 cohort remains small and bounded to the project’s artifact universe.
The dense controls are generated until the analyzer rejects them, so they test
regression behavior rather than estimate an unbiased nondecomposability rate.
The Windows and Linux confirmations support portability of the internal speedup
but do not establish broader workload generality.

The C39 phase data separately reports shared layout, family screens or C15
constructors, canonical descriptor work, strict admission, and reconstruction,
along with descriptor and admitted counts. C15 constructor scopes are inclusive,
so the current data does not identify an exact fraction of speedup caused by
layout reuse alone.

C40 adds a separately acquired, prospectively frozen 20-cone General Boolean
Function Suite slice. The repository was not used to develop C15/C16 or select
C39, under the explicitly limited repository-local meaning of development
blindness recorded in its freeze. On the same Windows host and predefined
analysis-only statistic, C16 was 3.9526 times faster than C15 while preserving
byte-identical selected artifacts and exact reconstruction on all 20 cases and
12 controls. Three balanced cold-child-process rounds also found lower C16
observations for peak working-set delta, sampled working-set delta,
private-use delta, and Python allocation peak. Those platform-specific memory
measurements do not prove a general bound. C40 is documented in
[`C40_CONFIRMATION_MEMORY_AND_CONTRACT_ADAPTER.md`](C40_CONFIRMATION_MEMORY_AND_CONTRACT_ADAPTER.md).

C40 also installs an exact artifact-contract adapter: it accepts an external
result only if the result supplies and reconstructs the complete C16 artifact
document. The ABC ACD runner completed on every frozen C40 vector but supplied
no factor payload, so every result was correctly classified as incompatible.
This makes the output boundary executable and prevents an invalid comparison;
it does not turn ABC into a task-aligned external baseline.

C41 adds prospectively frozen individual ablations. All four selected the
byte-identical C16 reference document and passed exact reconstruction on every
frozen public case and control. The result supports shared-layout reuse and
deferred admission/reconstruction as material implementation wins on this host;
it also shows that bulk descriptor sorting/deduplication cost more than a linear
minimum at budget one. C41's primary-source and implementation search found no
public producer of the complete project artifact document. ABC DSD and M4RI
provide related but different representations, so they are not silently adapted
or timed. A publishable revision still needs explicit artifact-size reporting,
second-OS C41 replication, and either a task-aligned external producer or a
shared objective frozen before any comparison.

An external comparison should use task-aligned outputs. ACD/LUT mapping tools
optimize different structures and costs, so runtime ratios are not meaningful
until the accepted decomposition class, objective, partition bound, truth-vector
input, output validation, and lifecycle are matched. Where exact task matching is
impossible, the paper should report capability and output differences rather than
claim a speed ranking.

## 8. Conclusion and publication form

The current result is **useful but not novel as a general algorithm**. It is a
well-supported exact implementation optimization with a clear invariant, an
internal cross-machine benchmark, and a useful negative experiment on proposal
ordering. The appropriate publication form is a software note accompanied by a
benchmark report or artifact appendix. C41 supplies scoped phase ablations, but
a workshop paper still needs a task-aligned public baseline or prospectively
frozen shared objective. A full research paper requires
a stronger algorithmic contribution, such as a sound pruning bound or dominance
rule, plus broader prospective evaluation.

## 9. Software and evidence

- Implementation: `cmbench/recognition/gf2_decomposition.py`
- C16 driver/report generator: `cmbench/recognition/gf2_screening_experiment.py`
- Focused tests: `tests/test_gf2_decomposition.py`
- Windows C16 summary:
  `docs/recognition/learning_milestone_c16_exact_screened_gf2_results.json`
- Corrected Linux C16 verification:
  `docs/recognition/c16_linux_confirmation/RUNPOD_C16_PACKAGE_V2_FINAL_VERIFICATION_20260831.json`
- C21 summary:
  `docs/recognition/learning_milestone_c21_task_matched_gf2_method_table_results.json`
- C39 public freeze and phase/external results:
  `docs/recognition/c39_gf2_phase_public_freeze_20260916/FREEZE.json`,
  `docs/recognition/runs/c39_gf2_phase_epfl_windows_20260916_001/results.json`,
  and `docs/recognition/runs/c39_abc_acd_epfl_windows_20260916_003/results.json`
- C40 development-blind-scope freeze, memory result, and contract probe:
  `docs/recognition/c40_gf2_development_blind_freeze_20260916/FREEZE.json`,
  `docs/recognition/runs/c40_gf2_development_blind_windows_20260916_001/results.json`,
  and `docs/recognition/runs/c40_abc_acd_contract_probe_windows_20260916_001/results.json`
- C41 ablation freeze, raw run, and interpretation:
  `docs/recognition/c41_gf2_ablation_freeze_20260916/FREEZE.json`,
  `docs/recognition/runs/c41_gf2_ablation_windows_20260916_001/results.json`,
  and `docs/recognition/c41_gf2_ablation_freeze_20260916/RESULTS_AND_INTERPRETATION.md`
- Historical reports:
  `docs/recognition/LEARNING_MILESTONE_C16_EXACT_SCREENED_GF2_2026_08_30.md`
  and
  `docs/recognition/LEARNING_MILESTONE_C21_TASK_MATCHED_GF2_METHOD_TABLE_2026_08_31.md`
