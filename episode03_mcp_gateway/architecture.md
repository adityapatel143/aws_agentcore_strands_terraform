# Episode 3 architecture

```text
local agent (uv run …)
  │ 1. client_credentials (client ID + secret read via DescribeUserPoolClient)
  ├──────────────────────────────► Cognito /oauth2/token ─► access token (60 min, cached)
  │ 2. MCP over HTTPS + Bearer token
  ├──────────────────────────────► AgentCore Gateway "playlist-catalog-jwt"
  │                                  ├─ validates issuer, client_id, scope
  │                                  └─ tools/call catalog___lookup_topic
  │                                        │ Gateway role: lambda:InvokeFunction (this function only)
  │                                        ▼
  │                                  Lambda "catalog" (read-only, ARM64, Python 3.13)
  ├──────────────────────────────► Amazon Bedrock
  └──────────────────────────────► AgentCore Memory (Episode 2)
```

* **Inbound:** only tokens from this user pool, for this app client, with the
  `agentcore-playlist/tools` scope, are accepted.
* **Outbound:** the Gateway role is scoped to one Lambda ARN; the Lambda has
  only log permissions.
* **Secrets:** nothing secret in `.env*` files. Terraform state does hold the
  client secret and is git-ignored.
* **Trust:** `GATEWAY_URL` must be `https://`; never send a token to a URL you
  didn't configure. Tool output is untrusted context for the model.
* **Tool naming:** Gateway exposes `<target>___<tool>`; the Lambda strips the
  prefix and rejects unknown tools.

References: [Gateway quickstart](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway-quick-start.html) ·
[Lambda targets](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway-add-target-lambda.html) ·
[Strands MCP](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/tools/mcp-tools/)
