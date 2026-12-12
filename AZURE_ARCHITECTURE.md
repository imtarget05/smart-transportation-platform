# Azure architecture

Status: proposal only. Azure subscription, quota, pricing and resources have not been verified.

## LAB

Use Compose and PostgreSQL locally by default. For a bounded cloud exercise, publish the API image to ACR and deploy Azure Container Apps Consumption. Test scale-to-zero with the selected ingress/workload settings. Create Azure PostgreSQL only for a time-boxed managed database exercise and remove it afterwards. Managed identity accesses Key Vault and Blob Storage. Functions or Container Apps Jobs remain optional until an actual asynchronous job is needed.

## PRODUCTION_REFERENCE

Cloudflare reaches a private origin path. Container Apps Environment integrates with a VNet. PostgreSQL Flexible Server uses private networking, private DNS, backups and alerts. Service Bus handles queued work. Blob Storage stores policy documents and exports. ACR holds scanned images. Key Vault and managed identity provide secrets access. Azure Monitor and OpenTelemetry collect telemetry. Set RPO/RTO before selecting availability tiers.

```mermaid
flowchart TB
  CF[Cloudflare edge] -->|tunnel connector| Env[Container Apps Environment]
  Env --> API[FastAPI API]
  API --> DB[(Private PostgreSQL)]
  API --> Queue[Service Bus]
  API --> Storage[Blob Storage]
  API --> Vault[Key Vault]
  API --> Monitor[Azure Monitor / OTEL]
  Jobs[Functions or ACA Jobs] --> Queue
```

References: [Container Apps scaling](https://learn.microsoft.com/azure/container-apps/scale-app), [networking](https://learn.microsoft.com/azure/container-apps/networking), [managed identities](https://learn.microsoft.com/azure/container-apps/managed-identity), [PostgreSQL networking](https://learn.microsoft.com/azure/postgresql/flexible-server/concepts-networking), [Azure budgets](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets).
