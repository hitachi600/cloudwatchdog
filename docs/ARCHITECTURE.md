# CloudWatchdog Architecture

## High-Level AWS Serverless Diagram

```mermaid
flowchart LR
    Client["Browser / Customer"] -->|HTTPS| CF["CloudFront + S3 (Private OAC)"]
    Client -->|HTTPS + Cognito JWT| APIGW["API Gateway HTTP API"]
    APIGW --> ApiFn["Lambda: api_handler (FastAPI + Mangum, arm64)"]

    EB["EventBridge (rate 5 minutes)"] --> MonFn["Lambda: monitor_handler (Async httpx, arm64)"]
    MonFn -->|SSRF-checked HTTP/TLS| Targets["External Websites & APIs"]

    ApiFn --> DDB["DynamoDB: cloudwatchdog-main (Provisioned 5/5 + TTL)"]
    MonFn --> DDB
    ApiFn --> ReportsS3["S3 Private Reports Bucket (30d expiry)"]
    MonFn --> SES["Amazon SES / SNS Alerts"]
    ApiFn --> SSM["SSM Parameter Store (Fernet Key)"]
    MonFn --> SSM
```

## Single-Table DynamoDB Access Patterns

| Entity | `PK` | `SK` | `GSI1PK` / `GSI1SK` | `GSI2PK` / `GSI2SK` |
| :--- | :--- | :--- | :--- | :--- |
| Customer Profile | `CUST#<id>` | `PROFILE` | `EMAIL#<email>` / `PROFILE` | `SLUG#<slug>` / `PROFILE` |
| Monitor Config | `CUST#<id>` | `MON#<id>` | `ACTIVE_MONITORS` / `CUST#<id>#MON#<id>` | — |
| Check History (TTL) | `MON#<id>` | `CHK#<iso>` | — | — |
| Incident | `CUST#<id>` | `INC#<iso>#<id>` | — | — |
| Alert Audit Log (TTL) | `CUST#<id>` | `ALT#<iso>#<id>` | — | — |
