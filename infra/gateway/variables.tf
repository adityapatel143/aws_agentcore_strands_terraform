variable "enable_harness_gateway" {
  description = "Also create an AWS_IAM (SigV4) Gateway for the Episode 4 Harness."
  type        = bool
  default     = false
}

variable "lambda_log_retention_days" {
  description = "Retention for the catalog Lambda's CloudWatch logs."
  type        = number
  default     = 7
}
