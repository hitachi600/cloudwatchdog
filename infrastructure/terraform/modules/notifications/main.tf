variable "name_prefix" {
  type = string
}

variable "sender_email" {
  type = string
}

resource "aws_ses_email_identity" "alerts" {
  email = var.sender_email
}

resource "aws_sns_topic" "alerts_fallback" {
  name = "${var.name_prefix}-alerts"
}

output "sns_topic_arn" {
  value = aws_sns_topic.alerts_fallback.arn
}
