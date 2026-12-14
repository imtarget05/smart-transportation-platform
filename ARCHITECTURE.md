# Architecture

FastAPI handles fleet maintenance and passenger trip/booking requests. SQLAlchemy manages transaction boundaries. PostgreSQL owns seat availability and fleet records. A transaction locks the trip row before claiming a seat, and a partial unique index prevents duplicate active holds even if a caller bypasses the application lock. Inspection submission, defect capture, work-order creation and audit are committed atomically. Alembic manages schema changes. The AI layer is not part of booking or vehicle maintenance. This implementation currently runs locally with Docker Compose.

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
# Transportation data and assistant layer

- The FastAPI service serves maintenance document ingestion, role-scoped hybrid retrieval and the daily analytics API. PostgreSQL 16 with pgvector stores 384-dimensional vectors, full-text indexes and idempotent daily vehicle facts.
- The local RAG demo uses deterministic SHA-256 feature-hashing embeddings and extractive answers with source citations. Prompt injection patterns and insufficient evidence are refused. No external LLM is configured, so inference tokens and estimated model cost are zero.
- `mcp/server.py` runs as a separate MCP Streamable HTTP service. Three read-only tools share JWT identity and role authorization: drivers/mechanics/admins can read fleet summaries; mechanics/admins can search workshop orders.
- `etl.py` builds daily facts for inspections, defects, critical defects, opened work orders and completed work orders. Rebuilds are idempotent by `(report_date, vehicle_id)`.
