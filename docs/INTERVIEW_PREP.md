# CloudWatchdog — Fresher Interview & HR Preparation Guide

A complete **Technical + AWS/DevOps + HR** interview preparation guide tailored to a fresher presenting **CloudWatchdog** in software engineering, cloud, or DevOps interviews. Every answer reflects the real architecture, AWS services, security controls, and debugging experience from building and deploying this project.

---

## Part 1: 60-Second Project Pitch ("Tell me about your project")

> "I built **CloudWatchdog**, a serverless website and REST API reliability monitoring SaaS platform built with **React, TypeScript, Tailwind CSS**, **Python FastAPI**, and **AWS** in the `ap-south-1` (Mumbai) region.
>
> Small businesses or startups can register via **Amazon Cognito**, add websites or `GET`/`POST` APIs, monitor HTTP status, latency, and SSL certificate expiry every 5 minutes via **EventBridge + AWS Lambda**, receive **deduplicated email alerts** through **Amazon SES**, share public/private status pages, and download PDF reliability reports.
>
> I designed it around three engineering priorities: **security** (SSRF IP/DNS validation and Fernet-encrypted API headers), **DevOps automation** (Terraform IaC, Docker Compose, GitHub Actions with OIDC, Trivy, and Gitleaks), and **strict FinOps cost control** — running the entire pilot stack within **~\$0.04–\$0.52/month** under a **\$20–\$30** AWS Budget ceiling."

---

## Part 2: Architecture, Backend & System Design Q&A

### Q1. Why did you choose a serverless architecture instead of EC2 or containers on ECS/EKS?
**Answer:**
Because CloudWatchdog's workload is bursty (scheduled 5-minute health checks and periodic dashboard visits), running 24/7 EC2 instances, NAT Gateways (\$32+/month), or RDS would waste money while idle. Using **AWS Lambda (`arm64`)**, **API Gateway HTTP API**, and **DynamoDB** scales to zero when idle and stays within AWS Always-Free / Free-Tier allowances under a strict **\$20–\$30** credit budget.

### Q2. How did you run the same Python FastAPI backend both locally and on AWS Lambda?
**Answer:**
Locally, FastAPI runs via **Uvicorn** against either an in-memory repository or **DynamoDB Local** in Docker Compose. On AWS, the exact same FastAPI app is wrapped with **Mangum** (`backend/lambdas/api_handler.py`) inside an `arm64` Python 3.10 Lambda behind API Gateway HTTP API, using **Boto3** against live DynamoDB, S3, SSM, and SES.

### Q3. Why did you use a single scheduled Monitor Lambda instead of one Lambda per monitored URL?
**Answer:**
Creating separate EventBridge rules and Lambda invocations per URL does not scale cleanly and multiplies cold starts and management overhead. Instead, one EventBridge rule invokes a single `monitor_handler` Lambda every 5 minutes, queries active monitors via DynamoDB `GSI1` (`ACTIVE_MONITORS`), and checks them concurrently using Python `asyncio` + `httpx.AsyncClient` with a concurrency semaphore.

### Q4. Explain your DynamoDB table design (`PK`, `SK`, GSIs, and TTL).
**Answer:**
I used a **single-table design** (`cloudwatchdog-dev-main`) with `PROVISIONED` 5 RCU / 5 WCU (inside the 25 RCU/WCU Always-Free limit):
- **Customer Profile:** `PK = CUST#<id>`, `SK = PROFILE`
- **Monitors:** `PK = CUST#<id>`, `SK = MON#<monitor_id>` (plus `GSI1PK = ACTIVE_MONITORS` so the 5-min scheduler queries active monitors without scanning the table)
- **Check History:** `PK = MON#<monitor_id>`, `SK = CHK#<timestamp>` with **DynamoDB TTL** (`expires_at` = 30 days) so old check records purge automatically at \$0 cost.
- **Incidents & Alert Logs:** `PK = CUST#<id>`, `SK = INC#...` and `ALT#...`
- **Public Status Pages:** `GSI2PK = SLUG#<slug>` for fast lookup of `/status/<slug>` without scanning customers.

