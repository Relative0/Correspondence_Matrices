# Frozen remote execution instructions

These packages are prepared and verified locally. This document does not grant
spending, upload, deployment, or publication authorization. Resolve the exact
runner and a new budget before creating paid resources. Verify archive sizes and
SHA-256 values against `PACKAGES.json` before extraction into a new directory.

## Component comparison — Linux

Use one otherwise idle Linux CPU placement for all 180 sequential cells. Record
CPU, affinity, OS, Python and NumPy identities before running. Install dependencies
as a separately recorded bootstrap step (NumPy 2.3.2 and pytest for controls).
The archive contains all local Python imports and frozen cases/oracles.

From the extracted `component-paired-replay.zip` directory:

```text
python -X utf8 -B -m scripts.cm_component_diagnostics_study validate
python -X utf8 -B -m pytest -q -p no:cacheprovider tests/test_component_counts.py tests/test_component_diagnostics_protocol.py tests/test_projected_partition.py
python -X utf8 -B -m scripts.cm_component_diagnostics_study run --output paired-results
```

The runner enforces Linux 2 GiB address space and 15 seconds per process. Keep the
entire output directory, including every JSONL journal and log. Its 2,700-second
maximum worker schedule does not include bootstrap, validation, or teardown;
budget and enforce the complete VM lifetime separately. No automatic retry,
replacement host, default promotion, or publication is authorized. Interpretation
must retain all 180 cells, show diagnostic overhead and regressions, and distinguish
query-call timing from parent wall time. Worker-format smoke tests did not execute
Linux resource enforcement locally.

## Original DLL tests — remote Windows

`windows-replay.zip` supplies the original nine assertions and native/input bytes.
Require Windows 10 x64 build 19045, Python 3.13.5 x64, and NumPy 2.3.2 for the
recorded matching-runtime replay. A different Windows build is a separate
compatibility result and must not be relabeled exact runtime replay. Verify every
`REPLAY-PLAN.json` file binding before and after execution. The read-only checker
is `scripts/cm_historical_replay_check.py` in the implementation checkout.

Use the exact pytest node IDs in the plan, a fresh workspace-local `--basetemp`,
and a new JUnit output path. Use a remote supervisor with a 30-minute total
deadline and Windows Job Object ownership of the test process tree; collect logs
and terminate every owned child on timeout or failure. The supervisor is a
requirement for the selected remote environment, not a locally tested facility
provided by this archive. No new controller, cloud account, or remote Windows
allocation was started here.

This is published-code regression with original DLLs and datasets. Full historical
portfolio replay additionally requires the exact missing 38,464-byte backend and
the interpreter path/identity required by its unchanged verifier. Never substitute
a newly compiled binary or edit old expectations.

## H6 historical snapshot

Extract `h6-replay.zip` separately. Verify the 84 bindings in its replay plan, then
run its one exact pytest node ID with a 120-second remote process bound and retained
JUnit/log output. The local seven-second attempt was stopped and is not a pass.
Do not add this outcome to current-code regression totals.

## Decisionmaking context 7

The partition archive's `PROTOCOL.json` binds the existing immutable Ganak release
archive, all 16 input CNFs, the original d4 reference, and the eight-minute maximum
solver schedule. Verify the release archive and binary receipt using the existing
Ganak installation procedure. Run each leaf in a fresh Linux process with
`--prob 0 --mode 0 --fast`, a 30-second deadline, 2 GiB address space, and core dumps
disabled. Accept exactly one nonnegative arbitrary-precision integer result per
successful leaf, retaining the complete raw output and exit code. Refusal, error,
timeout, duplicate or missing leaves prevent a total. Only after all leaves finish
may their counts be added and compared to the d4 reference. Report any disagreement
as a failure; do not tune a cube or retry after observing results under this freeze.

The earlier `decisionmaking-partition` development directory is superseded by
`decisionmaking-partition-v2`, whose 16 inputs byte-match the existing Ganak
exporter's `c t pmc` / `c p show` format. Only v2 is packaged for execution.
