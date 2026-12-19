"""Tests for the drift CLI."""

import contextlib
import io
import json
import os
import tempfile
import unittest

from driftwatch.cli import EXIT_DRIFT, EXIT_OK, EXIT_USAGE, main

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "..", "samples")
BASELINE = os.path.join(SAMPLES, "baseline.json")
CURRENT = os.path.join(SAMPLES, "current.json")
IGNORE = os.path.join(SAMPLES, "ignore.json")


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def test_drift_fails_the_run_by_default(self):
        code, output, _ = run([BASELINE, CURRENT])
        self.assertEqual(code, EXIT_DRIFT)
        self.assertIn("drift               8 changes, 0 ignored", output)

    def test_json_output_reports_the_change_list(self):
        code, output, _ = run([BASELINE, CURRENT, "--format", "json"])
        self.assertEqual(code, EXIT_DRIFT)
        payload = json.loads(output)
        self.assertEqual(payload["drift"]["changed"], 6)
        self.assertEqual(payload["drift"]["removed"], 1)
        self.assertTrue(payload["blocking"])
        self.assertEqual(len(payload["changes"]), 8)

    def test_ignores_reduce_the_change_count(self):
        _, output, _ = run([BASELINE, CURRENT, "--ignore", IGNORE, "--format", "json"])
        payload = json.loads(output)
        self.assertEqual(payload["drift"]["ignored"], 2)
        self.assertEqual(len(payload["changes"]), 6)

    def test_a_low_threshold_passes_only_when_nothing_serious_drifted(self):
        # the sample pair has high findings, so even a lenient threshold fails
        code, _, _ = run([BASELINE, CURRENT, "--fail-on", "low"])
        self.assertEqual(code, EXIT_DRIFT)

    def test_no_drift_passes(self):
        code, _, _ = run([BASELINE, BASELINE])
        self.assertEqual(code, EXIT_OK)

    def test_a_missing_snapshot_exits_with_usage(self):
        code, output, err = run([BASELINE, "/nonexistent/current.json"])
        self.assertEqual(code, EXIT_USAGE)
        self.assertEqual(output, "")
        self.assertIn("snapshot not found", err)

    def test_a_bad_ignore_file_exits_with_usage(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write('{"not": "a list"}')
        self.addCleanup(os.unlink, handle.name)
        code, _, err = run([BASELINE, CURRENT, "--ignore", handle.name])
        self.assertEqual(code, EXIT_USAGE)
        self.assertIn("must be a list", err)


if __name__ == "__main__":
    unittest.main()
