"""The diff itself: baseline snapshot versus current snapshot."""

from __future__ import annotations

from dataclasses import dataclass

from .model import ATTRIBUTE_SEVERITIES, IgnoreRule, Snapshot

ADDED = "ADDED"
REMOVED = "REMOVED"
CHANGED = "CHANGED"
SEVERITIES = ("critical", "high", "medium", "low")


@dataclass(frozen=True)
class Drift:
    kind: str
    resource_id: str
    resource_type: str
    attribute: str = ""
    before: str = ""
    after: str = ""
    severity: str = "low"
    ignored_by: str = ""


@dataclass(frozen=True)
class Report:
    drifts: tuple[Drift, ...]
    ignored: tuple[Drift, ...]
    baseline: Snapshot
    current: Snapshot

    def active(self) -> tuple[Drift, ...]:
        return tuple(drift for drift in self.drifts if not drift.ignored_by)

    def severity_counts(self) -> dict[str, int]:
        counts = {severity: 0 for severity in SEVERITIES}
        for drift in self.active():
            counts[drift.severity] = counts.get(drift.severity, 0) + 1
        return counts

    @property
    def blocking(self) -> bool:
        counts = self.severity_counts()
        return counts["critical"] > 0 or counts["high"] > 0

    @property
    def score(self) -> float:
        """Fraction of resources that did not drift, 1.0 for an empty baseline."""

        total = len(self.baseline.resources)
        if not total:
            return 1.0
        changed = {drift.resource_id for drift in self.active()}
        return max(0.0, (total - len(changed)) / total)

    def by_resource(self) -> dict[str, list[Drift]]:
        grouped: dict[str, list[Drift]] = {}
        for drift in self.active():
            grouped.setdefault(drift.resource_id, []).append(drift)
        return grouped


def diff_snapshots(
    baseline: Snapshot,
    current: Snapshot,
    ignore_rules: tuple[IgnoreRule, ...] = (),
) -> Report:
    drifts: list[Drift] = []
    ignored: list[Drift] = []

    for resource_id, before in baseline.resources.items():
        after = current.resources.get(resource_id)
        if after is None:
            drift = Drift(REMOVED, resource_id, before.resource_type, severity="high")
            _classify(drift, ignore_rules, drifts, ignored)
            continue
        before_attributes = before.comparable
        after_attributes = after.comparable
        for attribute in sorted(set(before_attributes) | set(after_attributes)):
            old = before_attributes.get(attribute)
            new = after_attributes.get(attribute)
            if old == new:
                continue
            drift = Drift(
                kind=CHANGED,
                resource_id=resource_id,
                resource_type=before.resource_type,
                attribute=attribute,
                before="" if old is None else old,
                after="" if new is None else new,
                severity=ATTRIBUTE_SEVERITIES.get(attribute, "low"),
            )
            _classify(drift, ignore_rules, drifts, ignored)

    for resource_id, after in current.resources.items():
        if resource_id in baseline.resources:
            continue
        drift = Drift(ADDED, resource_id, after.resource_type, severity="medium")
        _classify(drift, ignore_rules, drifts, ignored)

    return Report(drifts=tuple(drifts), ignored=tuple(ignored), baseline=baseline, current=current)


def _classify(
    drift: Drift,
    ignore_rules: tuple[IgnoreRule, ...],
    drifts: list[Drift],
    ignored: list[Drift],
) -> None:
    for rule in ignore_rules:
        if rule.matches(drift.resource_id, drift.attribute):
            ignored.append(
                Drift(
                    kind=drift.kind,
                    resource_id=drift.resource_id,
                    resource_type=drift.resource_type,
                    attribute=drift.attribute,
                    before=drift.before,
                    after=drift.after,
                    severity=drift.severity,
                    ignored_by=rule.reason or "ignore rule",
                )
            )
            return
    drifts.append(drift)
