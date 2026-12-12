locals {
  enabled = var.enable_cloud_resources
  suffix  = "${substr(lower(replace(var.project_name, "-", "")), 0, 12)}${var.resource_suffix}"
  tags    = merge(var.tags, { profile = var.profile })
}

module "azure_base" {
  source   = "./modules/azure_base"
  count    = local.enabled ? 1 : 0
  name     = var.project_name
  location = var.location
  suffix   = local.suffix
  tags     = local.tags
}

module "network" {
  source              = "./modules/network"
  count               = local.enabled && (var.enable_managed_postgres || var.profile == "production_reference") ? 1 : 0
  name                = var.project_name
  location            = var.location
  resource_group_name = module.azure_base[0].resource_group_name
  tags                = local.tags
}

resource "azurerm_container_app_environment" "app" {
  count                          = local.enabled ? 1 : 0
  name                           = "${var.project_name}-env"
  location                       = var.location
  resource_group_name            = module.azure_base[0].resource_group_name
  log_analytics_workspace_id     = module.azure_base[0].log_analytics_workspace_id
  infrastructure_subnet_id       = (var.enable_managed_postgres || var.profile == "production_reference") ? module.network[0].container_apps_subnet_id : null
  internal_load_balancer_enabled = var.profile == "production_reference"
  tags                           = local.tags
}

