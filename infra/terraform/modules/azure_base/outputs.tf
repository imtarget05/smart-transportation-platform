output "resource_group_name" { value = azurerm_resource_group.project.name }
output "acr_id" { value = azurerm_container_registry.images.id }
output "acr_login_server" { value = azurerm_container_registry.images.login_server }
output "log_analytics_workspace_id" { value = azurerm_log_analytics_workspace.logs.id }
