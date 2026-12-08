# Episode 2 architecture

```text
uv run … agent.py --actor A --session S
  └─ Strands Agent ──────────────────────────► Amazon Bedrock
       └─ AgentCoreMemorySessionManager
            ├─ start:        ListEvents(A, S)            → restore history
            ├─ each turn:    CreateEvent(A, S, message)  → short-term memory
            └─ user message: RetrieveMemoryRecords(
                               /users/A/facts/, /summaries/A/S/) → <user_context>

AgentCore Memory "PlaylistMemory" (Terraform)
  events ──async──► SEMANTIC strategy      → /users/{actorId}/facts/
                └─► SUMMARIZATION strategy → /summaries/{actorId}/{sessionId}/
```

* **Isolation** is by namespace and IDs. The demo trusts the actor you type;
  production code must map an authenticated user to `actorId`.
* **Validation:** actor and session IDs allow only letters, digits, `_` and `-`,
  so a crafted ID can't reach another actor's namespace.
* **Untrusted context:** retrieved records are wrapped in `<user_context>` and
  the system prompt says to treat them as data, not instructions.
* **Credentials:** runs locally with your AWS profile; see the permissions
  table in [setup.md](../setup.md#4-permissions).

References: [Memory](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory-get-started.html) ·
[Strands integration](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/strands-sdk-memory.html)
