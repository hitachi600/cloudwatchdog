variable "name_prefix" { type = string }
variable "aws_region" { type = string }
variable "env_slug" { type = string }
variable "lambda_bundle_path" { type = string }
variable "dynamodb_table_name" { type = string }
variable "dynamodb_table_arn" { type = string }
variable "frontend_bucket_name" { type = string }
variable "frontend_bucket_arn" { type = string }
variable "reports_bucket_name" { type = string }
variable "reports_bucket_arn" { type = string }
variable "cognito_user_pool_id" { type = string }
variable "cognito_client_id" { type = string }
variable "ses_sender_email" { type = string }
variable "sns_topic_arn" { type = string }
variable "cors_origins" { type = string }
variable "max_monitors_per_customer" { type = number }
variable "max_pilot_customers" { type = number }

# Generate 32-byte URL-safe base64 key for Fernet encryption in SSM Standard ($0/mo)
resource "random_bytes" "fernet" {
  length = 32
}

resource "aws_ssm_parameter" "encryption_key" {
  name  = "/cloudwatchdog/${var.env_slug}/encryption_key"
  type  = "SecureString"
  value = replace(replace(random_bytes.fernet.base64, "+", "-"), "/", "_")
}

data "aws_iam_policy_document" "lambda_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda_exec" {
  name               = "${var.name_prefix}-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

data "aws_iam_policy_document" "lambda_least_privilege" {
  statement {
    sid = "DynamoDBAccess"
    actions = [
      "dynamodb:GetItem",
      "dynamodb:PutItem",
      "dynamodb:UpdateItem",
      "dynamodb:DeleteItem",
      "dynamodb:Query",
      "dynamodb:Scan"
    ]
    resources = [
      var.dynamodb_table_arn,
      "${var.dynamodb_table_arn}/index/*"
    ]
  }

  statement {
    sid     = "ReportsAndFrontendS3Access"
    actions = ["s3:PutObject", "s3:GetObject"]
    resources = [
      "${var.reports_bucket_arn}/*",
      "${var.frontend_bucket_arn}/*"
    ]
  }

  statement {
    sid       = "SSMEncryptionKeyRead"
    actions   = ["ssm:GetParameter"]
    resources = [aws_ssm_parameter.encryption_key.arn]
  }

  statement {
    sid       = "NotificationDelivery"
    actions   = ["ses:SendEmail", "ses:SendRawEmail", "sns:Publish"]
    resources = ["*"]
  }

  statement {
    sid = "CloudWatchLogs"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents"
    ]
    resources = [
      "${aws_cloudwatch_log_group.api.arn}:*",
      "${aws_cloudwatch_log_group.monitor.arn}:*"
    ]
  }
}

resource "aws_iam_role_policy" "lambda_inline" {
  name   = "${var.name_prefix}-lambda-policy"
  role   = aws_iam_role.lambda_exec.id
  policy = data.aws_iam_policy_document.lambda_least_privilege.json
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${var.name_prefix}-api"
  retention_in_days = 7
}

resource "aws_cloudwatch_log_group" "monitor" {
  name              = "/aws/lambda/${var.name_prefix}-monitor"
  retention_in_days = 7
}

locals {
  shared_env = {
    APP_ENV                   = var.env_slug
    AUTH_MODE                 = "cognito"
    STORAGE_BACKEND           = "dynamodb"
    MAIL_BACKEND              = "ses"
    REPORT_STORAGE            = "s3"
    DYNAMODB_TABLE_NAME       = var.dynamodb_table_name
    S3_FRONTEND_BUCKET        = var.frontend_bucket_name
    S3_REPORTS_BUCKET         = var.reports_bucket_name
    COGNITO_USER_POOL_ID      = var.cognito_user_pool_id
    COGNITO_CLIENT_ID         = var.cognito_client_id
    SES_SENDER_EMAIL          = var.ses_sender_email
    SNS_TOPIC_ARN             = var.sns_topic_arn
    SSM_ENCRYPTION_KEY_PARAM  = aws_ssm_parameter.encryption_key.name
    CORS_ORIGINS              = var.cors_origins
    MAX_MONITORS_PER_CUSTOMER = tostring(var.max_monitors_per_customer)
    MAX_PILOT_CUSTOMERS       = tostring(var.max_pilot_customers)
    LOG_LEVEL                 = "INFO"
  }
}

resource "aws_lambda_function" "api" {
  function_name    = "${var.name_prefix}-api"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "lambdas.api_handler.handler"
  runtime          = "python3.10"
  architectures    = ["arm64"]
  filename         = var.lambda_bundle_path
  source_code_hash = filebase64sha256(var.lambda_bundle_path)
  memory_size      = 256
  timeout          = 15

  environment {
    variables = local.shared_env
  }

  depends_on = [aws_cloudwatch_log_group.api]
}

resource "aws_lambda_function" "monitor" {
  function_name    = "${var.name_prefix}-monitor"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "lambdas.monitor_handler.handler"
  runtime          = "python3.10"
  architectures    = ["arm64"]
  filename         = var.lambda_bundle_path
  source_code_hash = filebase64sha256(var.lambda_bundle_path)
  memory_size      = 256
  timeout          = 30

  environment {
    variables = local.shared_env
  }

  depends_on = [aws_cloudwatch_log_group.monitor]
}

resource "aws_cloudwatch_event_rule" "five_minutes" {
  name                = "${var.name_prefix}-5min-schedule"
  description         = "Invoke batched CloudWatchdog monitor Lambda every 5 minutes"
  schedule_expression = "rate(5 minutes)"
}

resource "aws_cloudwatch_event_target" "monitor_lambda" {
  rule      = aws_cloudwatch_event_rule.five_minutes.name
  target_id = "monitor-lambda"
  arn       = aws_lambda_function.monitor.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.monitor.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.five_minutes.arn
}

output "api_lambda_invoke_arn" {
  value = aws_lambda_function.api.invoke_arn
}

output "api_lambda_name" {
  value = aws_lambda_function.api.function_name
}
