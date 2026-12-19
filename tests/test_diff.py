"""Tests for snapshot parsing and the diff rules."""

import copy
import os
import unittest

from driftwatch.diff import ADDED, CHANGED, REMOVED, diff_snapshots
from driftwatch.model import IgnoreRule, Snapshot, SnapshotError, load_ignore_rules, load_snapshot

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "..", "samples")

BASELINE = {
    "name": "base",
    "taken_at": "2026-12-01T00:00:00Z",
    "resources": [
        {
            "id": "r1",
            "type": "compute_instance",
            "compartment_id": "c-prod",
            "lifecycle_state": "ACTIVE",
            "attributes": {"shape": "VM.Standard.E4.Flex", "display_name": "one"},
        },
        {
            "id": "r2",
            "type": "objectstorage_bucket",
            "compartment_id": "c-prod",
            "attributes": {"display_name": "two"},
        },
    ],
}


def snapshot(**overrides):
    raw = copy.deepcopy(BASELINE)
    raw.update(overrides)
    return Snapshot.from_dict(raw)


def changed_resource(identifier="r1", **attributes):
    base = {
        "id": identifier,
        "type": "compute_instance",
        "compartment_id": "c-prod",
        "lifecycle_state": "ACTIVE",
        "attributes": {"shape": "VM.Standard.E4.Flex", "display_name": "one"},
    }
    base.update(attributes)
    return base


class SnapshotTest(unittest.TestCase):
    def test_parses_resources(self):
        parsed = snapshot()
        self.assertEqual(len(parsed.resources), 2)
        self.assertEqual(parsed.resources["r1"].resource_type, "compute_instance")

    def test_rejects_a_resource_without_an_id(self):
        with self.assertRaises(SnapshotError):
            Snapshot.from_dict({"name": "x", "resources": [{"type": "t", "compartment_id": "c"}]})

    def test_rejects_duplicate_resource_ids(self):
        with self.assertRaises(SnapshotError):
            Snapshot.from_dict(
                {"name": "x", "resources": [changed_resource(), changed_resource()]}
            )

    def test_rejects_a_missing_resource_list(self):
        with self.assertRaises(SnapshotError):
            Snapshot.from_dict({"name": "x"})

    def test_attributes_are_flattened_for_comparison(self):
        record = snapshot().resources["r1"]
        self.assertEqual(record.comparable["compartment_id"], "c-prod")
        self.assertEqual(record.comparable["shape"], "VM.Standard.E4.Flex")

    def test_non_string_attributes_are_serialised(self):
        raw = changed_resource(attributes={"freeform_tags": {"env": "prod"}})
        record = Snapshot.from_dict({"name": "x", "resources": [raw]}).resources["r1"]
        self.assertEqual(record.comparable["freeform_tags"], '{"env": "prod"}')

    def test_missing_file(self):
        with self.assertRaises(SnapshotError):
            load_snapshot("/nonexistent/snapshot.json")


