variable "name_prefix" { type = string }
variable "alert_email" { type = string }
variable "budget_limit_usd" { type = number }
variable "github_repo" { type = string }

# AWS Budget Guardrail: notifies at 25%, 50%, 75%, 90%, 100% of budget_limit_usd (default $40)
resource "aws_budgets_budget" "monthly_cost" {
  name         = "${var.name_prefix}-monthly-credit-guard"
  budget_type  = "COST"
  limit_amount = tostring(var.budget_limit_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  dynamic "notification" {
    for_each = [25, 50, 75, 90, 100]
    content {
      comparison_operator        = "GREATER_THAN"
      threshold                  = notification.value
      threshold_type             = "PERCENTAGE"
      notification_type          = "ACTUAL"
      subscriber_email_addresses = [var.alert_email]
    }
  }
}

# Optional GitHub Actions OIDC Provider & Least-Privilege Deploy Role (zero static AWS keys)
resource "aws_iam_openid_connect_provider" "github" {
  count           = var.github_repo != "" ? 1 : 0
  url             = "https://token.actions.githubusercontent.com"
  client_id_list  = ["sts.amazonaws.com"]
  thumbprint_list = ["6938fd4d98bab03faadb97b34396831e3780aea1", "1c58a3a8518e8759bf075b76b750d4f2df264fcd"]
}

data "aws_iam_policy_document" "github_oidc_assume" {
  count = var.github_repo != "" ? 1 : 0
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.github[0].arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringLike"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["repo:${var.github_repo}:*"]
    }
  }
}

resource "aws_iam_role" "github_deploy" {
  count              = var.github_repo != "" ? 1 : 0
  name               = "${var.name_prefix}-github-oidc-deploy"
  assume_role_policy = data.aws_iam_policy_document.github_oidc_assume[0].json
}

output "github_oidc_role_arn" {
  value = var.github_repo != "" ? aws_iam_role.github_deploy[0].arn : ""
}
