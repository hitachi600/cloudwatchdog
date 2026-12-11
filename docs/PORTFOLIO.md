# CloudWatchdog — Portfolio & Resume Copy

Use the blocks below to add **CloudWatchdog** to your portfolio website, GitHub profile, LinkedIn Featured section, and fresher resume.

---

## 1. Portfolio Project Card

**Title:** CloudWatchdog — Serverless Website & API Reliability Monitoring SaaS  
**Live Demo:** https://o2kqlftk45.execute-api.ap-south-1.amazonaws.com  
**Tech Stack:** `React` · `TypeScript` · `Tailwind CSS` · `Recharts` · `Python 3.10` · `FastAPI` · `AWS Lambda (arm64)` · `API Gateway HTTP API` · `Amazon Cognito` · `DynamoDB` · `Amazon S3` · `EventBridge` · `Amazon SES` · `Terraform` · `Docker` · `GitHub Actions`

**Short Summary:**
> Built and deployed a production-style, multi-tenant website and REST API reliability monitoring SaaS platform on AWS (`ap-south-1`). Customers sign in via Amazon Cognito, monitor websites and `GET`/`POST` APIs on a 5-minute EventBridge schedule, inspect TLS/SSL certificate expiration, receive deduplicated downtime and recovery alerts via Amazon SES, publish public/private status pages, and export PDF reliability reports—engineered to operate within a strict \$20/month AWS Budget ceiling.

### Recommended Portfolio Screenshots
Capture and attach these 5 screens from https://o2kqlftk45.execute-api.ap-south-1.amazonaws.com:
1. **Main Dashboard** (KPI cards + 24h Availability & Latency charts)
2. **Monitor Details** (`HTTPBin POST API` latency chart + Check Log)
3. **SSL Certificates** (`VALID` status & days remaining)
4. **Public Status Page** (`/status/<your-slug>`)
5. **Downloaded PDF Reliability Report** (from **Reports → Download PDF**)

---

## 2. Resume Bullet Points (ATS-Ready)

- **Architected & deployed a multi-tenant serverless SaaS** using **React, TypeScript, Python FastAPI (Mangum), AWS Lambda (`arm64`), API Gateway HTTP API, Cognito, and DynamoDB**, supporting real-time website, `GET`/`POST` API, and SSL certificate monitoring.
- **Implemented defense-in-depth application security**, including pre-connection DNS/IP SSRF blocking (rejecting loopback, RFC1918, CGNAT, link-local/IMDS, and redirects), **Fernet** encryption for API auth headers via **SSM Parameter Store**, and tenant-isolated DynamoDB partitioning.
- **Automated reliability workflows and cost governance** using **EventBridge** (5-minute batched async checks), state-transition alert deduplication via **Amazon SES**, **DynamoDB TTL** (30-day expiry), **Terraform** modular IaC, **Docker Compose**, and **GitHub Actions** CI/CD (Pytest/Moto, Ruff, Gitleaks, Trivy, OIDC).
- **Optimized cloud FinOps**, keeping steady-state pilot infrastructure burn to **~\$0.04–\$0.52/month** in `ap-south-1` with **AWS Budgets** guardrails (`\$20/mo`) and pause/resume scheduler controls.
