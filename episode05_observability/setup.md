# Episode 5 setup

Prerequisites: the Episode 1 Runtime is deployed, `RUNTIME_ARN` is in `.env`,
and `AWS_PROFILE` is set in this terminal.

## 1. Measure latency

From the repository root:

```bash
uv run python -m episode05_observability.invoke_runtime --repeat 3 --prompt "Explain the relationship between Runtime and Bedrock in one sentence."
```

stdout has the JSON responses; stderr has per-call latency and a summary with
the session ID. Run it again (new session) and compare the first call.

## 2. Logs and traces with the CLI

From `labs/PlaylistRuntime`:

```bash
agentcore logs runtime --since 30m
agentcore traces runtime list --since 30m
agentcore traces runtime get <trace-id>
```

`agentcore deploy` turned on CloudWatch Transaction Search. The first spans can
take about 10 minutes to appear after it's enabled.

## 3. Console views

* **CloudWatch → GenAI Observability → Bedrock AgentCore**: agents, sessions,
  traces and the span timeline (model call vs. agent time).
* **CloudWatch → Log groups → `/aws/bedrock-agentcore/runtimes/<runtime-id>-DEFAULT`**:
  application logs.
* **AgentCore console → Runtime → agent**: invocations, latency and errors.

## 4. Errors and an alarm

Trigger a client error (from `labs/PlaylistRuntime`):

```bash
agentcore invoke --runtime agent --payload '{"prompt":""}'
```

The agent returns HTTP 400, which AgentCore reports as a client
(`RuntimeClientError`) error. Find it in the logs.

Create an alarm in **CloudWatch → Alarms → Create alarm → Select metric →
Bedrock-AgentCore**: pick your Runtime's error metric (system or user errors),
statistic *Sum*, period 5 minutes, threshold `>= 1`, and an SNS email
notification. Metrics are published every minute.

## 5. Cost and data hygiene

* The CLI-created Runtime log group may keep logs indefinitely: set a retention
  period (for example 7 days) on it in CloudWatch.
* Transaction Search indexes a sample of spans; check its settings before
  sending real traffic.
* Traces can include prompts and model output; restrict access to CloudWatch.

## Cleanup

The Runtime is removed with the steps in
[setup.md](../setup.md#6-cleanup-reverse-order). Delete the alarm and SNS topic
if you created them.

| Problem | Fix |
|---|---|
| `RUNTIME_ARN is not set` | Copy it from `agentcore status` (Episode 1) into `.env` |
| No traces | Wait ~10 min after first deploy; confirm Transaction Search is enabled in this Region |
| `ResourceNotFoundException` | The ARN is from another Region/account, or the Runtime was removed |
