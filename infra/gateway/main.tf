data "aws_caller_identity" "current" {}
data "aws_partition" "current" {}
data "aws_region" "current" {}

locals {
  region = data.aws_region.current.region

  # The JWT Gateway is used by the local Strands agent (Episode 3). The IAM
  # Gateway is optional and used by the managed Harness (Episode 4).
  gateways = merge(
    { jwt = { name = "playlist-catalog-jwt", authorizer_type = "CUSTOM_JWT" } },
    var.enable_harness_gateway ? { iam = { name = "playlist-catalog-iam", authorizer_type = "AWS_IAM" } } : {},
  )
}

resource "random_string" "suffix" {
  length  = 8
  special = false
  upper   = false
}

# ---------------------------------------------------------------------------
# Identity provider: Cognito issues machine-to-machine (client credentials)
# access tokens that the JWT Gateway validates.
# ---------------------------------------------------------------------------
resource "aws_cognito_user_pool" "agents" {
  name = "agentcore-playlist-${random_string.suffix.result}"
}

resource "aws_cognito_user_pool_domain" "agents" {
  domain       = "agentcore-playlist-${random_string.suffix.result}"
  user_pool_id = aws_cognito_user_pool.agents.id
}

resource "aws_cognito_resource_server" "gateway" {
  identifier   = "agentcore-playlist"
  name         = "AgentCore playlist Gateway"
  user_pool_id = aws_cognito_user_pool.agents.id

  scope {
    scope_name        = "tools"
    scope_description = "Call tools through the playlist Gateway"
  }
}

resource "aws_cognito_user_pool_client" "agent" {
  name                                 = "playlist-agent"
  user_pool_id                         = aws_cognito_user_pool.agents.id
  generate_secret                      = true
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["client_credentials"]
  allowed_oauth_scopes                 = aws_cognito_resource_server.gateway.scope_identifiers
  supported_identity_providers         = ["COGNITO"]
  access_token_validity                = 60

  token_validity_units {
    access_token = "minutes"
  }
}

# ---------------------------------------------------------------------------
# Tool implementation: a read-only Lambda function.
# ---------------------------------------------------------------------------
data "archive_file" "catalog" {
  type        = "zip"
  source_file = "${path.module}/../../episode03_mcp_gateway/lambda_function.py"
  output_path = "${path.module}/.build/catalog.zip"
}

resource "aws_iam_role" "lambda" {
  name = "agentcore-playlist-catalog-lambda-${random_string.suffix.result}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_cloudwatch_log_group" "catalog" {
  name              = "/aws/lambda/agentcore-playlist-catalog-${random_string.suffix.result}"
  retention_in_days = var.lambda_log_retention_days
}

resource "aws_lambda_function" "catalog" {
  function_name    = "agentcore-playlist-catalog-${random_string.suffix.result}"
  role             = aws_iam_role.lambda.arn
  handler          = "lambda_function.lambda_handler"
  runtime          = "python3.13"
  architectures    = ["arm64"]
  filename         = data.archive_file.catalog.output_path
  source_code_hash = data.archive_file.catalog.output_base64sha256
  timeout          = 10

  depends_on = [aws_cloudwatch_log_group.catalog, aws_iam_role_policy_attachment.lambda_logs]
}

# ---------------------------------------------------------------------------
# Gateway: the role it assumes may invoke only the catalog Lambda.
# ---------------------------------------------------------------------------
resource "aws_iam_role" "gateway" {
  name = "agentcore-playlist-gateway-${random_string.suffix.result}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "bedrock-agentcore.amazonaws.com" }
      Condition = { StringEquals = { "aws:SourceAccount" = data.aws_caller_identity.current.account_id } }
    }]
  })
}

resource "aws_iam_role_policy" "gateway_invoke_lambda" {
  name = "invoke-catalog-lambda"
  role = aws_iam_role.gateway.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "lambda:InvokeFunction"
      Resource = aws_lambda_function.catalog.arn
    }]
  })
}

resource "aws_bedrockagentcore_gateway" "catalog" {
  for_each = local.gateways

  name            = each.value.name
  description     = "AgentCore playlist catalog (${each.value.authorizer_type})"
  role_arn        = aws_iam_role.gateway.arn
  protocol_type   = "MCP"
  authorizer_type = each.value.authorizer_type

  dynamic "authorizer_configuration" {
    for_each = each.value.authorizer_type == "CUSTOM_JWT" ? [1] : []
    content {
      custom_jwt_authorizer {
        discovery_url   = "https://cognito-idp.${local.region}.amazonaws.com/${aws_cognito_user_pool.agents.id}/.well-known/openid-configuration"
        allowed_clients = [aws_cognito_user_pool_client.agent.id]
        allowed_scopes  = aws_cognito_resource_server.gateway.scope_identifiers
      }
    }
  }
}

resource "aws_bedrockagentcore_gateway_target" "catalog" {
  for_each = local.gateways

  # Tools are exposed as "<target name>___<tool name>", e.g. catalog___lookup_topic.
  name               = "catalog"
  gateway_identifier = aws_bedrockagentcore_gateway.catalog[each.key].gateway_id
  description        = "Read-only AgentCore topic catalog"

  credential_provider_configuration {
    gateway_iam_role {}
  }

  target_configuration {
    mcp {
      lambda {
        lambda_arn = aws_lambda_function.catalog.arn

        tool_schema {
          inline_payload {
            name        = "lookup_topic"
            description = "Look up a short description of an AgentCore topic in the demo catalog."

            input_schema {
              type = "object"

              property {
                name        = "topic"
                type        = "string"
                description = "One of runtime, memory, gateway, harness, or observability."
                required    = true
              }
            }
          }
        }
      }
    }
  }

  depends_on = [aws_iam_role_policy.gateway_invoke_lambda]
}

# Non-secret connection settings, read automatically by the Python scripts.
# The Cognito client secret is fetched at run time and never written here.
resource "local_file" "env" {
  filename        = "${path.module}/../../.env.gateway"
  file_permission = "0600"
  content         = <<-EOT
    # Generated by infra/gateway (terraform apply). Do not edit.
    AWS_REGION=${local.region}
    GATEWAY_URL=${aws_bedrockagentcore_gateway.catalog["jwt"].gateway_url}
    GATEWAY_TOKEN_URL=https://${aws_cognito_user_pool_domain.agents.domain}.auth.${local.region}.amazoncognito.com/oauth2/token
    GATEWAY_CLIENT_ID=${aws_cognito_user_pool_client.agent.id}
    GATEWAY_USER_POOL_ID=${aws_cognito_user_pool.agents.id}
    GATEWAY_SCOPE=${join(" ", aws_cognito_resource_server.gateway.scope_identifiers)}
    HARNESS_GATEWAY_ARN=${var.enable_harness_gateway ? aws_bedrockagentcore_gateway.catalog["iam"].gateway_arn : ""}
  EOT

  depends_on = [aws_bedrockagentcore_gateway_target.catalog]
}
