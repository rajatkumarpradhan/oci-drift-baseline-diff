output "bucket_name" {
  description = "Bucket that stores the snapshots."
  value       = module.snapshot_store.bucket_name
}

output "bucket_access_type" {
  description = "Access type of the snapshot bucket."
  value       = module.snapshot_store.bucket_access_type
}

output "retention_days" {
  description = "Days before a snapshot object is deleted."
  value       = module.snapshot_store.retention_days
}

output "lifecycle_rule_name" {
  description = "Name of the expiry rule."
  value       = module.snapshot_store.lifecycle_rule_name
}
