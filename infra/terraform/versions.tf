terraform {
  required_version = "= 1.10.5"
  required_providers {
    azurerm    = { source = "hashicorp/azurerm", version = "= 4.55.0" }
    cloudflare = { source = "cloudflare/cloudflare", version = "= 5.1.0" }
    random     = { source = "hashicorp/random", version = "= 3.6.3" }
  }
  # Initialize with -backend-config=backend/lab.azurerm.hcl after separately
  # creating the state storage account. Never store state in this repository.
  backend "azurerm" {}
}

provider "azurerm" {
  subscription_id = var.azure_subscription_id
  features {}
}

provider "cloudflare" {
  api_token = var.cloudflare_api_token
}
