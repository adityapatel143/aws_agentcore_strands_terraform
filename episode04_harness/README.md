# Episode 4 — The managed AgentCore Harness

**Goal:** get the same kind of agent *without writing the agent loop*. You
declare model, tools, memory and limits in [harness.yaml](harness.yaml);
AgentCore runs the loop (powered by Strands) in an isolated microVM per session.

## Code-based Runtime vs. managed Harness

| | Episodes 1–3 (code) | Episode 4 (Harness) |
|---|---|---|
| Agent loop | Your Python (Strands) | Managed by AgentCore |
| Change model/tools | Edit code, redeploy | Edit YAML, `agentcore deploy` |
| Memory | You wire a session manager | `memory:` block (managed Memory) |
| Tools | Your code / MCP client | `tools:` + `allowedTools:` selectors |
| Limits | Your code | `maxIterations`, `maxTokens`, `timeoutSeconds` |

## What's in this folder

* [harness.yaml](harness.yaml) — explicit model; **no shell/file tools** (only
  `todo_write`); managed Memory with semantic + user-preference strategies;
  per-invocation limits; an optional Gateway tool block.
* [system-prompt.md](system-prompt.md) — the instructions.
* [invoke.py](invoke.py) — a thin client: sends `actorId` (scopes Memory) and a
  session ID, streams text, and fails loudly on errors or abnormal stop reasons
  (for example `max_iterations_exceeded`).

## Demo script

1. "Hi, I'm Sam. I'm learning AgentCore Memory." → note the printed session ID.
2. Same session: "What am I learning?" → conversation state.
3. New session, same actor, later: "What do you know about me?" → long-term memory.
4. Part 2: add the Gateway tool in YAML, redeploy, ask it to use the catalog.

Next: [setup](setup.md) · [architecture](architecture.md)
