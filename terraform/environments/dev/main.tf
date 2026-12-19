module "snapshot_store" {
  source = "../../modules/snapshot_store"

  compartment_id           = var.compartment_id
  object_storage_namespace = var.object_storage_namespace
  bucket_name              = var.bucket_name
  retention_days           = var.retention_days
}
