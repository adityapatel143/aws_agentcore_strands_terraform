# Episode 1 — Your first agent on AgentCore Runtime

**Goal:** run a Strands agent that calls an Amazon Bedrock model, host it on
AgentCore Runtime, and invoke it over HTTPS with IAM authentication.

## What you'll learn

1. **Agent loop** — a Strands `Agent` sends your prompt to the model and returns its answer.
2. **Runtime contract** — `BedrockAgentCoreApp` serves `POST /invocations` and
   `GET /ping` on port 8080; AgentCore Runtime runs it on ARM64 Linux in an
   isolated microVM per session.
3. **Sessions** — requests with the same session ID reach the same microVM, so
   the agent remembers earlier turns *until the session ends*. Episode 2 makes
   that memory durable.

## Code walkthrough — [main.py](main.py)

| Part | Why |
|---|---|
| `model = BedrockModel(...)` at module level | Created once and reused by every request (faster, snapshot-friendly) |
| `_session_for(context.session_id)` | One agent per Runtime session, LRU-bounded for local dev |
| `HTTPException(400)` on bad input | Invalid prompts are rejected before any model call (no cost) |
| `session.lock` | A Strands agent handles one turn at a time |
| Log line without the prompt | Durations are observable; user text is not written to logs |

[pyproject.toml](pyproject.toml) pins the dependencies. `aws-opentelemetry-distro`
is **required**: AgentCore starts code-zip agents with `opentelemetry-instrument`,
and it also produces the traces you'll explore in Episode 5.

## Demo script

1. Deploy and ask: *"Explain AgentCore Runtime in two sentences."*
2. In the same session, ask: *"Summarize your previous answer in five words."* — it remembers.
3. With a new session ID, ask the same — it doesn't. That motivates Episode 2.

Next: [setup](setup.md) · [architecture](architecture.md)
