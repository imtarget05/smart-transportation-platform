output "profile" { value = var.profile }
output "resource_group_name" { value = var.enable_cloud_resources ? module.azure_base[0].resource_group_name : null }
output "container_app_url" { value = var.enable_cloud_resources ? azurerm_container_app.api[0].ingress[0].fqdn : null }
