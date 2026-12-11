# CloudWatchdog Pilot Onboarding Runbook

## Pilot Guardrails
- **Maximum Pilot Customers:** 5
- **Maximum Monitors per Customer:** 2 (Websites or REST APIs)
- **Check Interval:** 5 minutes (8,640 batched EventBridge invocations/month)
- **Check History Retention:** 30 days (DynamoDB TTL)

## Onboarding a Pilot Customer
1. If using **Amazon SES Sandbox**, add and verify the customer's alert email address in **AWS SES (`ap-south-1`) → Verified Identities**.
2. Have the customer register on the CloudFront URL (or create their Cognito user).
3. Guide them to add up to 2 monitors (`https://...`), verify SSL inspection, customize their `/status/<slug>` page, and trigger a test notification.
4. Monitor AWS Budgets & Cost Explorer weekly to confirm burn stays well below the \$30–\$40 target.
