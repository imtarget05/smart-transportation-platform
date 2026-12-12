# Cost analysis

No subscription, region, Cloudflare plan, quota or current price has been checked. No numerical estimate is asserted.

| Profile | Cost approach | Cost drivers |
|---|---|---|
| LAB | Local Compose as default; short-lived Container Apps exercise; tear down managed DB after test | PostgreSQL compute/storage, logs, registry storage, egress |
| PRODUCTION_REFERENCE | Availability and recovery tiers selected from workload targets | PostgreSQL HA/backups, Service Bus tier, storage, monitoring ingestion, network/private endpoints |

Azure Budgets notify and do not cap spending. NAT Gateway, AKS nodes, PostgreSQL and private endpoints may bill while idle. Set budget alerts and use resource teardown; verify deletion of persistent resources and disks. Cloudflare feature limits depend on plan and account. Pricing review is required before provisioning.
