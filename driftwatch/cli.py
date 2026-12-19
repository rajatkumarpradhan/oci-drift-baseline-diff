"""Command line entry point: ``python -m driftwatch.cli baseline.json current.json``."""

from __future__ import annotations

import argparse
import json
import sys

from .diff import diff_snapshots
from .model import SnapshotError, load_ignore_rules, load_snapshot

EXIT_OK = 0
EXIT_DRIFT = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="driftwatch",
        description="Compare two OCI resource snapshots and report drift.",
    )
    parser.add_argument("baseline", help="baseline snapshot JSON")
    parser.add_argument("current", help="current snapshot JSON")
    parser.add_argument("--ignore", help="JSON file with ignore rules")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument(
        "--fail-on",
        choices=("critical", "high", "medium", "low"),
        default="high",
        help="lowest severity that fails the run (default: high)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        baseline = load_snapshot(args.baseline)
        current = load_snapshot(args.current)
        ignore_rules = load_ignore_rules(args.ignore)
    except SnapshotError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE

    report = diff_snapshots(baseline, current, ignore_rules)
    counts = report.severity_counts()
    active = report.active()

    if args.format == "json":
        print(
            json.dumps(
                {
                    "baseline": baseline.name,
                    "current": current.name,
                    "resources": {"baseline": len(baseline.resources), "current": len(current.resources)},
                    "drift": {
                        "added": sum(1 for drift in active if drift.kind == "ADDED"),
                        "removed": sum(1 for drift in active if drift.kind == "REMOVED"),
                        "changed": sum(1 for drift in active if drift.kind == "CHANGED"),
                        "ignored": len(report.ignored),
                    },
                    "score": round(report.score, 4),
                    "severity": counts,
                    "blocking": _blocking(counts, args.fail_on),
                    "changes": [
                        {
                            "kind": drift.kind,
                            "resource_id": drift.resource_id,
                            "resource_type": drift.resource_type,
                            "attribute": drift.attribute,
                            "before": drift.before,
                            "after": drift.after,
                            "severity": drift.severity,
                        }
                        for drift in active
                    ],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(f"baseline            {baseline.name} ({len(baseline.resources)} resources)")
        print(f"current             {current.name} ({len(current.resources)} resources)")
        print(
            f"drift               {len(active)} changes, {len(report.ignored)} ignored "
            f"(critical {counts['critical']}, high {counts['high']}, medium {counts['medium']}, low {counts['low']})"
        )
        print(f"unchanged score     {report.score:.2%}")
        print("")
        for drift in active:
            detail = f"{drift.attribute}: {drift.before or '-'} -> {drift.after or '-'}" if drift.attribute else "resource disappeared" if drift.kind == "REMOVED" else "new resource"
            print(f"[{drift.severity:>8}] {drift.kind:<8} {drift.resource_id:<28} {detail}")

    return EXIT_DRIFT if _blocking(counts, args.fail_on) else EXIT_OK


def _blocking(counts: dict[str, int], fail_on: str) -> bool:
    order = ["critical", "high", "medium", "low"]
    threshold = order.index(fail_on)
    return any(counts[severity] for severity in order[: threshold + 1])


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
