# CloudWatchdog Security Architecture & Policy

CloudWatchdog is engineered with defense-in-depth controls from initial architecture through CI/CD and runtime execution.

---

## 1. SSRF (Server-Side Request Forgery) Protection

Because CloudWatchdog accepts customer-supplied URLs and executes server-side HTTP/TLS checks, SSRF is treated as a Tier-1 threat. Controls in `backend/app/core/ssrf.py` and `backend/app/monitoring/checker.py`:

- **Protocol Allowlist:** Only `http://` and `https://` schemes are accepted. Embedded credentials (`user:pass@host`) are rejected.
- **Hostname Blocklist:** Rejects `localhost`, `localhost.localdomain`, `metadata.google.internal`, `metadata.aws.internal`, and `*.local`, `*.internal`, `*.localhost`, `*.arpa` suffixes.
- **Pre-Connection DNS Resolution & IP Filtering:** Every URL is resolved via `socket.getaddrinfo` both at **monitor creation/update** and **immediately prior to every check** (mitigating DNS rebinding). All returned IPv4/IPv6 addresses (including IPv4-mapped IPv6 `::ffff:127.0.0.1`) are rejected if they fall inside:
  - Loopback (`127.0.0.0/8`, `::1`)
  - Private RFC 1918 (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`)
  - Link-local & AWS IMDSv1/v2 (`169.254.0.0/16`, `fe80::/10`, `fd00:ec2::254/128`)
  - CGNAT (`100.64.0.0/10`)
  - Multicast, reserved, or unspecified ranges
- **Redirect Blocking:** `httpx.AsyncClient(follow_redirects=False)` prevents attackers from returning `302 Found -> http://169.254.169.254/latest/meta-data/`.
- **Resource Bounds:** Hard cap of 10s request timeout and 128 KB response inspection cap.

## 2. Authentication & Multi-Tenant Isolation

- **Production Auth:** Amazon Cognito User Pools with verified email, strong password policy, and API Gateway HTTP API JWT Authorizer (`RS256` JWKS validation).
- **Local Parity Auth:** PBKDF2-HMAC-SHA256 (200,000 iterations, random 16-byte salt, constant-time `hmac.compare_digest`) and signed HS256 JWTs.
- **Tenant Isolation:** Every protected API query derives `customer_id` strictly from the verified JWT `sub` claim and scopes all DynamoDB keys to `PK = CUST#<customer_id>`. Customers cannot read or modify another customer's monitors, incidents, alerts, or reports.

## 3. Secrets & Sensitive Data Protection

- **API Monitor Headers:** Customer API tokens (`Authorization`, `X-Api-Key`, etc.) are encrypted at rest with **Fernet** (`AES-128-CBC + HMAC-SHA256`) using a key stored in **AWS SSM Parameter Store (`SecureString`)**. API responses return masked values (`••••1234`) only.
- **No Hardcoded Credentials:** `.env` files are git-ignored; AWS deployments use **IAM Roles** for Lambda and **GitHub OIDC** (`sts:AssumeRoleWithWebIdentity`) for CI/CD — zero long-lived AWS keys stored in GitHub.

## 4. Infrastructure & Network Security

- **Least-Privilege IAM:** Lambda execution role grants only required DynamoDB actions on the single table + indexes, `s3:PutObject`/`GetObject` on the private reports bucket, `ssm:GetParameter` on the single encryption key parameter, `ses:SendEmail`, and `logs:PutLogEvents`.
- **Private Storage:** Frontend and reports S3 buckets enforce `block_public_acls = true`, `block_public_policy = true`, `ignore_public_acls = true`, `restrict_public_buckets = true`, and AES-256 SSE. Frontend is served solely via CloudFront Origin Access Control (OAC) over HTTPS.
- **API Protections:** API Gateway HTTP API throttling (`25 req/s`, burst `50`), sliding-window application rate limiting, strict CORS allowlist, and HTTP security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`).

## 5. Automated Security Verification

- **Gitleaks:** Scans repository commits for accidental secrets on every PR/push.
- **Trivy:** Scans codebase and dependencies for `HIGH` and `CRITICAL` vulnerabilities.
- **Pytest SSRF & Isolation Suite:** Dedicated automated tests verify blocking of `127.0.0.1`, `169.254.169.254`, `10.0.0.1`, `::1`, `::ffff:127.0.0.1`, redirects, and cross-tenant access attempts.
