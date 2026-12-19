variable "tenancy_ocid" {
  description = "Tenancy OCID used to authenticate the provider."
  type        = string

  validation {
    condition     = can(regex("^ocid1\\.tenancy\\.", var.tenancy_ocid))
    error_message = "tenancy_ocid must be an OCI tenancy OCID."
  }
}

variable "region" {
  description = "Region of the snapshot bucket."
  type        = string
  default     = "ap-mumbai-1"
}

variable "compartment_id" {
  description = "Compartment that owns the snapshot bucket."
  type        = string

  validation {
    condition     = can(regex("^ocid1\\.compartment\\.", var.compartment_id))
    error_message = "compartment_id must be a compartment OCID."
  }
}

variable "object_storage_namespace" {
  description = "Object Storage namespace of the tenancy."
  type        = string
}

variable "bucket_name" {
  description = "Bucket that stores the snapshots."
  type        = string
  default     = "drift-baselines"
}

variable "retention_days" {
  description = "Days before a snapshot object is deleted."
  type        = number
  default     = 180

  validation {
    condition     = var.retention_days >= 30 && var.retention_days <= 3650
    error_message = "retention_days must be between 30 and 3650."
  }
}
