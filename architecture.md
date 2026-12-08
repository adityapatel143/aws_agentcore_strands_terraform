# Playlist architecture

```text
                          ┌──────────────── your AWS account (one Region) ───────────────┐
Ep 1  agentcore invoke ──►│ AgentCore Runtime ─► Strands agent (main.py) ─► Bedrock model │
                          │                                                               │
Ep 2  local Strands ─────►│ Bedrock model                                                 │
      agent (Python)  ───►│ AgentCore Memory: events ─async─► facts / summaries           │
                          │                                                               │
Ep 3  local Strands ─────►│ Cognito (client-credentials token)                            │
      agent + MCP client ►│ Gateway (CUSTOM_JWT, MCP) ─► Lambda "catalog" tool            │
                          │ + Bedrock + Memory (from Ep 2)                                │
                          │                                                               │
Ep 4  Python client ─────►│ Managed Harness (harness.yaml) ─► Bedrock, managed Memory     │
                          │                              └─► Gateway (AWS_IAM) ─► Lambda  │
                          │                                                               │
Ep 5  Python client ─────►│ Ep 1 Runtime ─► logs, spans, metrics ─► CloudWatch            │
                          └───────────────────────────────────────────────────────────────┘
```

| Resource | Created by | Lives in |
|---|---|---|
| Runtime `agent` | AgentCore CLI (CDK stack `AgentCore-PlaylistRuntime-default`) | `labs/PlaylistRuntime` |
| Memory `PlaylistMemory` + 2 strategies | Terraform | `infra/memory` |
| Cognito pool/client, Lambda, JWT Gateway, optional IAM Gateway | Terraform | `infra/gateway` |
| Harness `PlaylistHarness` + managed Memory | AgentCore CLI (CDK stack `AgentCore-PlaylistHarness-default`) | `labs/PlaylistHarness` |

Key boundaries:

* **Who may call** — Runtime and Harness: IAM (SigV4). Ep 3 Gateway: a Cognito
  JWT whose client ID and scope must match. Ep 4 Gateway: IAM, via the Harness
  execution role.
* **What the agent may reach** — the execution roles (Runtime, Harness), the
  Gateway role (only the catalog Lambda) and your local credentials (Ep 2–3).
* **Whose data** — Memory is partitioned by `actorId` + `sessionId`; the demo
  trusts the IDs you type, a real app must derive them from authentication.
* **Untrusted content** — prompts, retrieved memories and tool results are
  data, not instructions; the system prompts say so, and tools are read-only.

The episodes are progressive lessons, not one deployed app: Episodes 2–3 run
the agent on your machine, and the Harness in Episode 4 is a separate,
managed agent. Episode 5 observes the Runtime from Episode 1.
