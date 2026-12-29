import csv
import io
import statistics
import sys
import tempfile
import unittest
import warnings
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numpy as np

import cm_bench
from cm_exprlib import Or, Var


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class PartialContextReportingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)

    def run_cli(self, *extra):
        args = ["cm_bench.py", "--bench-partial-contexts", "--sizes", "4",
                "--expr-style", "and_or_not", "--partial-contexts", "2",
                "--robdd-dd-backend", "autoref", "--print-summary",
                "--out-prefix", str(self.out / "trial"), *extra]
        output = io.StringIO()
        with (patch.object(sys, "argv", args), patch.object(cm_bench, "args", None),
              patch.object(cm_bench, "_ACTIVE_CONFIG", None), redirect_stdout(output)):
            try:
                cm_bench.main()
            except SystemExit as exc:
                return exc.code, output.getvalue()
        return 0, output.getvalue()

    def test_mixed_trials_filter_only_dd_performance_and_fail_after_all_depths(self):
        def result(status, rate, checked, seconds):
            row = cm_bench.skipped_partial_backend("partial_robdd", reason=status)
            row.update(partial_robdd_ok_rate=rate, partial_robdd_checked_contexts=checked,
                       partial_robdd_total_s=seconds)
            return row

        trials = [result("ok", 1.0, 2, 4), result("ok", 1.0, 1, 80),
                  result("ok", 0.0, 2, 90), result("error", None, 0, 100),
                  result("unavailable", None, 0, 110)]
        unchecked = [result("ok", None, 0, 120) for _ in trials]
        with (patch.object(cm_bench, "_robdd_partial_context_workload", side_effect=trials + unchecked),
              warnings.catch_warnings()):
            warnings.simplefilter("error", FutureWarning)
            code, stdout = self.run_cli("--trials", "5", "--depth-sweep", "2,3")

        self.assertEqual(code, 1)
        raw = read_rows(self.out / "trial_d2_raw.csv")
        summary, = read_rows(self.out / "trial_d2_summary.csv")
        self.assertEqual([float(row["partial_robdd_total_s"]) for row in raw], [4, 80, 90, 100, 110])
        self.assertEqual(float(summary["partial_robdd_total_s_median"]), 4)
        self.assertAlmostEqual(float(summary["ratio_cm_cache_over_robdd_restrict_median"]),
                               float(raw[0]["ratio_cm_cache_over_robdd_restrict"]))
        self.assertAlmostEqual(float(summary["partial_cm_cache_total_s_median"]),
                               statistics.median(float(row["partial_cm_cache_total_s"]) for row in raw))
        self.assertEqual(float(summary["partial_robdd_ok_rate_median"]), 1.0)
        self.assertAlmostEqual(float(summary["partial_robdd_ok_rate_mean"]), 2 / 3)
        counts = ["dd_passed", "dd_skipped", "dd_unverified", "dd_failed"]
        self.assertEqual([int(summary[name]) for name in counts], [1, 1, 1, 2])
        later, = read_rows(self.out / "trial_d3_summary.csv")
        self.assertEqual(later["dd_unverified"], "5")
        self.assertEqual(later["partial_robdd_total_s_median"], "")
        self.assertEqual(later["partial_robdd_ok_rate_mean"], "")
        self.assertRegex(stdout, r"(?m)^dd_unverified\s+6\s*$")
        self.assertRegex(stdout, r"(?m)^dd_failed\s+2\s*$")

    def test_disabled_cli_keeps_other_backend_results_and_returns_success(self):
        code, _ = self.run_cli("--trials", "1", "--no-robdd-dd")
        self.assertEqual(code, 0)
        raw, = read_rows(self.out / "trial_raw.csv")
        summary, = read_rows(self.out / "trial_summary.csv")
        self.assertEqual(raw["partial_robdd_status"], "disabled")
        self.assertEqual(float(raw["partial_bitset_restricted_ok_rate"]), 1.0)
        self.assertEqual(int(raw["partial_robdd_checked_contexts"]), 0)
        self.assertEqual(summary["dd_skipped"], "1")
        self.assertEqual(summary["partial_robdd_total_s_median"], "")

    def test_empty_depth_summaries_print_zero_counts(self):
        run = cm_bench.run_partial_context_bench

        def empty(_sizes, *args, **kwargs):
            return run([], *args, **kwargs)

        with patch.object(cm_bench, "run_partial_context_bench", side_effect=empty):
            code, stdout = self.run_cli("--trials", "1", "--depth-sweep", "2,3")
        self.assertEqual(code, 0)
        for depth in (2, 3):
            self.assertEqual(read_rows(self.out / f"trial_d{depth}_summary.csv"), [])
        for key in ("dd_passed", "dd_skipped", "dd_unverified", "dd_failed"):
            self.assertRegex(stdout, rf"(?m)^{key}\s+0(?:\.0)?\s*$")

    def test_autoref_counts_only_contexts_with_references(self):
        try:
            import dd.autoref  # noqa: F401
        except ModuleNotFoundError as exc:
            if exc.name != "dd":
                raise
            self.skipTest("optional dd package is absent")
        row = cm_bench._robdd_partial_context_workload(
            Or(Var(0), Var(1)), 2, [{"x0": 0}, {"x0": 1}], output_mode="remaining-vars",
            reference_arrays=[np.array([0, 1], dtype=np.uint8), None],
            sample_rng=np.random.default_rng(1), order_seed=1,
            config=cm_bench.BenchmarkConfig(sizes=(2,), trials=1, seed=1, max_depth=1,
                                           robdd_dd_backend="autoref", sampled_correctness=0),
        )
        self.assertEqual(row["partial_robdd_status"], "ok", row["partial_robdd_error"])
        self.assertEqual(row["partial_robdd_ok_rate"], 1.0)
        self.assertEqual(row["partial_robdd_checked_contexts"], 1)
