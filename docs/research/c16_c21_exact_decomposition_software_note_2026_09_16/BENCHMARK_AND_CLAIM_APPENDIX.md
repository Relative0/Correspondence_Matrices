# C16/C21 benchmark and claim appendix

**Status:** working appendix; 2026-09-16  
**Audit verdict:** useful but not novel as a general algorithm

## 1. Claim and prior-art matrix

| Proposed contribution | Source-level finding | Prior-art boundary | Classification | Safe claim |
| --- | --- | --- | --- | --- |
| Exact descriptor-first “screen then materialize” decomposition | Every partition candidate is exactly recognized; complete factor payloads and canonical digests are produced before a leading set is strictly admitted and reconstructed | Evaluate/decompose separation appears in [practical ACD](https://si2.epfl.ch/demichel/publications/archive/2024/Practical.pdf); deferred materialization is also a general systems technique | **Known technique applied in a new context** | Exact descriptor-first admission improved this repository’s bounded artifact analyzer |
| Reuse one partition layout across artifact constructors | Rank, cofactor, and Kronecker descriptors consume one `partitioned_bits` result in C16; C15 recomputes layout in each constructor | Common-subexpression and intermediate-result reuse are established implementation practice | **Implementation-specific optimization** | C16 removes repeated layout work present in C15 |
| Enumerate and deterministically order exact descriptors before proof payload construction | Descriptors are deduplicated and sorted before strict admission, but already hold full factor payloads and are hashed | Candidate enumeration/order is established in decomposition and combinatorial search; canonical ordering is routine reproducibility practice | **Established general technique; implementation-specific order** | C16 deterministically orders exact descriptors before strict artifact admission/reconstruction |
| Admit only the leading four while preserving the selected artifact | One leading partition descriptor is sufficient; four retains diagnostics; XOR is separate | Top-candidate retention is routine; no evidence that four has theoretical meaning | **Implementation-specific optimization** | The default admits up to four partition finalists, but any budget at least one preserves the C15 winner |
| Ranking cannot save substantial work under C21’s frozen contract | All tested proposal paths reorder and then evaluate the same descriptor set; proposal overhead remains | Mishchenko’s [DSD discussion](https://people.eecs.berkeley.edu/~alanmi/publications/2001/tech01_dsd.pdf) already distinguishes early-witness benefit from cases requiring all tests; [branch-and-bound](https://pubsonline.informs.org/doi/10.1287/opre.14.4.699) shows exact search can prune with sound bounds | **Known reasoning tested in a new context** | On C21, ordering alone did not remove work from the tested completion procedure |
| ANF-component/XOR artifact | Interaction components form a disjoint XOR representation | XOR bi-decomposition and ANF are established; see [SAT bi-decomposition](https://alcom.ee.ntu.edu.tw/assets/publications/dac08-bd.pdf) and [Carlet’s Boolean-function reference](https://www.math.univ-paris13.fr/~carlet/chap-fcts-Bool-corr.pdf) | **Established prior art** | This implementation includes an exact ANF-component artifact |
| GF(2)-rank artifact | Gaussian elimination stores basis rows and row coefficients | GF(2) matrix decomposition and optimized elimination are established; see [Albrecht–Pernet](https://arxiv.org/abs/1006.1744) and [M4RI](https://github.com/malb/m4ri) | **Established prior art** | This implementation exposes an exact rank factor as a validated artifact |
| Cofactor-block artifact | Equal/complemented cofactors are represented by canonical representatives and references | Cofactor relations are established decomposition tools; see [Zhang et al.](https://people.eecs.berkeley.edu/~alanmi/publications/2005/tcad05_lcr.pdf) | **Established prior art** | This implementation exposes a deterministic cofactor-block artifact |
| Binary Kronecker artifact | Blocks that are zero or one common nonzero block yield two binary factors | Kronecker factorization/approximation is established; see [Van Loan–Pitsianis](https://link.springer.com/chapter/10.1007/978-94-015-8196-7_17) | **Established prior art** | This implementation recognizes one narrow exact binary Kronecker form |
| Unified four-family artifact portfolio and canonical JSON contract | One analyzer selects across four artifact kinds with a project-specific schema and key | No identical public workflow was located, but absence of matching terminology is not evidence of novelty | **Insufficient evidence for a novel combination** | The software offers a repository-specific unified exact artifact portfolio |
| Sound pruning or dominance for canonical-best search | Not implemented | Exact pruning is a standard possibility when admissible bounds or dominance rules exist | **Insufficient evidence / open work** | A sound pruning rule is a proposed next research step, not a current contribution |

## 2. Winner invariant and the constant four

The selected artifact key is:

```text
(factor_bits, kind, row_variables, artifact_digest)
```

All unique partition descriptors are ordered by this complete key before any
budget is applied. The first descriptor is therefore the same partition-derived
candidate that C15 would select. XOR-component analysis is separate and its
artifact is included in final selection. It follows that:

- `materialize_budget >= 1` is the correctness requirement for preserving the
  selected winner;
- `materialize_budget == 4` is the frozen C16 retention setting;
- four is neither necessary nor derived from the number of artifact kinds;
- the returned set is truncated and is not a complete enumeration of valid
  artifacts; and
- the default upper bound is five returned artifacts: four partition finalists
  plus an optional XOR artifact.

The source now includes the digest explicitly in `ExactGF2Analysis.best` rather
than depending on prior tuple sorting and Python’s stable `min` tie behavior.

Durable regression coverage consists of:

- the 12 frozen structured/dense controls at budgets one and four; and
- every one of the 260 truth tables with two or three variables at budget one.

This is exhaustive for those small domains and empirical for larger inputs. The
argument in the software note supplies the general invariant under unchanged
candidate generation and ordering.

## 3. Benchmark ledger

### C16 Windows

| Item | Value |
| --- | --- |
| Cohort | 40 frozen Yosys-derived cases; 12 functional controls |
| Timing design | 3 methods × 40 cases × 3 rounds = 360 rows |
| C15 analysis sum | 18,762,648,100 ns |
| C16 analysis sum | 5,285,152,100 ns |
| Analysis speedup | 3.5500677644× |
| C15 whole-path sum | 18,772,643,300 ns |
| C16 whole-path sum | 5,295,043,500 ns |
| Whole-path speedup | 3.5453237164× |
| p95 speedup | 3.4776899044× |
| Minimum case speedup | 0.8927963215× |
| Selection result | byte-identical to C15 on all 40 cases and 12 controls |

### C16 corrected Linux v2

| Item | Value |
| --- | ---: |
| Measurement rows | 360 |
| Analysis speedup | 3.1819175853× |
| Whole-path speedup | 3.1778871626× |
| p95 speedup | 3.1179775645× |
| Semantic mismatches | 0 |

The initial remote package failed before measurement because of import bootstrap.
It is an operational failure record and supplies no scientific timing result.

### C21 Windows retrospective table

| Method | Sum of per-case median task time | Aggregate speedup over C15 | Relative to screened baseline |
| --- | ---: | ---: | ---: |
| `source_packed_anf` | 500,485,000 ns | 3.0071208927× | 1.0063588319× |
| `cm_compiled_screened` | 501,578,300 ns | 3.0005662127× | 1.0041652520× |
| `cm_screened` | 503,667,500 ns | 2.9881199402× | 1.0000000000× |
| `truth_anf_min_cut` | 510,043,400 ns | 2.9507663466× | 0.9874992991× |
| `source_interaction_cut` | 517,669,700 ns | 2.9072957138× | 0.9729514785× |
| `cm_exhaustive` | 1,505,018,900 ns | 1.0000000000× | 0.3346585880× |
| `bdd_level_cut` | 2,114,901,100 ns | 0.7116261370× | 0.2381517982× |

Corrections to the frozen narrative:

- Truth-ANF overhead versus screened CM is
  `510,043,400 / 503,667,500 - 1 = 1.2659%`.
- Source-interaction overhead versus screened CM is
  `517,669,700 / 503,667,500 - 1 = 2.7800%`.
- The frozen C21 report’s “Truth-ANF ... 2.7%” sentence is incorrect. The raw
  result JSON is authoritative; the historical report remains unchanged.
- The 1.0588× oracle is the post-hoc best among seven tested methods on this
  corpus, not a theoretical upper bound for future algorithms.

### C41 Windows individual ablations

The C41 freeze hash is
`8d31d08ae4b8c9cc095d88b20fe3e5a53d4896362df95310ba8b66453df72f59`.
It fixed 20 copied C40 vectors, 12 controls, five methods, five rounds, the
validity gate, and the median-case-sum statistic before timing. All 160 validity
rows passed; all 500 distinct schedule rows have retained measurements.

| Method | Sum of case medians | Duration vs C16 |
| --- | ---: | ---: |
| `c16_reference` | 589,799,300 ns | 1.0000× |
| `no_shared_layout` | 1,022,052,400 ns | 1.7329× |
| `eager_all_descriptors` | 2,093,239,700 ns | 3.5491× |
| `linear_min_no_dedup_sort` | 549,940,200 ns | 0.9324× |
| `unchecked_partition_admission` | 574,756,600 ns | 0.9745× |

Safe interpretation: layout reuse and deferred strict admission/reconstruction
of nonleading descriptors were material wins on this host and slice. Bulk
sorting/deduplication was not a speed win at budget one, and strict checking had
a smaller 2.55% observed cost. The unchecked lane remains unsuitable for
production. These ratios are neither additive causal shares nor portable bounds.

## 4. Claims safe for publication

1. C16 preserves the C15-selected canonical best artifact within the same
   declared candidate universe and objective.
2. C16 shares a partition layout across the rank, cofactor, and Kronecker
   constructors.
3. Descriptors contain complete factor payloads and are canonically hashed before
   the leading set is admitted.
4. The deferred operations are strict artifact admission and complete truth
   reconstruction, along with associated document validation/copying.
5. Any descriptor budget of at least one preserves the selected winner under the
   current complete descriptor order; four retains extra diagnostics.
6. C16 measured 3.545× aggregate whole-path speedup over the repository’s C15
   control on Windows and 3.178× in the corrected Linux confirmation.
7. In C21, the tested proposal methods did not reduce descriptor evaluation and
   did not materially outperform the strongest exact controls.
8. ANF-component, rank, cofactor-block, and Kronecker mechanisms are established
   ideas assembled into a project-specific validated artifact portfolio.
9. In the frozen C41 Windows run, repeated layout was 1.7329× as slow and eager
   all-descriptor admission/reconstruction was 3.5491× as slow as C16; every
   ablation preserved the selected document and exact reconstruction.
10. No public producer of the complete artifact contract was identified in the
    scoped C41 search; therefore no external speed or quality claim is made.

## 5. Claims that must not be made

- “We invented screen-then-materialize Boolean decomposition.”
- “Only four candidates have payloads constructed or hashes computed.”
- “Four finalists are theoretically necessary for correctness.”
- “The analyzer finds the globally optimal Boolean decomposition.”
- “C16 is about three times faster than the state of the art.”
- “C21 proves ranking or machine learning cannot improve exact decomposition.”
- “A deterministic global-best answer inherently requires evaluating every
  descriptor.”
- “The four artifact families are new decomposition algorithms.”
- “Failure to emit one of these artifacts proves the function is intrinsically
  incompressible.”
- “Independent verification” means an independently implemented decomposition
  algorithm. The verifier is a separate replay/integrity path that reuses project
  analyzers.
- “C41 decomposes the historical speedup into additive percentages.” Its lanes
  are scoped substitutions whose effects can interact.
- “Removing strict validation is a safe production optimization.” It is only an
  ablation with mandatory post-timing validation.

## 6. Required work before submission

### Required for a credible software note

#### C39 follow-up status

- **Completed with stated limits:** an opt-in phase recorder now measures the
  actual C15 and C16 paths; C39 also records descriptor/admission counts and
  a runtime-code-closed public-corpus freeze before timing.
- **Completed with stated limits:** a 19-cone public EPFL slice was selected
  prospectively for C39, but the source family was previously inspected in
  unrelated work and therefore is not development-blind.
- **Completed as a capability lane, not a comparator:** pinned ABC ACD runs on
  the same frozen truth vectors. Its fixed 4-LUT ACD output contract differs
  from C16, so the resulting time is not a C16-versus-ABC benchmark.
- **Completed with stated limits:** C40 adds a separately acquired 20-cone
  General Boolean Function Suite confirmation slice. It was frozen before C40
  analysis and was not used to develop C15/C16 or select C39. That provenance
  claim is repository-local and does not prove universal unfamiliarity with the
  public function families.
- **Completed with stated limits:** C40 records Windows cold-child process peak
  working-set, sampled working-set, private-use, and `tracemalloc` observations
  over three balanced rounds. They show lower observed C16 allocation and
  memory deltas on that host; they are not general memory-complexity results.
- **Completed as a negative alignment result:** the external artifact adapter
  validates a supplied C16-shaped artifact exactly. ABC ACD supplied no factor
  payload on all 20 C40 calls, so every call was incompatible and no direct
  external timing or quality comparison is eligible.
- **Completed with stated limits:** C41 froze and ran four scoped individual
  ablations. Every lane preserved the selected document and exact
  reconstruction. The effects are Windows/slice-specific and nonadditive.
- **Completed as a scoped negative search:** no public implementation checked
  emitted the complete project artifact contract. ABC DSD and M4RI expose
  different representations and were not converted with C16 logic.
- **Still required:** artifact-size data, second-OS C41 replication, and an
  external producer that emits the checked contract or a shared objective frozen
  before measurement.

1. Freeze the corrected source, tests, note, exact commands, environment, and
   hashes in one source-closed artifact.
2. Add a benchmark mode for budgets one and four, including candidate count,
   descriptor count, admitted count, artifact kind, and selected digest.
3. **Completed in C39/C41 with scope limits:** phase timing and individual C41
   substitutions cover layout, descriptor evaluation/order/deduplication, strict
   admission, and reconstruction. Finer constructor-level causal attribution is
   optional, not required for the current bounded claims.
4. **Completed in C40 with a platform limit:** record process-level peak
   working-set, sampled working-set, private-use, and Python allocation peaks
   in cold child processes. Repeat on a second operating system before making
   portability claims about memory.
5. **Completed in C40 with a provenance limit:** run a fresh, prospectively
   frozen public corpus not used to develop C15/C16 or select C39. Preserve
   favorable and unfavorable cases, and obtain redistribution clearance before
   publication because the selected upstream checkout carries no license file.
6. State corpus licenses, acquisition commits, extraction procedure, exclusions,
   machine details, and raw-row aggregation rules.
7. Replace “independent verifier” with “separate replay/integrity verifier” unless
   a second implementation is created.

### Required for algorithmic novelty or a stronger paper

1. Define the exact decomposition class and objective independently of the JSON
   schema.
2. Compare with a task-aligned public ACD, DSD, bi-decomposition, or logic-
   synthesis implementation. Report capability mismatches where output contracts
   cannot be aligned.
3. Prove and implement a sound lower bound, dominance relation, or certified
   early-stop rule that avoids descriptor construction while preserving the same
   canonical optimum.
4. Compare that pruning algorithm with complete descriptor evaluation on broad
   prospective corpora, including hard negative/nondecomposable functions.
5. Provide an independently implemented oracle for small domains and exhaustive
   validation beyond the repository’s own analyzers.
6. **Partially completed in C41:** shared layout, deferred admission, combined
   ordering/deduplication, and strict admission/reconstruction were individually
   ablated. Digest caching and budget sensitivity remain separate follow-ups.

## 7. Publication recommendation

| Form | Recommendation | Reason |
| --- | --- | --- |
| Software note | **Recommended** | The exact implementation invariant, correction record, and cross-machine internal benchmark are useful and defensible |
| Benchmark/artifact report | **Recommended companion** | Raw results and negative C21 evidence are valuable when clearly scoped |
| Workshop paper | Conditional | C41 supplies individual ablations; add an external producer that satisfies the checked artifact contract or a shared frozen objective |
| Full research paper | Not yet | No demonstrated new decomposition algorithm, pruning theorem, or state-of-the-art comparison |
| Client article | Suitable with bounded wording | Explain reliability and measured internal speedup without novelty or market-superiority claims |

## 8. Client-safe explanation

We made our existing exact-analysis software faster by sharing repeated matrix
work and fully validating only the best-scoring finalists. It still examined the
same bounded set of decomposition candidates and returned the same selected
result as our earlier implementation. On two frozen public slices it was 3.46
and 3.95 times faster than our earlier C15 implementation, and the C40 run also
showed lower observed memory use on that Windows host. This is a meaningful
engineering improvement to our software; it does not establish that the method
is a new form of Boolean decomposition or that it outperforms other published
systems.

## 9. Final verdict

**Useful but not novel.** The descriptor-first exact workflow is a solid
implementation contribution and may be a repository-specific combination, but
the constituent decomposition methods, screen/construct separation, deterministic
candidate ordering, deferred materialization, and search-order limitation all
have substantial prior art. A novel algorithmic claim would require sound
descriptor-level pruning or another capability that changes the exact work, plus
independent validation and public baselines.
