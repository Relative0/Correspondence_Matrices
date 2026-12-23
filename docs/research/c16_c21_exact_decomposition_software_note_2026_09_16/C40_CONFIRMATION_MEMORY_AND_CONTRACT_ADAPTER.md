# C40 confirmation, peak memory, and external contract-adapter result

## What C40 establishes

C40 is a successor benchmark that leaves the frozen C39 source closure and
results unchanged. It uses a separately acquired public source family, pins
its upstream revision, and freezes 20 bounded BLIF cones before any C40
functional, timing, memory, or ABC observations.

The source is the public [General Boolean Function Suite](https://github.com/boolean-function-benchmarks/benchmarks)
at `d30b23004a45e0e8fb2e47613720d5a040fb6677`. The complete C40 selection and
code closure are in
[`FREEZE.json`](../../recognition/c40_gf2_development_blind_freeze_20260916/FREEZE.json),
whose digest is `0ab6e0ff13745fa6b2617a2deadb5a010a70fbb4c60dee24be2f201fa07f6a28`.

The word *development-blind* has a limited, auditable meaning: this repository
was newly acquired for C40 and was not used to develop C15/C16 or choose C39.
The selection algorithm uses only source identity and cone metadata. This is
not a claim that public arithmetic and Boolean-function families were unknown
to every contributor, nor a claim of independent implementation.

## Frozen C15/C16 confirmation

The time statistic is the sum across the 20 public cases of each method's
five-round, per-case median analysis time. Parsing and source truth-vector
construction occur before the analysis-only timing interval.

| Procedure | Median-case sum |
| --- | ---: |
| C15 exhaustive control | 2,484,568,300 ns |
| C16 screened implementation | 628,583,300 ns |

C16 was 3.9526 times faster than the repository's C15 control under that
predefined statistic. All 20 cases selected byte-identical best artifacts in
the two paths, all materialized artifacts reconstructed their frozen truth
vectors, and all 12 structured controls passed. It remains an internal
implementation comparison, not a published state-of-the-art result.

## Peak-memory result

Each of the three memory rounds launches one cold child process for a method
and a frozen case. The baseline follows imports and explicit garbage
collection. The one-call interval reports Windows
`PROCESS_MEMORY_COUNTERS_EX` working-set and private-use counters, a one
millisecond working-set sample, and Python `tracemalloc` allocations. The
child processes preserve selected-artifact identity between C15 and C16 for
every C40 case, including cases for which neither method has a selected
artifact.

| Metric, sum of per-case medians | C15 | C16 | C15/C16 |
| --- | ---: | ---: | ---: |
| Process peak working-set delta | 33,587,200 B | 19,165,184 B | 1.75 |
| Sampled working-set delta | 33,497,088 B | 18,653,184 B | 1.80 |
| Private-use delta | 13,631,488 B | 7,663,616 B | 1.78 |
| Python allocation peak | 10,052,031 B | 4,671,751 B | 2.15 |

The OS peak-working-set counter is process-wide. Imports can establish a
high-water mark before the interval, and working-set changes are system
dependent. The raw rows preserve baseline, final, OS high-water, and sampled
values; these measurements support reduced observed allocation and working
set for this implementation on this host. They do not prove an asymptotic
memory bound or a general memory advantage.

## Exact artifact-contract adapter

[`external_gf2_artifact_adapter.py`](../../../cmbench/recognition/external_gf2_artifact_adapter.py)
defines a narrow interchange check. It accepts an external candidate only when
the candidate provides the complete `crse-exact-cm-gf2-artifact/v1` document,
survives `ExactGF2Artifact.from_dict`, reconstructs the frozen truth vector,
and can then be tested byte-for-byte against a known selected document. It
does not translate an unrelated factorization into a GF(2) artifact.

The C40 ABC probe ran the pinned Berkeley ABC ACD wrapper on all 20 frozen
truth vectors. All calls were valid. ABC supplies ACD feasibility, LUT cost,
and delay, but no complete C16 factor payload. The adapter therefore returned
`incompatible` for all 20 cases and accepted zero. A direct C16-versus-ABC
artifact, quality, or speed comparison remains ineligible. That negative
result prevents a misleading external-baseline claim; it does not establish
that ABC cannot support another, redesigned common contract.

## Updated publication boundary

C40 clears three prior evidence gaps in bounded form: it adds a prospectively
frozen confirmation corpus that was not used for C15/C16 development, reports
process-level memory observations, and makes output compatibility testable.
It does not create an external task-equivalent baseline because the available
ABC output cannot satisfy the shared artifact contract. The appropriate
publication form therefore remains a software note with a benchmark/artifact
appendix. A workshop paper still needs an external producer that can emit the
same checked artifact or a shared objective designed before measurement, plus
the remaining individual ablations.