class DiffTest(unittest.TestCase):
    def test_identical_snapshots_have_no_drift(self):
        report = diff_snapshots(snapshot(), snapshot())
        self.assertEqual(report.drifts, ())
        self.assertEqual(report.score, 1.0)
        self.assertFalse(report.blocking)

    def test_attribute_change_is_reported_with_severity(self):
        current = snapshot(resources=[changed_resource(compartment_id="c-dev"), BASELINE["resources"][1]])
        report = diff_snapshots(snapshot(), current)
        self.assertEqual(len(report.drifts), 1)
        drift = report.drifts[0]
        self.assertEqual(drift.kind, CHANGED)
        self.assertEqual(drift.attribute, "compartment_id")
        self.assertEqual(drift.severity, "high")
        self.assertTrue(report.blocking)

    def test_display_name_change_is_low(self):
        current = snapshot(resources=[changed_resource(attributes={"shape": "VM.Standard.E4.Flex", "display_name": "renamed"}), BASELINE["resources"][1]])
        report = diff_snapshots(snapshot(), current)
        self.assertEqual(report.drifts[0].severity, "low")
        self.assertFalse(report.blocking)

    def test_removed_resource_is_high(self):
        current = snapshot(resources=[BASELINE["resources"][0]])
        report = diff_snapshots(snapshot(), current)
        self.assertEqual([drift.kind for drift in report.drifts], [REMOVED])
        self.assertEqual(report.drifts[0].severity, "high")

    def test_added_resource_is_medium(self):
        extra = changed_resource(identifier="r3")
        current = snapshot(resources=[BASELINE["resources"][0], BASELINE["resources"][1], extra])
        report = diff_snapshots(snapshot(), current)
        self.assertEqual([drift.kind for drift in report.drifts], [ADDED])
        self.assertEqual(report.drifts[0].severity, "medium")

    def test_new_attribute_counts_as_a_change(self):
        current = snapshot(
            resources=[
                changed_resource(attributes={"shape": "VM.Standard.E4.Flex", "display_name": "one", "is_enabled": "false"}),
                BASELINE["resources"][1],
            ]
        )
        report = diff_snapshots(snapshot(), current)
        self.assertEqual(report.drifts[0].attribute, "is_enabled")
        self.assertEqual(report.drifts[0].before, "")
        self.assertEqual(report.drifts[0].after, "false")

    def test_ignore_rule_on_an_attribute(self):
        current = snapshot(resources=[changed_resource(attributes={"shape": "VM.Standard.E5.Flex", "display_name": "one"}), BASELINE["resources"][1]])
        rules = (IgnoreRule(attribute="shape", reason="resize window"),)
        report = diff_snapshots(snapshot(), current, rules)
        self.assertEqual(report.active(), ())
        self.assertEqual(len(report.ignored), 1)
        self.assertEqual(report.ignored[0].ignored_by, "resize window")

    def test_ignore_rule_on_a_resource_pattern(self):
        current = snapshot(resources=[changed_resource(compartment_id="c-dev"), BASELINE["resources"][1]])
        rules = (IgnoreRule(resource_pattern=r"^r1$", reason="test fixture"),)
        report = diff_snapshots(snapshot(), current, rules)
        self.assertEqual(report.active(), ())
        self.assertEqual(len(report.ignored), 1)

    def test_ignore_rule_requires_a_selector(self):
        with self.assertRaises(SnapshotError):
            IgnoreRule.from_dict({"reason": "no selector"})

    def test_score_counts_unchanged_resources(self):
        current = snapshot(resources=[changed_resource(compartment_id="c-dev"), BASELINE["resources"][1]])
        report = diff_snapshots(snapshot(), current)
        self.assertEqual(report.score, 0.5)

    def test_severity_counts_only_active_drift(self):
        current = snapshot(resources=[changed_resource(compartment_id="c-dev"), BASELINE["resources"][1]])
        report = diff_snapshots(snapshot(), current, (IgnoreRule(attribute="compartment_id"),))
        self.assertEqual(report.severity_counts()["high"], 0)

    def test_by_resource_groups_changes(self):
        current = snapshot(
            resources=[
                changed_resource(compartment_id="c-dev", lifecycle_state="STOPPED"),
                BASELINE["resources"][1],
            ]
        )
        grouped = diff_snapshots(snapshot(), current).by_resource()
        self.assertEqual(len(grouped["r1"]), 2)

    def test_empty_baseline_scores_one(self):
        report = diff_snapshots(snapshot(resources=[]), snapshot(resources=[]))
        self.assertEqual(report.score, 1.0)


class SampleTest(unittest.TestCase):
    def setUp(self):
        self.baseline = load_snapshot(os.path.join(SAMPLES, "baseline.json"))
        self.current = load_snapshot(os.path.join(SAMPLES, "current.json"))

    def test_the_sample_pair_reports_eight_changes(self):
        report = diff_snapshots(self.baseline, self.current)
        self.assertEqual(len(report.drifts), 8)
        self.assertEqual(report.severity_counts()["high"], 4)

    def test_the_ignore_file_suppresses_two_changes(self):
        rules = load_ignore_rules(os.path.join(SAMPLES, "ignore.json"))
        report = diff_snapshots(self.baseline, self.current, rules)
        self.assertEqual(len(report.active()), 6)
        self.assertEqual(len(report.ignored), 2)

    def test_the_events_rule_is_flagged_as_disabled(self):
        report = diff_snapshots(self.baseline, self.current)
        events = [drift for drift in report.drifts if drift.resource_id.endswith("events")]
        self.assertEqual(events[0].attribute, "is_enabled")
        self.assertEqual(events[0].severity, "high")

    def test_the_removed_bucket_is_reported(self):
        report = diff_snapshots(self.baseline, self.current)
        removed = [drift for drift in report.drifts if drift.kind == REMOVED]
        self.assertEqual(removed[0].resource_id, "ocid1.bucket.oc1..logs")


if __name__ == "__main__":
    unittest.main()
