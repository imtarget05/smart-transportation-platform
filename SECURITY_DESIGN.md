# Security design

Status: branch implementation adds OAuth2 bearer-token integration and authorization checks, but this does not make the service internet-ready or production-ready. The OAuth2 URLs and issuer/audience must match a trusted identity provider. The API validates HS256 tokens with a configured secret, issuer, audience, expiry, subject and role; it has no token issuance, refresh or revocation endpoint. Use a unique high-entropy secret through a secret manager and plan key rotation before deployment. `.env.example` values are placeholders only.

- LAB data is synthetic. Bind local databases to localhost and keep secrets in ignored `.env` files.
- Use managed identity, Key Vault, TLS, least-privilege roles, image scanning, dependency scanning and audit logs.
- Validate Turnstile tokens server-side. Treat WAF/bot controls as supplementary, never as authorization.
- `POST /trips` is admin-only. Hold operations require customer role and derive customer identity from validated JWT `sub`; ownership is checked for confirm/cancel.
- Audit events record successful sensitive state changes transactionally with allowlisted metadata; they exclude headers, JWTs and secrets. Retention, access control and tamper-evident export remain deployment concerns.
- Disable edge caching for API responses. Restrict CORS and rate-limit public endpoints.
- `PRODUCTION_REFERENCE` needs threat modeling, authentication/RBAC, data retention, backup/restore testing and security review before exposure.
- No claim of compliance or production readiness.
