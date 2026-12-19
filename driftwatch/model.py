"""Snapshot and ignore-rule model for the drift baseline diff."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping as MappingABC
from dataclasses import dataclass, field
from pathlib import Path

ATTRIBUTE_SEVERITIES = {
    "compartment_id": "high",
    "lifecycle_state": "high",
    "shape": "medium",
    "display_name": "low",
    "defined_tags": "medium",
    "freeform_tags": "low",
    "is_enabled": "high",
}


class SnapshotError(ValueError):
    """Raised when a snapshot cannot be read."""


@dataclass(frozen=True)
class ResourceRecord:
    resource_id: str
    resource_type: str
    compartment_id: str
    lifecycle_state: str = "ACTIVE"
    attributes: Mapping[str, str] = field(default_factory=dict)

    @property
    def comparable(self) -> dict[str, str]:
        """Every attribute that can drift, flattened to strings."""

        flattened = {
            "compartment_id": self.compartment_id,
            "lifecycle_state": self.lifecycle_state,
        }
        for key, value in self.attributes.items():
            flattened[key] = value if isinstance(value, str) else json.dumps(value, sort_keys=True)
        return flattened

    @classmethod
    def from_dict(cls, raw: object) -> "ResourceRecord":
        if not isinstance(raw, MappingABC):
            raise SnapshotError("every resource must be an object")
        resource_id = str(raw.get("id") or "").strip()
        resource_type = str(raw.get("type") or "").strip()
        compartment_id = str(raw.get("compartment_id") or "").strip()
        if not resource_id or not resource_type or not compartment_id:
            raise SnapshotError("a resource needs id, type and compartment_id")
        attributes = raw.get("attributes") or {}
        if not isinstance(attributes, MappingABC):
            raise SnapshotError(f"attributes of {resource_id} must be an object")
        return cls(
            resource_id=resource_id,
            resource_type=resource_type,
            compartment_id=compartment_id,
            lifecycle_state=str(raw.get("lifecycle_state") or "ACTIVE"),
            attributes={str(key): value for key, value in attributes.items()},
        )


@dataclass(frozen=True)
class Snapshot:
    name: str
    taken_at: str
    resources: Mapping[str, ResourceRecord]

    @classmethod
    def from_dict(cls, raw: object) -> "Snapshot":
        if not isinstance(raw, MappingABC):
            raise SnapshotError("a snapshot must be a JSON object")
        if not raw.get("name"):
            raise SnapshotError("a snapshot needs a name")
        raw_resources = raw.get("resources")
        if not isinstance(raw_resources, (list, tuple)):
            raise SnapshotError("a snapshot needs a resources list")
        resources: dict[str, ResourceRecord] = {}
        for entry in raw_resources:
            record = ResourceRecord.from_dict(entry)
            if record.resource_id in resources:
                raise SnapshotError(f"resource {record.resource_id} appears twice")
            resources[record.resource_id] = record
        return cls(name=str(raw["name"]), taken_at=str(raw.get("taken_at") or ""), resources=resources)


@dataclass(frozen=True)
class IgnoreRule:
    """Suppress drift on one attribute, or for one resource id pattern."""

    attribute: str = ""
    resource_pattern: str = ""
    reason: str = ""

    def matches(self, resource_id: str, attribute: str) -> bool:
        if self.attribute and self.attribute != attribute:
            return False
        if self.resource_pattern and not re.search(self.resource_pattern, resource_id):
            return False
        return True

    @classmethod
    def from_dict(cls, raw: object) -> "IgnoreRule":
        if not isinstance(raw, MappingABC):
            raise SnapshotError("an ignore rule must be an object")
        attribute = str(raw.get("attribute") or "").strip()
        resource_pattern = str(raw.get("resource") or "").strip()
        if not attribute and not resource_pattern:
            raise SnapshotError("an ignore rule needs an attribute or a resource pattern")
        return cls(attribute=attribute, resource_pattern=resource_pattern, reason=str(raw.get("reason") or ""))


def load_snapshot(path: str | Path) -> Snapshot:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SnapshotError(f"snapshot not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SnapshotError(f"snapshot is not valid JSON: {exc}") from exc
    return Snapshot.from_dict(raw)


def load_ignore_rules(path: str | Path | None) -> tuple[IgnoreRule, ...]:
    if not path:
        return ()
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SnapshotError(f"ignore file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SnapshotError(f"ignore file is not valid JSON: {exc}") from exc
    if not isinstance(raw, (list, tuple)):
        raise SnapshotError("the ignore file must be a list of rules")
    return tuple(IgnoreRule.from_dict(entry) for entry in raw)
