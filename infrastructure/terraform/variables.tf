variable "aws_region" {
  description = "Primary AWS deployment region (cost-first Mumbai default)"
  type        = string
  default     = "ap-south-1"
}

variable "environment" {
  description = "Deployment environment label (Development or Production)"
  type        = string
  default     = "Development"
}

variable "env_slug" {
  description = "Short lowercase environment slug for resource naming"
  type        = string
  default     = "dev"
}

variable "owner" {
  description = "Resource owner tag"
  type        = string
  default     = "ProjectOwner"
}

variable "alert_budget_email" {
  description = "Email address for AWS Budgets cost alerts ($5/$15/$30/$40/$45) and SES sender"
  type        = string
}

variable "budget_limit_usd" {
  description = "Monthly AWS Budget ceiling in USD (target $20-$30 max allocation)"
  type        = number
  default     = 25
}

variable "dynamodb_billing_mode" {
  description = "PROVISIONED (5/5 Always Free) or PAY_PER_REQUEST"
  type        = string
  default     = "PROVISIONED"
}

variable "max_monitors_per_customer" {
  description = "Pilot monitor quota per customer"
  type        = number
  default     = 2
}

variable "max_pilot_customers" {
  description = "Maximum customers allowed during pilot"
  type        = number
  default     = 5
}

variable "lambda_bundle_path" {
  description = "Path to zipped Lambda deployment package"
  type        = string
  default     = "./builds/lambda_bundle.zip"
}

variable "github_repo" {
  description = "GitHub repository (owner/repo) allowed to assume OIDC deploy role"
  type        = string
  default     = ""
}

variable "enable_cloudfront" {
  description = "Enable CloudFront OAC distribution (requires verified AWS CloudFront account; false serves SPA privately via HTTPS API Gateway)"
  type        = bool
  default     = false
}
