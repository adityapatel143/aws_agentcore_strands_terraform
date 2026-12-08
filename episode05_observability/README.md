# Episode 5 — Deploy, observe and operate

**Goal:** treat the Episode 1 Runtime like a production service: measure
latency, read logs and traces, and alarm on errors.

## What you'll learn

1. **Client vs. server time** — [invoke_runtime.py](invoke_runtime.py) times
   each call from your machine. The first call in a new session includes the
   microVM cold start; later calls in the same session are warm.
2. **Traces** — the Runtime is auto-instrumented with OpenTelemetry (ADOT): each
   invocation produces spans for the request, the agent loop and the model call.
3. **Logs** — the agent logs `agent_invocation_succeeded duration_ms=…`, never
   the prompt.
4. **Metrics and alarms** — AgentCore publishes invocations, latency, errors
   and throttles to CloudWatch.

## Code walkthrough — [invoke_runtime.py](invoke_runtime.py)

* `--repeat N` sends N calls in **one** session and prints each latency plus
  the warm median, for example `{"client_ms": [2900, 1450, 1380], "warm_median_ms": 1415.0}`.
* Requests are validated against the AWS service model in the offline tests.

## Demo script

1. Run 3 calls → compare cold vs. warm latency.
2. `agentcore traces runtime list` → open the slowest trace; find the model span.
3. Send an invalid payload → find the 400 in logs and the error in metrics.
4. Create an alarm on the Runtime's error metric.

Next: [setup](setup.md) · [architecture](architecture.md)
