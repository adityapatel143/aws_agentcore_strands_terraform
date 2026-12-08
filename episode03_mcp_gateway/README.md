# Episode 3 — MCP tools through AgentCore Gateway

**Goal:** give the memory-enabled agent a tool. The tool is a Lambda function,
exposed by AgentCore Gateway as a Model Context Protocol (MCP) server and
protected with OAuth.

## What you'll learn

1. **MCP** — the agent *discovers* tools at start-up (`tools/list`) instead of
   hard-coding them; Strands' `MCPClient` turns them into agent tools.
2. **Gateway** — converts MCP calls into Lambda invocations, names tools
   `<target>___<tool>`, and validates inbound JWTs (issuer, client ID, scope).
3. **Two auth hops** — inbound: Cognito access token → Gateway. Outbound:
   Gateway IAM role → `lambda:InvokeFunction` on one function only.

## Code walkthrough

* [lambda_function.py](lambda_function.py) — a read-only catalog. It reads the
  tool name from the Gateway client context and validates input.
* [auth.py](auth.py) — an `httpx.Auth` that gets a client-credentials token
  from Cognito and refreshes it before it expires. The client secret is read
  from Cognito with your AWS credentials, so it never lands in `.env`.
  Set `GATEWAY_BEARER_TOKEN` to use a token from another IdP instead.
* [agent.py](agent.py) — the Episode 2 agent plus `tools=[MCPClient(...)]`.
  `--list-tools` checks auth and discovery without calling the model.
* [infra/gateway/main.tf](../infra/gateway/main.tf) — Cognito, the Lambda,
  roles, the Gateway and its target with an inline tool schema.

## Demo script

1. `--list-tools` → `catalog___lookup_topic` (proves auth + discovery).
2. "Use the catalog to explain AgentCore Gateway." → the agent calls the tool.
3. "What did the catalog say, and what's my favorite topic?" → tool output + Episode 2 memory.

The model decides when to call a tool; confirm calls in the Lambda logs or
Gateway traces rather than assuming them from the wording of the answer.

Next: [setup](setup.md) · [architecture](architecture.md)