### Q5. How do you prevent duplicate alert emails when a website stays down for hours?
**Answer:**
Alerts are triggered only on **state transitions**, not on every failed check:
- When a monitor transitions from `UP` or `UNKNOWN` → `DOWN`, the engine opens **one** `OPEN` incident and sends **one** `DOWN` alert.
- Subsequent failed checks keep the monitor `DOWN` and record Check Log entries, without sending extra emails.
- When a check passes (`DOWN` → `UP`), the open incident updates to `RESOLVED`, computes `duration_seconds`, and sends **one** `RECOVERY` alert.
- SSL alerts also deduplicate by tracking `last_ssl_alert_threshold` across `[30, 14, 7, 3, 1]` days remaining.

---

## Part 3: Security & Networking Q&A

### Q6. What is SSRF, and how did you protect CloudWatchdog against it?
**Answer:**
**Server-Side Request Forgery (SSRF)** happens if a user enters an internal URL (like `http://169.254.169.254/latest/meta-data/` or `http://127.0.0.1`) to trick our monitoring Lambda into probing internal AWS metadata or private networks.
In `backend/app/core/ssrf.py` and `checker.py`, I implemented defense-in-depth:
1. Only `http://` and `https://` are allowed (embedded `user:pass@` credentials blocked).
2. Blocked hostnames like `localhost`, `*.local`, `*.internal`, and metadata hosts.
3. **Pre-connection DNS resolution (`socket.getaddrinfo`)** both on monitor creation and immediately before every HTTP check (mitigating DNS rebinding), rejecting loopback, RFC1918 private, CGNAT, link-local/IMDS, and IPv4-mapped IPv6 (`::ffff:127.0.0.1`) addresses.
4. Disabled automatic HTTP redirects (`follow_redirects=False`) so a public URL cannot redirect `302` to an internal IP.

### Q7. How do you protect sensitive customer API keys and headers?
**Answer:**
Custom API monitor headers (such as `Authorization` or `X-Api-Key`) are encrypted before saving to DynamoDB using **Fernet (AES-128-CBC + HMAC-SHA256)**. The encryption key is stored in **AWS SSM Parameter Store (`SecureString`)** instead of Secrets Manager (saving \$0.40/secret/month), and API responses return masked values like `••••9876`.

### Q8. How is customer data isolated in a multi-tenant setup?
**Answer:**
Every protected API route goes through the API Gateway **Cognito JWT Authorizer** and FastAPI's `get_current_customer` dependency, which extracts `customer_id` strictly from the verified JWT `sub` claim—never from a client-supplied user ID. All DynamoDB partition keys are scoped to `CUST#<customer_id>`, verified by automated tenant-isolation integration tests.

---

## Part 4: Real Challenges & Debugging Stories (Great for Interviews!)

### Q9. Tell me about a real bug or cloud issue you faced while deploying to AWS and how you solved it.
**Pick any of these real experiences from this project:**
1. **CloudFront Account Verification Block:**
   - *Problem:* `terraform apply` failed with `AccessDenied: Your account must be verified before you can add new CloudFront resources` on the new AWS Free Account.
   - *Solution:* I kept both S3 buckets 100% private, added an `enable_cloudfront` toggle in Terraform, and served the React SPA from the private S3 bucket over **HTTPS** via API Gateway + Lambda (`serve_spa`), giving a live HTTPS URL at \$0 extra cost while keeping CloudFront ready to enable once verified.
2. **60-Minute Cognito ID Token Expiration (`HTTP 401`):**
   - *Problem:* After staying logged in for ~60 minutes, creating a monitor returned `HTTP 401`.
   - *Solution:* I added automatic Cognito session refresh (`cognitoUser.getSession`) in the frontend API client so expired ID tokens transparently refresh using Cognito's refresh token, and fixed Lambda `index.html` caching so browsers always load the latest JS bundle.
3. **Windows → Linux `arm64` Lambda Packaging Issue:**
   - *Problem:* Running `pip install` on Windows downloads `win_amd64` native wheels (`cryptography`, `pydantic_core`), which fail on Linux `arm64` Lambda.
   - *Solution:* Updated `scripts/build-lambdas.ps1` to pass `--platform manylinux2014_aarch64 --implementation cp --python-version 3.10 --only-binary=:all:` and excluded `boto3` (provided natively by Lambda), shrinking the deployment zip from `43.66 MB` to `20.48 MB`.
4. **Amazon SES Emails Landing in Spam:**
   - *Problem:* SES accepted and sent emails (`SentLast24Hours: 3.0`), yet Gmail hid them from Primary Inbox because self-sending `gmail.com` → `gmail.com` via `amazonses.com` without a paid domain fails DMARC alignment.
   - *Solution:* Verified DynamoDB `ALT#` audit logs + SES quota, located the alerts in Gmail Spam, and marked them safe (and documented custom-domain DKIM as the next step for production).

