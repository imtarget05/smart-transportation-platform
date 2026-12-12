# Transportation Terraform

This is an initial, opt-in Azure/Cloudflare infrastructure module set. It is not deployed or production-ready. All `enable_*` switches default to false. No apply has been run.

## Profiles

- `profiles/lab.tfvars.example` leaves every cloud resource disabled. Normal development stays on local Compose.
- `profiles/production_reference.tfvars.example` also leaves resources disabled. Before enabling, complete private endpoint/DNS coverage, origin connector deployment, identity review, price estimate and recovery design.

Azure resources currently modeled include Resource Group, ACR, Log Analytics, Container Apps Environment/App, Storage Account, Service Bus queue, Key Vault, Managed Identity/role assignments and optional private-network PostgreSQL. Cloudflare options include API cache bypass and a Tunnel/DNS record. Tunnel connector deployment and Workers Static Assets deployment are not yet implemented. Do not route real traffic through this scaffold.

## Validate offline

```sh
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
```

These checks were run with Terraform 1.10.5. A live `plan` requires Azure credentials and a configured remote backend. No synthetic state file is committed.

## Remote state

The `azurerm` backend is declared without inline credentials. Bootstrap a dedicated storage account and blob container only after cost approval. Copy `backend/lab.azurerm.hcl.example`, fill the approved names, and initialize with Entra authentication. Lock files are committed. State, plans, tfvars and secrets are ignored by Git.

Use short-lived workload federation from GitHub OIDC. Never put service-principal secrets, Cloudflare tokens or database passwords into tfvars or repository files.
