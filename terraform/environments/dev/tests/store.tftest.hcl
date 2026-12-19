# Unit tests for the snapshot store module. The provider is mocked, so the
# tests plan the resources and assert on planned values without credentials.
mock_provider "oci" {}

variables {
  tenancy_ocid             = "ocid1.tenancy.oc1..aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  region                   = "ap-mumbai-1"
  compartment_id           = "ocid1.compartment.oc1..aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  object_storage_namespace = "exampledata"
}

run "plans_a_private_versioned_bucket" {
  command = plan

  assert {
    condition     = module.snapshot_store.bucket_name == "drift-baselines"
    error_message = "the bucket should carry the configured name."
  }

  assert {
    condition     = module.snapshot_store.bucket_access_type == "NoPublicAccess"
    error_message = "snapshots must never be public."
  }

  assert {
    condition     = module.snapshot_store.bucket_versioning == "Enabled"
    error_message = "snapshots should be versioned."
  }

  assert {
    condition     = module.snapshot_store.retention_days == 180 && module.snapshot_store.lifecycle_rule_name == "expire-old-snapshots"
    error_message = "the expiry rule should use the configured retention."
  }
}

run "honours_a_shorter_retention" {
  command = plan

  variables {
    retention_days = 30
  }

  assert {
    condition     = module.snapshot_store.retention_days == 30
    error_message = "a 30 day retention should be accepted."
  }
}

run "rejects_a_retention_under_a_month" {
  command = plan

  variables {
    retention_days = 7
  }

  expect_failures = [var.retention_days]
}
