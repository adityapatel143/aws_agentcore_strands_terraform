# Episode 5 architecture

```text
invoke_runtime.py ── N × InvokeAgentRuntime (same session) ──► Runtime "agent" (Episode 1)
   │ client-side latency per call                                 │
   ▼                                                              │ ADOT (opentelemetry-instrument)
stderr summary: client_ms, warm_median_ms                         ▼
                              ┌─────────── CloudWatch ───────────────────────────────┐
                              │ Logs:    /aws/bedrock-agentcore/runtimes/<id>-DEFAULT │
                              │ Spans:   Transaction Search (aws/spans or agent group)│
                              │ Metrics: AWS/Bedrock-AgentCore (invocations, latency, │
                              │          errors, throttles, sessions, CPU/memory)     │
                              └──────────────┬───────────────────────────────────────┘
                                             ▼
                        GenAI Observability dashboards · Alarms → SNS
```

* **Three latencies:** client round-trip (this script) ⊇ Runtime `Latency`
  metric ⊇ agent/model spans. The gaps are network, cold start and platform overhead.
* **Telemetry is not billing:** use Cost Explorer for charges.
* **Privacy:** application logs exclude prompts, but spans may include model
  input/output; control access and retention.

References: [Observability](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability-get-started.html) ·
[Runtime metrics](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability-runtime-metrics.html)