resource "azurerm_private_dns_zone" "postgres" {
  count               = local.enabled && var.enable_managed_postgres ? 1 : 0
  name                = "privatelink.postgres.database.azure.com"
  resource_group_name = module.azure_base[0].resource_group_name
  tags                = local.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "postgres" {
  count                 = local.enabled && var.enable_managed_postgres ? 1 : 0
  name                  = "${var.project_name}-postgres-link"
  private_dns_zone_name = azurerm_private_dns_zone.postgres[0].name
  virtual_network_id    = module.network[0].vnet_id
  resource_group_name   = module.azure_base[0].resource_group_name
  registration_enabled  = false
}

resource "azurerm_postgresql_flexible_server" "database" {
  count                         = local.enabled && var.enable_managed_postgres ? 1 : 0
  name                          = var.postgres_server_name
  resource_group_name           = module.azure_base[0].resource_group_name
  location                      = var.location
  version                       = "16"
  delegated_subnet_id           = module.network[0].postgres_subnet_id
  private_dns_zone_id           = azurerm_private_dns_zone.postgres[0].id
  public_network_access_enabled = false
  administrator_login           = var.postgres_admin_login
  administrator_password        = var.postgres_admin_password
  sku_name                      = var.profile == "lab" ? "B_Standard_B1ms" : "GP_Standard_D2s_v3"
  storage_mb                    = 32768
  backup_retention_days         = var.profile == "lab" ? 7 : 35
  tags                          = local.tags
  depends_on                    = [azurerm_private_dns_zone_virtual_network_link.postgres]
}

resource "azurerm_container_app" "api" {
  count                        = local.enabled ? 1 : 0
  name                         = "${var.project_name}-api"
  container_app_environment_id = azurerm_container_app_environment.app[0].id
  resource_group_name          = module.azure_base[0].resource_group_name
  revision_mode                = "Single"
  identity { type = "SystemAssigned" }
  registry {
    server   = module.azure_base[0].acr_login_server
    identity = "system"
  }
  template {
    min_replicas = var.profile == "lab" ? 0 : 2
    max_replicas = var.profile == "lab" ? 2 : 10
    container {
      name   = "api"
      image  = var.container_image
      cpu    = 0.5
      memory = "1Gi"
      env {
        name  = "HOLD_SECONDS"
        value = "600"
      }
    }
  }
  ingress {
    external_enabled = var.profile == "lab"
    target_port      = 8000
    transport        = "auto"
    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }
  tags = local.tags
}

resource "azurerm_role_assignment" "acr_pull" {
  count                = local.enabled ? 1 : 0
  scope                = module.azure_base[0].acr_id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_container_app.api[0].identity[0].principal_id
  principal_type       = "ServicePrincipal"
}

resource "azurerm_storage_account" "documents" {
  count                    = local.enabled ? 1 : 0
  name                     = "${local.suffix}docs"
  resource_group_name      = module.azure_base[0].resource_group_name
  location                 = var.location
  account_tier             = "Standard"
  account_replication_type = var.profile == "lab" ? "LRS" : "ZRS"
  min_tls_version          = "TLS1_2"
  tags                     = local.tags
}

resource "azurerm_servicebus_namespace" "jobs" {
  count               = local.enabled ? 1 : 0
  name                = "${var.project_name}-jobs"
  location            = var.location
  resource_group_name = module.azure_base[0].resource_group_name
  sku                 = var.profile == "lab" ? "Basic" : "Standard"
  tags                = local.tags
}

resource "azurerm_servicebus_queue" "notifications" {
  count        = local.enabled ? 1 : 0
  name         = "notifications"
  namespace_id = azurerm_servicebus_namespace.jobs[0].id
}

resource "azurerm_key_vault" "secrets" {
  count                      = local.enabled ? 1 : 0
  name                       = "${local.suffix}-kv"
  location                   = var.location
  resource_group_name        = module.azure_base[0].resource_group_name
  tenant_id                  = data.azurerm_client_config.current[0].tenant_id
  sku_name                   = "standard"
  purge_protection_enabled   = var.profile != "lab"
  soft_delete_retention_days = 7
  rbac_authorization_enabled = true
  tags                       = local.tags
}

data "azurerm_client_config" "current" {
  count = local.enabled ? 1 : 0
}

resource "azurerm_role_assignment" "vault_read" {
  count                = local.enabled ? 1 : 0
  scope                = azurerm_key_vault.secrets[0].id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_container_app.api[0].identity[0].principal_id
  principal_type       = "ServicePrincipal"
}

resource "azurerm_role_assignment" "storage_write" {
  count                = local.enabled ? 1 : 0
  scope                = azurerm_storage_account.documents[0].id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_container_app.api[0].identity[0].principal_id
  principal_type       = "ServicePrincipal"
}

resource "azurerm_role_assignment" "queue_send" {
  count                = local.enabled ? 1 : 0
  scope                = azurerm_servicebus_namespace.jobs[0].id
  role_definition_name = "Azure Service Bus Data Sender"
  principal_id         = azurerm_container_app.api[0].identity[0].principal_id
  principal_type       = "ServicePrincipal"
}

resource "cloudflare_ruleset" "api_cache_bypass" {
  count       = var.enable_cloudflare_rules ? 1 : 0
  zone_id     = var.cloudflare_zone_id
  name        = "Transportation API no-cache"
  description = "Bypass edge cache for business API responses."
  kind        = "zone"
  phase       = "http_request_cache_settings"
  rules = [{
    action            = "set_cache_settings"
    expression        = "starts_with(http.request.uri.path, \"/api/\")"
    description       = "Never cache API responses"
    enabled           = true
    action_parameters = { cache = false }
  }]
}

resource "random_id" "tunnel_secret" {
  count       = var.enable_cloudflare_tunnel ? 1 : 0
  byte_length = 32
}

resource "cloudflare_zero_trust_tunnel_cloudflared" "origin" {
  count         = var.enable_cloudflare_tunnel ? 1 : 0
  account_id    = var.cloudflare_account_id
  name          = "${var.project_name}-origin"
  config_src    = "cloudflare"
  tunnel_secret = random_id.tunnel_secret[0].b64_std
}

resource "cloudflare_zero_trust_tunnel_cloudflared_config" "origin" {
  count      = var.enable_cloudflare_tunnel ? 1 : 0
  account_id = var.cloudflare_account_id
  tunnel_id  = cloudflare_zero_trust_tunnel_cloudflared.origin[0].id
  config = {
    ingress = [
      { hostname = var.cloudflare_hostname, service = var.cloudflare_origin_service },
      { service = "http_status:404" }
    ]
  }
}

resource "cloudflare_dns_record" "tunnel" {
  count   = var.enable_cloudflare_tunnel ? 1 : 0
  zone_id = var.cloudflare_zone_id
  name    = var.cloudflare_hostname
  type    = "CNAME"
  content = "${cloudflare_zero_trust_tunnel_cloudflared.origin[0].id}.cfargotunnel.com"
  proxied = true
  ttl     = 1
}
