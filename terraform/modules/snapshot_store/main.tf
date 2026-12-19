resource "oci_objectstorage_bucket" "snapshots" {
  compartment_id = var.compartment_id
  namespace      = var.object_storage_namespace
  name           = var.bucket_name
  access_type    = "NoPublicAccess"
  storage_tier   = "Standard"
  versioning     = "Enabled"
  freeform_tags  = var.freeform_tags
}

resource "oci_objectstorage_object_lifecycle_policy" "snapshots" {
  namespace = var.object_storage_namespace
  bucket    = oci_objectstorage_bucket.snapshots.name

  rules {
    name        = "expire-old-snapshots"
    action      = "DELETE"
    time_amount = var.retention_days
    time_unit   = "DAYS"
    is_enabled  = true
    target      = "objects"
  }
}
