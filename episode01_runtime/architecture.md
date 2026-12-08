# Episode 1 architecture

```text
agentcore invoke / boto3 ──SigV4──► AgentCore Runtime endpoint (DEFAULT)
                                       │  X-Amzn-Bedrock-AgentCore-Runtime-Session-Id
                                       ▼
                    microVM per session (ARM64, Python 3.13, code zip)
                    opentelemetry-instrument python main.py
                      ├─ GET  /ping         → {"status": "Healthy"}   (SDK)
                      └─ POST /invocations  → invoke(payload, context)
                                                 │ one Strands Agent per session
                                                 ▼
                                       Amazon Bedrock (execution role)
```

* **Inbound auth:** IAM. Only principals allowed `bedrock-agentcore:InvokeAgentRuntime` can call it.
* **Outbound auth:** the Runtime execution role (created by the CLI's CDK stack) calls Bedrock.
* **State:** in-memory per session; lost when the session idles out or ends.
* **Input handling:** the prompt must be a non-empty string under 10,000
  characters; anything else returns HTTP 400 before a model call.
* **Packaging:** the CLI installs ARM64 wheels with uv and uploads a zip (< 250 MiB).

References: [Runtime contract](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-http-protocol-contract.html) ·
[CLI quickstart](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-get-started-cli.html)
