output "gateway_url" {
  description = "MCP endpoint of the JWT-protected Gateway (Episode 3)."
  value       = aws_bedrockagentcore_gateway.catalog["jwt"].gateway_url
}

output "harness_gateway_arn" {
  description = "ARN of the IAM-authorized Gateway for the Harness (Episode 4), if enabled."
  value       = var.enable_harness_gateway ? aws_bedrockagentcore_gateway.catalog["iam"].gateway_arn : null
}

output "lambda_function_name" {
  value = aws_lambda_function.catalog.function_name
}
