# Prototype security model and gaps

## Implemented
- Passwords hashed with Argon2id (argon2-cffi PasswordHasher defaults)
- Short-lived signed access tokens (JWT `exp`, `iss` verification)
- Patient self-service account registration only; privileged account creation through local CLI
- Doctor assignment enforced per organization for individual records
- Research and enterprise expose aggregates, not patient lists or raw measurements
- Model file loaded only from trusted local artifact path; no upload of arbitrary pickle/joblib
- Bounded user input, safe server-generated patient/org identifiers, documented development secrets

## Required before public internet or real patient use
- TLS termination + HSTS, hardened CSP/security headers across all routes
- Brute-force/rate limiting, lockout strategy and alerting, MFA, token revocation/refresh strategy
- Security review of public registration and organization membership invitations
- Audit logging, backup/restore drills, database migration versioning
- Policy-driven consent, export/delete request handling and retention of health data
- At-rest encryption, secret manager, RBAC penetration tests, incident response runbooks
- Tenant-level query/code review and automated property-based isolation tests
- Threat model, dependency vulnerability scanning and compliance assessment

Do **not** expose the default local config to the internet.
