# CloudWatchdog — AWS Cost Estimation & Budget Protection Plan

**Target Region:** `ap-south-1` (Mumbai)  
**Credit Budget:** \$100.00 USD available promotional/sign-up credits  
**Target Consumption (Build + Pilot):** \$20.00 – \$30.00 USD maximum  
**Hard Project Ceiling:** \$30.00 USD (keeping **≥ \$70.00** untouched)  
**Pilot Scope:** Up to 5 customers, 2 monitored URLs/APIs each (10 total monitors), 5-minute check interval (~86,400 checks/month)

---

## 1. AWS Account Plan & Credit Eligibility Verification

> [!IMPORTANT]
> **Verify Account Plan & Billing Before Provisioning:**
> - **Free Plan vs. Paid Plan:** Newer AWS accounts with \$100 sign-up credits may be on the **Free Account Plan** (expires after 6 months or credit exhaustion, blocks out-of-pocket charges, and restricts certain services/features) or the **Paid Account Plan** (credits apply first, then pay-as-you-go). Verify in **AWS Billing & Cost Management → Account Plan** before deploying.
> - **Credit Expiration:** Free-tier promotional credits typically expire **6 months** from account creation.
> - **Credit Exclusions:** Promotional credits **do not** cover **taxes (e.g., 18% GST in India)**, domain registrations, Savings Plans / Reserved Instances, AWS Marketplace third-party products, or paid Support tiers.
> - **Always-Free vs. 12-Month Free Tier:** AWS applies Always-Free / Free-Tier allowances before deducting promotional credits.

### Credit Eligibility by Selected Service

| AWS Service | Role in CloudWatchdog | Credit Eligible? | Free Tier / Always-Free Allowance |
| :--- | :--- | :---: | :--- |
| **Amazon Cognito** | Customer auth, JWT, password reset | Yes | **10,000 MAUs/month** Always Free (Lite/Essentials tiers) |
| **Amazon API Gateway (HTTP API)** | Serverless REST API endpoint | Yes | **1M API calls/month** (first 12 months on legacy; covered by credits otherwise) |
| **AWS Lambda** | API handler, Monitor engine, Reports | Yes | **1M requests + 400,000 GB-sec/month** Always Free |
| **Amazon DynamoDB** | Single-table data store + TTL | Yes | **25 GB storage + 25 provisioned RCU/WCU** Always Free |
| **Amazon S3** | Frontend static files + PDF reports | Yes | Standard pay-as-you-go (covered by credits; small free tier on new accounts) |
| **Amazon CloudFront** | HTTPS CDN for React SPA & status pages | Yes | **1 TB data transfer out/month** Free Tier (S3 → CloudFront transfer is \$0) |
| **Amazon EventBridge** | 5-minute scheduled monitor trigger | Yes | Scheduled rules to Lambda: **\$0.00**; Scheduler: **14M invocations/mo** free |
| **Amazon SES / SNS** | Alert & report email notifications | Yes | SNS email: **1,000 free/mo**; SES: **\$0.10 / 1,000 emails** (sandbox free/low-cost) |
| **Amazon CloudWatch** | Lambda/API logs (7-day retention) & Budget alarms | Yes | **5 GB log ingestion + 5 GB archive/mo** Always Free; **10 alarms** free |
| **AWS SSM Parameter Store** | Encrypted config & alert secrets (Standard) | Yes | **Unlimited Standard parameters (up to 4 KB): \$0.00** |
| **AWS Budgets** | \$10 / \$25 / \$40 / \$50 spend alerts | N/A | First **2 budgets free** |

---

## 2. Expected Monthly Usage & Cost Breakdown (`ap-south-1`)

Calculations below model the **5-customer pilot (10 monitors @ 5-minute interval)** plus realistic dashboard traffic, CI/CD test deployments, and buffer. We show **Gross Cost (without free tier)** vs. **Net Cost (after Always-Free / Free-Tier allowances)** so you see both worst-case credit burn and realistic burn.

### Pilot Workload Assumptions
- **Scheduled Checks:** `10 monitors × 12 checks/hr × 24 hr × 30 days = 86,400 checks/month` (executed in **8,640** batched Lambda runs/month, 1 run every 5 minutes).
- **Dashboard & Status Page API Traffic:** ~50,000 HTTP API requests/month.
- **Database Operations:** ~100,000 writes/month (check results, monitor state updates, incidents) + ~200,000 reads/month; < 100 MB storage with 30-day DynamoDB TTL.
- **Reports & Assets:** ~50 MB React build + ~50 MB generated PDF reports in S3; < 2 GB CloudFront egress/month.
- **Emails:** ~200–500 alert & weekly digest emails/month.
- **CloudWatch Logs:** ~200 MB/month ingested, 7-day retention.

