# Deployment plan

Current deployable scope is local FastAPI + PostgreSQL Compose. Azure/Cloudflare deployment is unimplemented.

1. Complete Phase 1 tests and Docker API startup/restart.
2. Build/push container to ACR using GitHub OIDC and an approval-gated environment.
3. Provision temporary LAB Container Apps and managed PostgreSQL only after budget review.
4. Validate migrations, health, logs, scale behavior and teardown.
5. Add Cloudflare Worker/Static Assets, WAF rules and Tunnel after origin compatibility testing.
6. Keep `production_reference` as plans and code review until security and recovery controls are proven.

No live domain/DNS changes, cloud resources, OIDC setup or terraform apply have occurred.
