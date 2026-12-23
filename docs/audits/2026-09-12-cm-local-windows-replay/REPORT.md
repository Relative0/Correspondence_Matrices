# Local Windows historical replay closure

All ten remaining historical checks passed: nine native DLL checks and the
dependent native-portfolio reassessment. Together with the eleven previously
retained passes, all 21 original IDs now have passing historical snapshots.
The published broad current-code suite was not rerun or reclassified. Three
earlier passes remain Linux Python 3.13.15 source compatibility replays.

The user authorized local execution when estimated below half an hour. The
estimate was 12–15 minutes, based on ten unchanged 60-second per-ID caps plus
preflight and cleanup. Actual extraction, preflight, and execution took
77.265 seconds. No remote host was needed and no additional spending occurred.

Both preflights matched Windows 10.0.19045 x64, Python 3.13.5, and NumPy 2.3.2.
The reassessment also verified the recorded interpreter executable bytes at its
original path. pytest 9.1.1 executed the unchanged original assertions.

Each test retained the frozen Windows Job Object supervisor, its 60-second
deadline, 2 GiB aggregate committed-memory limit, 32-process cap, and 1 MiB
per-stream output limits. Every result has exit code zero, verified descendant
cleanup, zero remaining active processes, and closed output streams. The highest
observed job committed-memory usage was 804.094 MiB. No check timed out.
These are historical correctness replays, not performance measurements.

The offline verifier reconciled all ten distinct test IDs against the prior
pending dispositions and their individual JUnit XML records: ten passes, zero
failures, errors, or skips. It independently rehashed both extracted snapshots
against their before/after inventories. Every file remained unchanged.
The verifier's first invocation stopped because it initially treated the three
`passed_previous_preparation` dispositions as pending. Its status handling was
corrected to preserve those earlier passes; the corrected reconciliation passed.
No test workload was repeated for this reporting correction.

The prior execution manifest and both input archives matched their sealed
SHA-256 identities before extraction. No prior sealed source or audit was edited.
Fresh snapshots are retained under `build/cm-local-windows-replay-20260912/`;
all execution logs, temporary test outputs, and receipts are outside them in this
new audit. `HISTORICAL-STATUS.json` supersedes only the old pending dispositions.
`VERIFICATION.json` records the result reconciliation.

New orchestration and verification sources are
`scripts/cm_local_historical_replay_20260912.py` and
`scripts/cm_local_historical_replay_verify_20260912.py` at the workspace root.
The root's 31 existing tracked modifications and the isolated checkout's two
existing tracked modifications remain unrelated to this continuation. No commit,
push, production change, or publication occurred.

No historical execution remains required. Stop here; optional publication or
committing would require separate user authorization. The prior $2 remaining
RunPod reservation allowance is unchanged.
