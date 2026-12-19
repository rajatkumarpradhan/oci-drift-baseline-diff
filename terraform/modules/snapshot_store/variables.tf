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

  validation {
    condition     = can(regex("^[a-zA-Z0-9]{1,64}$", var.object_storage_namespace))
    error_message = "object_storage_namespace must be 1-64 alphanumeric characters."
  }
}

variable "bucket_name" {
  description = "Bucket that stores one snapshot object per day."
  type        = string
  default     = "drift-baselines"

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{2,62}$", var.bucket_name))
    error_message = "bucket_name must be lowercase alphanumeric with hyphens, 3-63 characters."
  }
}

variable "retention_days" {
  description = "Days before an archived snapshot is deleted. Must be at least 30 so a month of history survives."
  type        = number
  default     = 180

  validation {
    condition     = var.retention_days >= 30 && var.retention_days <= 3650 && floor(var.retention_days) == var.retention_days
    error_message = "retention_days must be a whole number between 30 and 3650."
  }
}

variable "freeform_tags" {
  description = "Free-form tags applied to every resource."
  type        = map(string)
  default     = {}
}
