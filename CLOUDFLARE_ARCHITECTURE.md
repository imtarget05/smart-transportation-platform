# Cloudflare architecture

Target design only. Account plan, DNS zone, domain and product entitlements are unverified.

```mermaid
flowchart LR
 Browser --> Edge[DNS / WAF / CDN]
 Edge --> Worker[Workers + Static Assets]
 Worker -->|API, cache bypass| Tunnel[Cloudflare Tunnel]
 Tunnel --> ACA[Azure Container Apps]
 Bot[Turnstile] -. server-validated token .-> Worker
```

Use Workers Static Assets for React and Workers for lightweight routing. Keep business authorization and booking in FastAPI. Bypass cache on API routes by default. Validate Turnstile tokens server-side. Tunnel uses outbound connectors, but connectivity with the chosen Container Apps ingress must be tested in a disposable setup.

References: [Workers Static Assets](https://developers.cloudflare.com/workers/static-assets/), [Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/), [WAF](https://developers.cloudflare.com/waf/), [Turnstile validation](https://developers.cloudflare.com/turnstile/get-started/server-side-validation/).
