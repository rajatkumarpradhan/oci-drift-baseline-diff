output "bucket_name" {
  description = "Bucket that stores the snapshots."
  value       = oci_objectstorage_bucket.snapshots.name
}

output "bucket_access_type" {
  description = "Access type of the snapshot bucket."
  value       = oci_objectstorage_bucket.snapshots.access_type
}

output "bucket_versioning" {
  description = "Versioning state of the snapshot bucket."
  value       = oci_objectstorage_bucket.snapshots.versioning
}

output "retention_days" {
  description = "Days before a snapshot object is deleted."
  value       = var.retention_days
}

output "lifecycle_rule_name" {
  description = "Name of the expiry rule."
  value       = one([for rule in oci_objectstorage_object_lifecycle_policy.snapshots.rules : rule.name])
}