---

## Part 5: DevOps & Cost Optimization Q&A

### Q10. How did you implement CI/CD and security scanning without storing AWS secret keys in GitHub?
**Answer:**
In `.github/workflows/ci.yml` and `deploy.yml`, CI runs Ruff linting, 26 Pytest unit/integration tests (using `moto` to emulate AWS DynamoDB), TypeScript/Vite build, **Gitleaks** secret scanning, **Trivy** vulnerability scanning, and `terraform fmt`/`validate`. Deployments use **GitHub OIDC** (`sts:AssumeRoleWithWebIdentity` via `aws-actions/configure-aws-credentials`) so zero long-lived AWS IAM access keys are stored in GitHub Secrets.

### Q11. How did you keep AWS spending inside a strict \$20–\$30 credit limit?
**Answer:**
- Built and tested locally first (FastAPI + Moto + React) before provisioning AWS.
- Avoided NAT Gateways, EC2, RDS, ALB, EKS, Secrets Manager (\$0.40/secret/mo), and KMS CMKs (\$1/key/mo).
- Used `arm64` Lambdas (20% cheaper compute), Provisioned 5/5 DynamoDB (Always Free), 7-day CloudWatch Log retention, 30-day DynamoDB TTL & S3 lifecycle expiry, and an **AWS Budget** guardrail (`cloudwatchdog-dev-monthly-credit-guard`) at \$20/month.
- Configured EventBridge `disable-rule` so background checks can be paused anytime when not demoing (bringing idle storage cost down to ~\$0.01–\$0.04/month).

---

## Part 6: Fresher HR Questions & Answers

### Q12. Walk me through your background and why you chose this project.
**Sample Answer:**
> "I am a fresher passionate about full-stack engineering, cloud architecture, and DevOps. Instead of building a simple static CRUD app, I wanted to build a real multi-tenant SaaS product from scratch—solving real problems like SSRF security, asynchronous monitoring, automated email alerts, Terraform IaC, and strict cloud cost engineering—so I can understand how production cloud software actually runs."

### Q13. What was the hardest part of this project as a fresher, and what did you learn?
**Sample Answer:**
> "Integrating everything end-to-end across local development and live AWS was the biggest learning curve—especially debugging Cognito JWT expiration, cross-compiling `arm64` Python Lambda dependencies from Windows, and designing single-table DynamoDB keys. It taught me to test locally first with automated tests (`pytest` and `moto`), read CloudWatch logs systematically when something fails, and always design for security and cost from day one."

### Q14. What are your strengths and one area you are actively improving?
**Sample Answer:**
> "**Strength:** I learn fast by building end-to-end systems and debugging root causes cleanly using logs and automated tests.
> **Area I'm improving:** Earlier I spent too much time testing manually through the UI, so in this project I built a 26-test automated Pytest suite (unit + Moto integration) and CI checks so I catch regressions automatically."

### Q15. Why should we hire you as a fresher?
**Sample Answer:**
> "Even as a fresher, I don't just write isolated code—I think about the whole lifecycle: clean APIs, responsive React UI, security vulnerabilities like SSRF and secret encryption, Terraform automation, CI/CD pipelines, and cloud cost control. I can ramp up quickly on your stack and contribute to real production features with strong engineering discipline."

### Q16. What would you improve in CloudWatchdog next if given more time?
**Sample Answer:**
1. Verify a custom domain with Route 53 + CloudFront OAC + DKIM/SPF on Amazon SES so alert emails always pass DMARC and land directly in Primary Inbox.
2. Add multi-region checks (checking endpoints from both `ap-south-1` and `us-east-1` to eliminate single-region false positives) and Slack/Discord webhook alerts.
3. Add Terraform remote state (`S3` + state locking) for multi-developer team collaboration.

---

## Quick Pre-Interview Demo Checklist (5 Minutes Before Any Interview)
1. Re-enable 5-min checks if needed:
   ```powershell
   aws events enable-rule --name cloudwatchdog-dev-5min-schedule --region ap-south-1
   ```
2. Open **https://o2kqlftk45.execute-api.ap-south-1.amazonaws.com**, verify Dashboard + Monitor Details + Status Page + Reports load cleanly.
3. After the interview, pause background checks again to preserve credits:
   ```powershell
   aws events disable-rule --name cloudwatchdog-dev-5min-schedule --region ap-south-1
   ```
