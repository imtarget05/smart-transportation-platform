# Network design

Status: target architecture. No VNet, Cloudflare tunnel or DNS has been configured.

## LAB

Local Compose bridge network. PostgreSQL binds to localhost only where feasible. Do not expose database port publicly. Cloud experiments use disposable resources and least-privilege inbound rules.

## PRODUCTION_REFERENCE

```mermaid
flowchart LR
 Internet --> CF[Cloudflare DNS / WAF]
 CF --> Tunnel[Outbound cloudflared connector]
 Tunnel --> ACA[Container Apps Environment in VNet]
 ACA -->|private subnet| PG[(PostgreSQL private endpoint/DNS)]
 ACA --> SB[Service Bus private endpoint]
 ACA --> KV[Key Vault private endpoint]
 ACA --> Blob[Blob private endpoint]
```

Separate ingress/runtime and private data subnets where supported by the chosen Container Apps environment. Restrict egress and use private DNS zones. Verify Cloudflare Tunnel origin protocol and Container Apps ingress behavior before finalizing. No public database endpoint.
