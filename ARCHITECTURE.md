# Architecture

FastAPI handles trip and booking requests. SQLAlchemy manages transaction boundaries. PostgreSQL owns seat availability. A transaction locks the trip row before claiming a seat, and a partial unique index prevents duplicate active holds even if a caller bypasses the application lock. Alembic manages schema changes. The AI layer is not part of booking. This implementation currently runs locally with Docker Compose.

## Target deployment profiles

```mermaid
flowchart LR
  User --> CF[Cloudflare DNS / WAF / Turnstile]
  CF --> Worker[Workers + Static Assets]
  Worker --> Tunnel[Cloudflare Tunnel]
  Tunnel --> ACA[Azure Container Apps Consumption]
  ACA --> PG[(Azure PostgreSQL)]
  ACA --> SB[Azure Service Bus]
  ACA --> Blob[Blob Storage]
  Jobs[Functions / Container Apps Jobs] --> SB
  ACA --> KV[Key Vault via Managed Identity]
```

LAB uses local PostgreSQL and Compose. A budgeted Azure trial can use Container Apps and temporary managed PostgreSQL after Phase 1. `PRODUCTION_REFERENCE` adds VNet integration, private database access, managed identity, backups, monitoring and explicit recovery objectives. Neither target profile is deployed yet.
