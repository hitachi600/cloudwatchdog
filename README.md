# CloudWatchdog — Small Business Website & API Reliability Monitoring Platform

**CloudWatchdog** is a production-quality, cost-first serverless SaaS platform that helps small businesses, startups, and agencies monitor websites, REST APIs, and SSL certificates, detect outages with deduplicated email alerts, publish status pages, and export PDF reliability reports.

- **Live AWS Demo (`ap-south-1`):** https://o2kqlftk45.execute-api.ap-south-1.amazonaws.com

---

## Key Capabilities

- **Website & REST API Monitoring:** 5-minute automated `GET` and `POST` checks, configurable timeouts, expected status codes, body keyword matching, and latency tracking.
- **SSL Certificate Monitoring:** Live TLS handshake inspection, issuer/expiry tracking, and threshold alerts (`30, 14, 7, 3, 1` days).
- **Deduplicated Incident & Alert Engine:** State-transition alerts (`UP → DOWN`, `DOWN → UP`) prevent alert storms during continuous downtime.
- **Public & Private Status Pages:** Unique shareable `/status/<slug>` pages with live operational status and incident feed.
- **Reliability Reports & PDF Export:** Daily and weekly uptime, downtime duration, latency trends, and downloadable PDFs.
- **Security-First Design:** SSRF protection (blocks localhost, RFC1918 private IPs, link-local/IMDS, IPv6-mapped bypasses, and redirects), Fernet-encrypted API headers, Cognito JWT auth, and least-privilege IAM.
- **AWS Credit Guardrails (`ap-south-1`):** Serverless architecture designed for **\$0.04–\$0.52/month** steady-state pilot burn and **\$7.50–\$16.00** total pilot consumption (staying well under the \$30–\$40 target and \$50 ceiling). See [COST_ESTIMATION.md](COST_ESTIMATION.md).

---

## Quick Start (Local Development)

### Option A: Docker Compose (Recommended Full Stack + DynamoDB Local + Mailpit)

```bash
docker compose up --build
```

- **Frontend UI:** http://localhost:5173
- **Backend API Docs (Swagger):** http://localhost:8000/docs
- **Mailpit Email Inspector:** http://localhost:8025
- **DynamoDB Local:** http://localhost:8001

### Option B: Standalone Local Run (Windows PowerShell)

```powershell
.\scripts\setup-local.ps1
```

Start backend (uses in-memory store if `STORAGE_BACKEND=memory`, or DynamoDB Local):
```powershell
$env:STORAGE_BACKEND="memory"
.\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload --port 8000
```

Start frontend in a second terminal:
```powershell
cd frontend
npm run dev
```

### Option C: Ubuntu WSL / Linux

```bash
bash scripts/setup-local.sh
STORAGE_BACKEND=memory .venv/bin/uvicorn app.main:app --app-dir backend --reload --port 8000
```

---

## Running Tests & Quality Checks

```bash
# Backend unit + integration tests (Pytest + Moto)
PYTHONPATH=backend pytest tests -v

# Python linting
ruff check backend tests monitoring

# Frontend TypeScript & Vite build
cd frontend && npm run build
```

---

## Documentation

- [COST_ESTIMATION.md](COST_ESTIMATION.md) — AWS `ap-south-1` pricing, credit eligibility, hidden-cost mitigations, and \$50 ceiling plan.
- [SECURITY.md](SECURITY.md) — SSRF defenses, Fernet encryption, multi-tenant isolation, and IAM policies.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — Serverless architecture and DynamoDB single-table schema.
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — Terraform plan/apply, verification, rollback, and destroy checklists.
- [docs/PILOT_RUNBOOK.md](docs/PILOT_RUNBOOK.md) — Pilot customer onboarding guide.
