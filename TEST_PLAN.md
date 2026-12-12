# Test plan

Current evidence is in `TEST_REPORT.md`. Run PostgreSQL concurrency tests before each DB or booking change. Keep local integration tests independent of Azure. Future LAB checks: container startup/restart, migration from empty DB, health, Tunnel reachability, cache bypass, identity permissions, scale-to-zero behavior, queue retries, backup restore and cost teardown. Rust/WASM is optional and requires a benchmark against TypeScript for latency, bundle size and resource usage before adoption.
