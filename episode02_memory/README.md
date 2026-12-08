# Episode 2 — Give the agent memory

**Goal:** keep conversation history across processes and recall facts about a
user in *new* sessions, using AgentCore Memory.

## What you'll learn

| Memory type | What it stores | Scope here |
|---|---|---|
| Short-term | Raw conversation events | one `actorId` + `sessionId` |
| Long-term: semantic | Facts extracted asynchronously | `/users/{actorId}/facts/` |
| Long-term: summary | Running session summaries | `/summaries/{actorId}/{sessionId}/` |

Strategies (in [infra/memory/main.tf](../infra/memory/main.tf)) decide what to
extract. Extraction runs in the background, so new facts appear after a short delay.

## Code walkthrough

* [agent.py](agent.py) — adds `session_manager=memory_session(actor, session)`
  to a Strands agent. That one argument restores history at start-up, saves
  every turn, and injects relevant long-term records into each user message
  inside `<user_context>` tags (treated as untrusted context by the system prompt).
* [shared/memory.py](../shared/memory.py) — the namespaces, matching Terraform,
  and ID validation that blocks `/` so one actor can't address another's namespace.
* [inspect_memory.py](inspect_memory.py) — lists extracted records for an actor
  so you can *see* what long-term memory contains.

## Demo script

1. *learner1 / lesson1:* "Hi, I'm Sam and my favorite AWS topic is serverless agents."
2. Same session, new process: "What's my name?" → history restored.
3. Wait a minute, run the inspector → a fact about serverless agents appears.
4. *learner1 / lesson2* (new session): "What AWS topic do I like?" → recalled from long-term memory.
5. *learner2 / lesson1*: same question → no knowledge; memory is per actor.

Next: [setup](setup.md) · [architecture](architecture.md)
