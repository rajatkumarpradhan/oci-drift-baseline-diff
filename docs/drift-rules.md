# Drift rules

The diff compares two snapshots of the same tenancy taken at different times.
Each snapshot is a list of resources with the attributes worth watching, and the
diff reports three kinds of change.

| Kind | Severity | Meaning |
| --- | --- | --- |
| `REMOVED` | high | A resource in the baseline is gone. Either it was deleted on purpose (then the baseline needs updating) or someone removed infrastructure nobody meant to touch. |
| `ADDED` | medium | A resource that is not in the baseline. Expected during a rollout, worth a look at any other time. |
| `CHANGED` | by attribute | One attribute differs. |

## Attribute severities

| Attribute | Severity | Why |
| --- | --- | --- |
| `compartment_id` | high | The resource moved, which changes who owns it, its policies and its cost centre. |
| `lifecycle_state` | high | `ACTIVE` to `STOPPED` or `TERMINATED` is an outage or a deletion in progress. |
| `is_enabled` | high | A disabled rule, alarm or policy stops protecting anything. |
| `shape` | medium | A resize changes cost and capacity. |
| `defined_tags` | medium | Tag changes move spend between chargeback buckets. |
| `display_name` | low | A rename is noise unless the name is load-bearing. |
| `freeform_tags` | low | Free-form tags are informational. |
| anything else | low | Reported, not alarming. |

## Ignore rules

An ignore file is a JSON list. A rule matches when every field it sets matches:

```json
[
  { "attribute": "display_name", "reason": "renames are tracked in the CMDB" },
  { "resource": "ocid1\\.instance\\.oc1\\.\\.app3", "reason": "scale-out instances are expected" }
]
```

`attribute` matches one attribute name. `resource` is a regular expression
matched against the resource id. A rule with neither is rejected, so an ignore
file cannot silently swallow everything. Ignored changes still appear in the
report with the reason attached; they just do not count towards the severity
totals or the exit code.

## Score and exit codes

The score is the fraction of baseline resources with no active drift. The run
exits `1` when any change at or above `--fail-on` (default `high`) is present,
`0` otherwise, and `2` when a snapshot or the ignore file cannot be read.

## Snapshot shape

```json
{
  "name": "baseline-2026-12-01",
  "taken_at": "2026-12-01T00:00:00Z",
  "resources": [
    {
      "id": "ocid1.instance.oc1..app1",
      "type": "compute_instance",
      "compartment_id": "ocid1.compartment.oc1..prod",
      "lifecycle_state": "ACTIVE",
      "attributes": { "shape": "VM.Standard.E4.Flex", "display_name": "app-1" }
    }
  ]
}
```

Attributes are compared as strings, so a nested object has to be serialised
consistently; the loader does that with sorted keys.
