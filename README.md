# OCI drift baseline diff

Compares two snapshots of the same tenancy and reports what changed, ranked by
what the change means rather than by how big the diff is.

A resource that moved compartments is a cost and ownership change. A disabled
events rule is a monitoring gap. A renamed instance is noise. A plain diff
shows all three as one line of JSON.

## What it does

- Loads two snapshots (a baseline and today's) and reports additions,
  removals and per-attribute changes.
- Scores each attribute type, so a compartment move or a disabled rule fails
  the run while a rename does not.
- Applies an ignore file with reasons attached, so an accepted change stays
  visible instead of disappearing.
- Reports a drift score (the fraction of baseline resources that did not
  change) and exits non-zero at a configurable severity threshold.

## Quick start

```bash
python3 -m driftwatch.cli samples/baseline.json samples/current.json
python3 -m driftwatch.cli samples/baseline.json samples/current.json --ignore samples/ignore.json --format json
```

The sample pair is a four resource baseline against a current snapshot with a
compartment move, a stopped instance, a resize, a deleted bucket, a disabled
events rule, a rename and a new instance. Measured output:

```
drift               8 changes, 0 ignored (critical 0, high 4, medium 2, low 2)
```

With the sample ignore file: `6 changes, 2 ignored`.

## Terraform: where the snapshots live

`terraform/modules/snapshot_store` creates the bucket that holds one snapshot
object per day: `NoPublicAccess`, versioned, with a lifecycle rule that expires
objects after the configured retention. Retention under 30 days is rejected, so
a month of history always survives a bad deploy.

## Tests

```bash
python3 -m unittest discover -s tests -v     # 31 tests
cd terraform/environments/dev
terraform init -backend=false
terraform test                                # 3 runs, 5 assertions, 1 expected failure
```

The Python suite covers snapshot parsing, every change kind, the attribute
severities, ignore rules, the score, the sample pair and the CLI's exit codes.
The Terraform tests plan against `mock_provider "oci"` and assert the bucket is
private and versioned with the configured expiry.

## Deployment status

**Not deployed.** No bucket has been created in a live tenancy and no snapshot
in `samples/` came from one: both are hand-written fixtures. The Terraform has
been through `terraform fmt -check`, `terraform validate` and `terraform test`
with a mocked provider only. Running this for real needs a snapshot exporter
(one JSON file per run), a tenancy OCID and a bucket to write to, none of which
are configured here.

## Layout

```
driftwatch/        snapshot model, diff rules, CLI
samples/           baseline, current and an ignore file
docs/              rule and severity reference
terraform/modules/ snapshot bucket with expiry
terraform/environments/dev  environment plus mocked tests
tests/             unittest suite
```
