# Architecture decision record

## Accepted: Azure + Cloudflare target

Date: 2026-12-11. Keep FastAPI and PostgreSQL. Prefer Azure Container Apps Consumption for the transportation cloud-native lab. Use Cloudflare for DNS, edge controls and static assets. Azure remains compute/data authority. This is a proposal, not deployed infrastructure.

## Context and consequences

One cloud provider concentrates learning. Container Apps avoids operating Kubernetes for this workload. Cloudflare Tunnel can avoid a publicly addressed origin, subject to origin compatibility testing. Managed PostgreSQL and networking may cost money even when traffic is idle, so local-first development and temporary cloud labs are required. AWS references in old notes are historical and must not be treated as active target configuration.

## Rust at edge

Defer Rust/WASM until a repeatable benchmark demonstrates an operationally meaningful improvement over TypeScript.
