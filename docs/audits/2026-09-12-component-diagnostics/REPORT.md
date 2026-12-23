# Component diagnostics and historical replay preparation

Work continues from published commit `f2178bd4e2f5e76e4857527c5ca809d65e044273`
in the isolated `build/cm-diag` checkout, branch `codex/cm-component-historical`.
Changes are uncommitted. No new paid run, upload, publication, or production
backend promotion occurred. The previous scientific and publication seals remain
unchanged. Their full historical suite results are not replaced by this work.

## Counter implementation

`cmbench/comparative/component_counts.py` now exposes fixed-size aggregate
diagnostics for unit discovery, conditioning, residual-variable scans, component
construction, branch selection, and cache use. Optional `diagnostics=True` adds
phase clocks and actual literal-visit counters. Clocks cover the named helper
operations; recursive solve bookkeeping and input preparation appear in
`unattributed_ns`. Diagnostic overhead is part of elapsed runtime.

`CountPlanLimit` keeps its original type and message and now carries `reason` and
`stats`, including the refusal reason, partial work, nodes, and retained cache
occupancy. No partial count is returned. Input refusals also expose statistics.
Cache caps continue to suppress insertion rather than incorrectly refusing an
otherwise exact computation. Per-query caches, arbitrary-precision integers,
selected-branch addition, hidden-only existential OR, and shared hidden component
edges remain intact.

The original source is retained byte-for-byte in `component_counts_baseline.py`
(SHA-256 `2c613539e6272038343146252359bc752ebb7056fc2600189508e5bd1854bebe`).
`instrumented_reference.py` preserves the diagnostic implementation before the
single optimization: combining satisfaction checking and residual construction
into one clause pass. Conservative work admission accounting is unchanged.

Synthetic development probes motivated this change. Conditioning visits fell
from 1,678 to 859 on a 40-axis clause, 3,160 to 1,600 on a 40-axis unit chain, and
26 to 16 on the hidden-coupling control. Counts, nodes, charged work and original
cache statistics were identical. These observations explain the mechanism;
they do not establish a benchmark speedup or broader coverage.

## Verification and frozen evaluation

The extracted `component-paired-replay.zip` passed **49 focused tests in 1.25 s**,
using isolated Python startup. Controls include 1,280 independently enumerated
formula/context cases in two cache modes plus diagnostic mode, hidden witnesses,
large integers, refusals, late clause satisfaction, cache caps, protocol mutations,
safe replay paths, and partition semantics. Three additional synthetic worker
checks exercised completion, refusal after a completed query, and oracle
disagreement. Linux `RLIMIT_AS` was simulated only for these worker-format checks;
its actual enforcement awaits the Linux run.

`PAIRED-PROTOCOL.json` binds 15 original cases, 120 contexts, exact retained oracle
values, three repetitions, and four arms: original, instrumented reference,
candidate, and candidate with clocks. All 180 cells retain the original 15-second
worker deadline and 2 GiB address-space limit. A new process runs each cell;
caches are fresh for every cold and warm query. Completed queries and refusal
statistics are journaled; timeout logs and failed cells remain visible. Journal
IO is outside summed query-call timing but inside parent wall time and deadlines.
Both measures must be reported. The maximum sum of worker deadlines is 2,700 s.

These are exposed development cases, not independent prospective validation.
The remote study has not run. No speed or coverage improvement is claimed.

## Historical results and preparation

Three exact historical IDs pass unchanged in restored snapshots:

- `tests.test_cm_runpod_corpus_offline::test_historical_upload_manifest_is_immutable_and_live_source_drift_is_explicit`
- `tests.test_cm_comparative_native_transport.ComparativeNativeTransportTests::test_historical_v6_manifest_is_immutable_and_live_source_drift_is_explicit`
- `tests.test_linux_one_pass_confirmation::test_historical_linux_manifest_is_immutable_and_live_source_drift_is_explicit`

These tests intentionally retain specific source drift. Other inputs were
restored only when their bytes matched existing independent hashes. Their
passing snapshots are packaged separately; current-code broad regression was
not rerun, and the published 21-issue observation remains intact.

H6's exact 38,544-byte backend was recovered from root-repository commit
`c9af2a3c80388e467944bd706036996db9eed9b8`. Its C source was also recovered.
Recorded CRLF encodings matched both expected hashes exactly. All 31 H6
bindings are now available; `H6-GIT-RECOVERY.json` supplements the initial
inventory. The first local replay reached a missing companion script. The
corrected 84-file snapshot passes integrity checks, but the subsequent unchanged
freeze verifier hit its seven-second local bound. Full H6 replay remains pending.

`windows-replay.zip` contains all nine original DLL-related test IDs, unchanged
assertions, original datasets, and both original AMD64 DLL identities. Its
111-file integrity check and local runtime preflight passed: Windows
10.0.19045, Python 3.13.5 x64, NumPy 2.3.2. The recorded portfolio interpreter
executable also matches its prior hash at the original path. Substantial native
tests were not run locally. This package tests the published code with original
native inputs; it does not claim a complete historical source restoration.

The same unavailable 38,464-byte backend also blocks C38, the architecture
freeze, and native-portfolio source replay. Reassessment's own inputs are
recovered, but its verifier depends on that portfolio replay. The three originally
classified missing-backend packages remain blocked. No search for that known
missing hash was repeated and no expected hash was changed.

## Remaining exact count and next execution

`decisionmaking-partition-replay.zip` prepares 16 disjoint, exhaustive cubes over
four unfixed selected axes for Decisionmaking context 7. All leaf CNFs byte-match
the unchanged Ganak projected-count exporter. The decomposition controls pass;
no leaf was solved. The fixed 30-second/2 GiB leaf bounds total at most 480 solver
seconds. Every leaf must complete before summing. The existing d4 value remains
the sole completed independent result. This is a concrete search decomposition,
not another deadline-only retry or an assurance of completion.

`PACKAGES.json` binds seven verified archives, including the three passing
historical snapshots. See `REMOTE-EXECUTION.md` for commands and runtime gates.
Run the component comparison on Linux and the nine native tests on an appropriate
remote Windows environment; retain H6's full test result separately. Do not rerun
the already passing drift checks just to obtain timings.

The existing **$10.00 cumulative reservation cap remains fully allocated**.
New spend and reservations are **$0.00**. The earlier $0.7929903217852114 estimate
is not posted billing or a reservation refund. A new or explicitly revised budget
and an exact remote target are required before paid execution. No natural CM
consumer job arose, so no video task or integration claim was manufactured.

Preparation failures are retained in `LOCAL-ATTEMPTS.json` and their logs.
The initial long-path checkout failure remains in `build/cm-component-historical`
under the workspace; no cleanup or unrelated worktree reversal was performed.
