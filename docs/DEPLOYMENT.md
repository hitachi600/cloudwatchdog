# CloudWatchdog Deployment, Verification, Rollback & Cleanup Guide

> [!CAUTION]
> **Cost Safety Gate:** Never run `terraform apply` without first inspecting `terraform plan` output and verifying your AWS Account Plan & Budget alerts in `ap-south-1`. Target spend: **\$30–\$40** (Hard limit: **\$50**).

---

## 1. Deployed AWS Resource Inventory

When Terraform applies `infrastructure/terraform`, it creates **only** serverless/pay-per-use resources tagged with `Project = CloudWatchdog`:

1. **Amazon Cognito:** User Pool + Web App Client.
2. **Amazon DynamoDB:** Single table (`cloudwatchdog-<env>-main`), 2 GSIs, 5 RCU / 5 WCU (Always-Free tier), TTL enabled on `expires_at`.
3. **AWS Lambda (x2, arm64):** `<prefix>-api` and `<prefix>-monitor`.
4. **Amazon CloudWatch Log Groups (x2):** 7-day retention policy.
5. **Amazon EventBridge Rule:** 5-minute schedule triggering `<prefix>-monitor`.
6. **Amazon API Gateway HTTP API (v2):** JWT Authorizer + throttling.
7. **Amazon S3 (x2 private buckets):** Frontend SPA bucket + Reports archive bucket (30-day lifecycle expiry).
8. **Amazon CloudFront:** HTTPS distribution with Origin Access Control (OAC).
9. **Amazon SES Identity + SNS Fallback Topic.**
10. **AWS SSM Parameter Store (Standard):** Encrypted Fernet key parameter.
11. **AWS Budgets:** Monthly cost alert ladder at 25%, 50%, 75%, 90%, and 100% of `$budget_limit_usd`.

---

## 2. Pre-Deployment Checklist (Account & Credits)

1. Log into AWS Console → **Billing and Cost Management → Credits** and confirm `$100` credit balance and expiration date.
2. Check **Account Plan** (Free Plan vs Paid Plan) and verify Cognito, SES (sandbox vs production), API Gateway, and CloudFront availability in `ap-south-1`.
3. Note: SES starts in **Sandbox Mode**, which allows sending alerts to **verified email addresses** (ideal for a 3–5 customer pilot — verify each pilot customer's email in SES before onboarding).

---

## 3. Build Lambda Bundle & Run `terraform plan`

### Windows PowerShell
```powershell
.\scripts\build-lambdas.ps1
cd infrastructure\terraform
terraform init
terraform plan -var-file="environments\dev.tfvars" -var="alert_budget_email=you@example.com" -out=tfplan
```

### Ubuntu WSL / Linux
```bash
bash scripts/build-lambdas.sh
cd infrastructure/terraform
terraform init
terraform plan -var-file="environments/dev.tfvars" -var="alert_budget_email=you@example.com" -out=tfplan
```

---

## 4. Apply Infrastructure & Deploy Frontend (Only After Approval)

```bash
cd infrastructure/terraform
terraform apply tfplan

# Capture outputs
API_URL=$(terraform output -raw api_endpoint)
FE_BUCKET=$(terraform output -raw frontend_s3_bucket)
CF_ID=$(terraform output -raw cloudfront_distribution_id)

# Build and upload React SPA
cd ../../frontend
VITE_API_BASE_URL="$API_URL" npm run build
aws s3 sync dist "s3://$FE_BUCKET" --delete
aws cloudfront create-invalidation --distribution-id "$CF_ID" --paths "/*"
```

---

## 5. Post-Deployment Verification Checklist

- [ ] `GET $API_URL/api/health` returns HTTP `200` with `{"status": "ok"}`.
- [ ] Frontend loads cleanly over HTTPS at `https://<cloudfront_domain>`.
- [ ] Register / sign in works, and `POST /api/monitors` rejects `http://127.0.0.1` and `http://169.254.169.254` with HTTP `400`.
- [ ] Trigger manual check & inspect CloudWatch Logs for `<prefix>-monitor` after 5 minutes.
- [ ] Verify SES identity email confirmation link clicked and test alert delivered.
- [ ] Confirm AWS Budget alert is active in Billing Console.

---

## 6. Rollback Procedure

1. **Application Code Rollback:** Check out the previous known-good Git tag/commit, rebuild `lambda_bundle.zip` and `frontend/dist`, re-run `terraform apply` and `aws s3 sync` + CloudFront invalidation (or restore previous Lambda version alias).
2. **Infrastructure Rollback:** Revert the offending Terraform commit and run `terraform plan` followed by `terraform apply`.

---

## 7. Complete Teardown (`terraform destroy`) & Cleanup Checklist

When ending the pilot or cleaning up a test environment:

```bash
cd infrastructure/terraform
terraform destroy -var-file="environments/dev.tfvars" -var="alert_budget_email=you@example.com"
```

Then run the verification script to ensure zero tagged resources remain:

```bash
bash scripts/destroy-check.sh ap-south-1
```

### Cost & Resource Cleanup Checklist
- [ ] Verify DynamoDB table deleted in `ap-south-1`.
- [ ] Verify S3 frontend and reports buckets deleted.
- [ ] Verify CloudFront distribution disabled and deleted.
- [ ] Verify Lambda functions and CloudWatch Log Groups deleted.
- [ ] Verify API Gateway HTTP API and EventBridge rules deleted.
- [ ] Verify Cognito User Pool deleted.
- [ ] Review **AWS Cost Explorer** 24–48 hours later to confirm `$0.00/day` ongoing spend.