### Detailed Monthly Service Cost Table (`ap-south-1` Rates)

| Service | Pricing Rate (`ap-south-1`) | Expected Monthly Usage | Gross Monthly Cost | Est. Net Monthly Cost (w/ Free Tier) |
| :--- | :--- | :--- | ---: | ---: |
| **AWS Lambda (API + Monitor + Reports)** | \$0.20 / 1M req; \$0.00001667 / GB-sec (x86) or \$0.00001333 (arm64) | ~60k invocations, ~15,000 GB-sec (256–512 MB) | \$0.26 | **\$0.00** |
| **API Gateway (HTTP API)** | \$1.00 / 1M requests | ~50,000 requests | \$0.05 | **\$0.00 – \$0.05** |
| **Amazon DynamoDB** | **Option A (Provisioned 5 RCU / 5 WCU):** Free under Always Free (25 RCU/WCU cap)<br>**Option B (On-Demand):** \$1.25 / 1M WRU, \$0.25 / 1M RRU, \$0.25 / GB-mo | 100k writes, 200k reads, < 0.1 GB | Option A: \$0.00<br>Option B: \$0.20 | **\$0.00** (Provisioned 5/5)<br>or **\$0.18** (On-Demand) |
| **Amazon Cognito** | Free up to 10,000 MAUs (Essentials); \$0.015/MAU after | 5–15 MAUs | \$0.00 | **\$0.00** |
| **Amazon S3** | \$0.025 / GB-mo; \$0.0055 / 1k PUT; \$0.00044 / 1k GET | 0.1 GB, 5k PUT, 10k GET | \$0.04 | **\$0.04** |
| **Amazon CloudFront** | ~\$0.09–\$0.10 / GB out (Asia Pacific); 1 TB/mo free tier | < 2 GB transfer out, ~100k req | \$0.20 | **\$0.00 – \$0.20** |
| **Amazon EventBridge** | \$0.00 for scheduled rule → Lambda | 8,640 triggers/month | \$0.00 | **\$0.00** |
| **Amazon SES / SNS** | SES: \$0.10 / 1k emails; SNS: \$2 / 100k (1k free) | ~500 emails/month | \$0.05 | **\$0.00 – \$0.05** |
| **Amazon CloudWatch Logs** | \$0.50–\$0.57 / GB ingested; \$0.03 / GB-mo stored (5 GB free) | ~0.2 GB/month, 7-day retention | \$0.12 | **\$0.00** |
| **SSM Parameter Store (Standard)** | \$0.00 for Standard parameters | ~5 parameters (app secrets/API key enc key) | \$0.00 | **\$0.00** |
| **Route 53 / Custom Domain** | **Avoided** (using CloudFront `*.cloudfront.net` + HTTP API endpoint) | 0 hosted zones | \$0.00 | **\$0.00** |
| **Total (Steady-State Pilot)** | | | **~\$0.72 – \$0.92 / mo** | **~\$0.04 – \$0.52 / mo** |

### Pilot-Period Total Estimate (3-Month Pilot + Dev/QA Testing + Safety Buffer)

| Phase / Cost Category | Estimated Cost (USD) | Notes |
| :--- | ---: | :--- |
| **Dev & Staging Verification (1–2 months)** | \$1.00 – \$3.00 | Terraform dry runs, integration tests, load/smoke tests |
| **Production Pilot (3 months @ ~\$0.50–\$1.00/mo)** | \$1.50 – \$3.00 | 5 customers, 10 monitors, 5-min checks |
| **Spike / Extra Testing Contingency (load tests, extra environments)** | \$5.00 – \$10.00 | Covers unexpected log spikes, extra API calls, or temporary test stacks |
| **Total Estimated Credit Consumption** | **\$7.50 – \$16.00** | **Well below your \$20–\$30 maximum credit allocation** |
| **Estimated Remaining Credits After Pilot** | **\$84.00 – \$92.50** | Leaves **≥ \$70 untouched** (exceeding your reserve goal) |

---

## 3. Potential Hidden Costs & How CloudWatchdog Prevents Them

