# Episode 4 architecture

```text
invoke.py ──SigV4: InvokeHarness(harnessArn, runtimeSessionId, actorId, messages)──►
  AgentCore Harness "PlaylistHarness"  (config: harness.yaml, deployed by CLI/CDK)
    ├─ microVM per session (managed Runtime)
    ├─ agent loop (Strands, managed) ──────────► Bedrock model (execution role)
    ├─ managed Memory ── actorId ──► SEMANTIC + USER_PREFERENCE records
    ├─ allowedTools: todo_write [+ @catalog/catalog___lookup_topic]
    └─ optional tool ──SigV4: InvokeGateway──► Gateway "playlist-catalog-iam" (AWS_IAM)
                                                  └─► Lambda "catalog" (Episode 3)
  ◄── event stream: contentBlockDelta … messageStop(stopReason) / errors
```

* **Config is code:** model, prompt, tools, memory and limits are versioned in
  YAML; `agentcore deploy` updates the Harness.
* **Least privilege:** `allowedTools` excludes the built-in shell and file
  tools. It scopes what the *model* may call; IAM still controls who may
  invoke the Harness and APIs such as `InvokeAgentRuntimeCommand` (don't grant
  it unless needed).
* **Separate from earlier episodes:** the managed Memory is not
  `PlaylistMemory`; the IAM Gateway is separate from the JWT Gateway but uses
  the same Lambda.
* **Limits:** `maxIterations: 10`, `maxTokens: 4096`, `timeoutSeconds: 120`
  bound cost and runaway loops; the client treats any stop other than
  `end_turn` as an error.

References: [Harness](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness.html) ·
[Tools](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-tools.html) ·
[Memory](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-memory.html)
