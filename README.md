# Amazon Bedrock AgentCore — a five-episode hands-on playlist

Build an AWS learning assistant step by step. Each episode adds one AgentCore
capability on top of the previous one, with Python code, a README, a setup
guide and an architecture page. Everything works on **Windows, macOS and Linux**.

| # | Episode | You build | Infra tool |
|---|---|---|---|
| 1 | [Runtime fundamentals](episode01_runtime/README.md) | A Strands + Bedrock agent hosted on AgentCore Runtime | AgentCore CLI |
| 2 | [Memory](episode02_memory/README.md) | Durable conversation history and long-term facts per user | Terraform |
| 3 | [MCP tools via Gateway](episode03_mcp_gateway/README.md) | A Cognito-protected Gateway exposing a Lambda as an MCP tool | Terraform |
| 4 | [Managed Harness](episode04_harness/README.md) | A config-only agent (model, tools, memory, limits in YAML) | AgentCore CLI (+ Terraform) |
| 5 | [Deploy, observe, operate](episode05_observability/README.md) | Latency measurements, logs, traces and alarms for the Runtime | AgentCore CLI + CloudWatch |

Start with **[setup.md](setup.md)** (tools, AWS access, costs, cleanup), then
follow each episode's `setup.md` in order. See [architecture.md](architecture.md)
for the big picture.

## Repository layout

```text
.env.example            copy to .env; read automatically by every Python script
setup.md                one-time setup for all episodes (Windows/macOS/Linux)
shared/                 config loading, model, memory session, CLI helpers
episode01_runtime/      main.py + pyproject.toml deployed to AgentCore Runtime
episode02_memory/       memory-enabled agent + memory inspector
episode03_mcp_gateway/  Gateway agent, OAuth helper, Lambda tool
episode04_harness/      harness.yaml + Python client for the managed Harness
episode05_observability/ repeated Runtime invocations with latency summary
infra/memory/           Terraform: AgentCore Memory + strategies
infra/gateway/          Terraform: Cognito, Lambda, JWT Gateway (+ optional IAM Gateway)
labs/                   AgentCore CLI projects you create (git-ignored)
tests/                  offline unit tests (no AWS calls)
```

## Why two infrastructure tools?

* The **AgentCore CLI** packages and deploys agent compute (Runtime code zip,
  managed Harness) through AWS CDK, and gives you `dev`, `invoke`, `logs` and
  `traces` commands.
* **Terraform** declares the supporting resources (Memory, Cognito, Lambda,
  Gateways) and writes their IDs to `.env.memory` / `.env.gateway`, so no
  shell-specific copy-paste is needed.

Both use the same AWS profile and Region. Python reads every setting from
`.env*` files, so commands are identical in bash, zsh and PowerShell.

## Offline checks

```bash
uv sync
uv run python -m unittest discover -s tests
```

The tests mock every AWS call and also validate request shapes against the
installed AWS service model. Running the episodes, `terraform apply` and
`agentcore deploy` **do** call AWS and incur charges.

## Sharing the code

```bash
scripts/package_for_sharing.sh --dry-run   # preview what will be shared
scripts/package_for_sharing.sh             # writes dist/agentcore-playlist-<date>.tar.gz (+ .zip)
```

The archive leaves out `.env*` (except `.env.example`), Terraform state and
tfvars, `.venv`, caches, `labs/` projects and build output. It aborts if a file
looks like it contains an access key, token, private key or a real AWS account
ID. Your working copy is untouched; `--clean` also deletes regenerable caches
(`.venv`, `__pycache__`, build output) but keeps `.env`, state and `labs/`,
which track your deployed resources. On Windows, run it from Git Bash or WSL.
