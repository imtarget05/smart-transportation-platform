variable "azure_subscription_id" {
  type    = string
  default = null
}
variable "location" {
  type    = string
  default = "southeastasia"
}
variable "project_name" {
  type    = string
  default = "smart-transport"
}
variable "resource_suffix" {
  type    = string
  default = "lab001"
  validation {
    condition     = can(regex("^[a-z0-9]{4,8}$", var.resource_suffix))
    error_message = "resource_suffix must be 4-8 lowercase letters or numbers and globally unique names must be checked before deployment."
  }
}
variable "profile" {
  type    = string
  default = "lab"
  validation {
    condition     = contains(["lab", "production_reference"], var.profile)
    error_message = "profile must be lab or production_reference."
  }
}
variable "enable_cloud_resources" {
  type    = bool
  default = false
}
variable "container_image" {
  type    = string
  default = "mcr.microsoft.com/azuredocs/containerapps-helloworld:latest"
}
variable "enable_managed_postgres" {
  type    = bool
  default = false
}
variable "postgres_server_name" {
  type    = string
  default = null
  validation {
    condition     = !var.enable_managed_postgres || (var.postgres_server_name != null && can(regex("^[a-z0-9-]{3,63}$", var.postgres_server_name)))
    error_message = "Provide a globally unique lowercase Azure PostgreSQL server name when managed PostgreSQL is enabled."
  }
}
variable "postgres_admin_login" {
  type    = string
  default = null
  validation {
    condition     = !var.enable_managed_postgres || (var.enable_cloud_resources && var.postgres_admin_login != null && length(var.postgres_admin_login) >= 3)
    error_message = "Enable cloud resources and provide a PostgreSQL administrator login when managed PostgreSQL is enabled."
  }
}
variable "postgres_admin_password" {
  type      = string
  sensitive = true
  default   = null
  validation {
    condition     = !var.enable_managed_postgres || (var.postgres_admin_password != null && length(var.postgres_admin_password) >= 16)
    error_message = "Provide a strong PostgreSQL administrator password through a secret input when managed PostgreSQL is enabled."
  }
}
variable "enable_cloudflare_rules" {
  type    = bool
  default = false
}
variable "enable_cloudflare_tunnel" {
  type    = bool
  default = false
}
variable "cloudflare_account_id" {
  type    = string
  default = null
}
variable "cloudflare_zone_id" {
  type    = string
  default = null
}
variable "cloudflare_hostname" {
  type    = string
  default = null
}
variable "cloudflare_origin_service" {
  type    = string
  default = null
}
variable "cloudflare_api_token" {
  type      = string
  sensitive = true
  default   = null
  validation {
    condition = !(var.enable_cloudflare_rules || var.enable_cloudflare_tunnel) || (
      var.cloudflare_api_token != null && var.cloudflare_account_id != null && var.cloudflare_zone_id != null &&
      (!var.enable_cloudflare_tunnel || (var.cloudflare_hostname != null && var.cloudflare_origin_service != null))
    )
    error_message = "Provide the Cloudflare token, account ID, zone ID, hostname and origin service required by enabled edge resources."
  }
}
variable "tags" {
  type    = map(string)
  default = { application = "smart-transportation", managed_by = "terraform" }
}