1. **AWS KMS Customer-Managed Keys (\$1.00/key/month):**
   - *Risk:* Creating custom KMS CMKs for S3, DynamoDB, and secrets adds \$3+/month per environment.
   - *Mitigation:* Use **AWS-managed encryption keys** (`SSE-S3`, DynamoDB AWS-owned/AWS-managed encryption = **\$0/mo**) and **SSM Parameter Store Standard** with application-level envelope encryption (Fernet key stored in SSM SecureString using AWS-managed `aws/ssm` key = **\$0/mo**).
2. **AWS Secrets Manager (\$0.40/secret/month):**
   - *Risk:* Storing multiple secrets in Secrets Manager has no permanent free tier.
   - *Mitigation:* Use **SSM Parameter Store Standard tier** (\$0.00/mo) for server-side encryption keys and configuration, plus encrypted attributes in DynamoDB for per-customer API monitor headers/tokens.
3. **CloudWatch Logs Retention & Debug Logging (\$0.50–\$0.57/GB):**
   - *Risk:* Never-expiring logs or verbose `DEBUG` logging in the 5-minute monitor loop accumulates ingestion & storage costs.
   - *Mitigation:* Enforce **7-day retention** via Terraform (`retention_in_days = 7`), structured `INFO`/`WARNING`/`ERROR` JSON logs only, and zero payload body logging.
4. **CloudWatch Custom Metrics & Dashboards (\$0.30/metric/mo, \$3.00/dashboard/mo):**
   - *Risk:* Emitting custom CloudWatch metrics per customer/monitor can quickly burn \$10–\$30/month.
   - *Mitigation:* Store monitor metrics (latency, status codes, uptime) in **DynamoDB**, not CloudWatch custom metrics; keep CloudWatch alarms ≤ 5 (within the 10-alarm free tier).
5. **DynamoDB Unbounded Historical Growth:**
   - *Risk:* Check logs every 5 minutes grow indefinitely over months.
   - *Mitigation:* Enable **DynamoDB TTL** (`expires_at` epoch attribute) on raw check-result records (e.g., 30-day retention) and keep daily/weekly aggregated rollups lightweight.
6. **NAT Gateway (\$32+/mo) / VPC Endpoints (\$7+/mo/AZ) / ALB (\$16+/mo):**
   - *Risk:* Putting Lambda inside a VPC with a NAT Gateway immediately consumes ~\$35+/month before a single check runs.
   - *Mitigation:* **Do not place Lambdas in a VPC.** Lambdas run in AWS-managed public-egress space, reaching DynamoDB, S3, Cognito, SES, and external customer URLs at **\$0.00 network appliance cost**.
7. **CloudFront / S3 Unexpected Egress or DDoS:**
   - *Risk:* Public status pages or API endpoints could get scraped/abused.
   - *Mitigation:* API Gateway HTTP API throttling (`throttling_burst_limit`, `throttling_rate_limit`), strict CORS, CloudFront caching headers on static assets, and AWS Budgets alerts at **\$5, \$15, \$30, \$40, and \$45**.
8. **Regional Taxes (e.g., 18% GST in India):**
   - *Risk:* Promotional credits apply to service fees, **not taxes**. Note that if net pre-credit/post-free-tier service usage is ~\$0.50/month and fully covered by credits, tax impact is minimal or zero, but always verify AWS India billing invoices in the console.

---

## 4. Cost Optimization & Safety Strategy

- **Single Batched Monitoring Lambda:** One EventBridge rule every 5 minutes invokes a single `monitor-runner` Lambda (`arm64` Graviton2 for ~20% cheaper GB-second compute) that asynchronously checks all active monitors (up to 10 in pilot) concurrently with `httpx.AsyncClient` and bounded timeouts (e.g., 10s max), finishing in < 3–5 seconds.
- **DynamoDB Provisioned Capacity (5 RCU / 5 WCU):** Fits completely inside the **25 RCU / 25 WCU Always-Free tier** (\$0.00/mo), with a hard cap so runaway bugs cannot generate unbounded on-demand bills. (Switchable via Terraform variable `dynamodb_billing_mode`.)
- **On-Demand / Cached PDF Reports:** Generate PDF reports on request (or weekly summary only for active customers) and cache/store in S3 with a 30-day lifecycle expiration rule (`s3_bucket_lifecycle_configuration`).
- **AWS Budgets Hard-Alert Ladder:** Automated Terraform-provisioned email alerts at **\$5, \$15, \$30, \$40, and \$45** (90% of the \$50 ceiling) so action can be taken immediately.
- **100% Local-First Development:** Build, run, and test the entire stack locally (FastAPI + Moto/DynamoDB Local + React/Vite + Docker Compose) before touching AWS.
