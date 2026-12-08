# Episode 3 setup

Prerequisites: Episode 2 completed (its Memory is reused) and `AWS_PROFILE` set
in this terminal. Run from the repository root.

## 1. Create Cognito, the Lambda tool and the Gateway

```bash
terraform -chdir=infra/gateway init
terraform -chdir=infra/gateway apply
```

Review the plan and type `yes`. It creates a Cognito user pool, domain,
resource server (`agentcore-playlist/tools` scope) and app client; the catalog
Lambda with 7-day log retention; the Gateway role (may invoke only that Lambda);
and a `CUSTOM_JWT` Gateway with one Lambda target. Terraform packages the
Lambda itself, so no console steps or zip tools are needed on any OS.

It writes `.env.gateway` with the Gateway URL and Cognito settings. It
contains no secrets.

## 2. Check authentication and tool discovery

```bash
uv run python -m episode03_mcp_gateway.agent --list-tools
```

Expected output: `catalog___lookup_topic`. This step makes no model call.

## 3. Chat with tools and memory

```bash
uv run python -m episode03_mcp_gateway.agent --actor learner1 --session lesson3 --prompt "Use the catalog to explain AgentCore Gateway."
uv run python -m episode03_mcp_gateway.agent --actor learner1 --session lesson3 --prompt "What did the catalog say, and what is my favorite AWS topic?"
```

Omit `--prompt` for interactive chat. To confirm the tool really ran, open the
Lambda's log group (`/aws/lambda/agentcore-playlist-catalog-…`) in CloudWatch.

## Using your own identity provider (optional)

Change `custom_jwt_authorizer` in `infra/gateway/main.tf` to your IdP's
discovery URL and client IDs/audiences, apply, then put an access token in
`.env` as `GATEWAY_BEARER_TOKEN=...`. Treat it like a password and remove it when done.

## Cleanup

Keep the stack if you'll connect the Harness to a Gateway in Episode 4.
Otherwise: `terraform -chdir=infra/gateway destroy`. See the
[cleanup order](../setup.md#6-cleanup-reverse-order).

| Problem | Fix |
|---|---|
| `401` / `Unauthorized` on `--list-tools` | Re-run `terraform apply`; check `.env.gateway` is from this Region; system clock in sync |
| `invalid_client` from the token URL | The Cognito domain can take a minute after creation; retry |
| `AccessDeniedException … DescribeUserPoolClient` | Your identity needs `cognito-idp:DescribeUserPoolClient` (or use `GATEWAY_BEARER_TOKEN`) |
| No tools listed | Check the target status in the AgentCore console (Gateways → target) |
| Tool call returns an error | Check the Lambda log group for the exception |
