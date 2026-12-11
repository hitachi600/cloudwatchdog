locals {
  name_prefix = "cloudwatchdog-${var.env_slug}"
}

module "auth" {
  source      = "./modules/auth"
  name_prefix = local.name_prefix
}

module "database" {
  source       = "./modules/database"
  table_name   = "${local.name_prefix}-main"
  billing_mode = var.dynamodb_billing_mode
}

module "notifications" {
  source       = "./modules/notifications"
  name_prefix  = local.name_prefix
  sender_email = var.alert_budget_email
}

module "frontend_hosting" {
  source            = "./modules/frontend_hosting"
  name_prefix       = local.name_prefix
  enable_cloudfront = var.enable_cloudfront
}

module "compute" {
  source                    = "./modules/compute"
  name_prefix               = local.name_prefix
  aws_region                = var.aws_region
  env_slug                  = var.env_slug
  lambda_bundle_path        = var.lambda_bundle_path
  dynamodb_table_name       = module.database.table_name
  dynamodb_table_arn        = module.database.table_arn
  frontend_bucket_name      = module.frontend_hosting.frontend_bucket_name
  frontend_bucket_arn       = module.frontend_hosting.frontend_bucket_arn
  reports_bucket_name       = module.frontend_hosting.reports_bucket_name
  reports_bucket_arn        = module.frontend_hosting.reports_bucket_arn
  cognito_user_pool_id      = module.auth.user_pool_id
  cognito_client_id         = module.auth.client_id
  ses_sender_email          = var.alert_budget_email
  sns_topic_arn             = module.notifications.sns_topic_arn
  cors_origins              = var.enable_cloudfront ? "https://${module.frontend_hosting.cloudfront_domain_name}" : "http://localhost:5173"
  max_monitors_per_customer = var.max_monitors_per_customer
  max_pilot_customers       = var.max_pilot_customers
}

module "api" {
  source                = "./modules/api"
  name_prefix           = local.name_prefix
  aws_region            = var.aws_region
  api_lambda_invoke_arn = module.compute.api_lambda_invoke_arn
  api_lambda_name       = module.compute.api_lambda_name
  cognito_user_pool_id  = module.auth.user_pool_id
  cognito_client_id     = module.auth.client_id
  cors_allow_origin     = var.enable_cloudfront ? "https://${module.frontend_hosting.cloudfront_domain_name}" : "http://localhost:5173"
}

module "budget" {
  source           = "./modules/budget"
  name_prefix      = local.name_prefix
  alert_email      = var.alert_budget_email
  budget_limit_usd = var.budget_limit_usd
  github_repo      = var.github_repo
}
