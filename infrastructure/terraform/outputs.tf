output "frontend_url" {
  description = "HTTPS URL for the React frontend (CloudFront when enabled, otherwise HTTPS API Gateway SPA proxy)"
  value       = var.enable_cloudfront ? "https://${module.frontend_hosting.cloudfront_domain_name}" : module.api.api_endpoint
}

output "api_endpoint" {
  description = "API Gateway HTTP API base URL"
  value       = module.api.api_endpoint
}

output "cognito_user_pool_id" {
  value = module.auth.user_pool_id
}

output "cognito_client_id" {
  value = module.auth.client_id
}

output "dynamodb_table_name" {
  value = module.database.table_name
}

output "frontend_s3_bucket" {
  value = module.frontend_hosting.frontend_bucket_name
}

output "cloudfront_distribution_id" {
  value = module.frontend_hosting.cloudfront_distribution_id
}

output "github_oidc_role_arn" {
  value = module.budget.github_oidc_role_arn
}
