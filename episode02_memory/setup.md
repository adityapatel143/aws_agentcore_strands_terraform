# Episode 2 setup

Prerequisite: [common setup](../setup.md) done and `AWS_PROFILE` set in this
terminal. Run everything from the repository root.

## 1. Create the Memory with Terraform

```bash
terraform -chdir=infra/memory init
terraform -chdir=infra/memory apply
```

Review the plan (a Memory and two strategies) and type `yes`. Creation takes a
few minutes; Terraform waits until the Memory is active. It then writes
`.env.memory` (Region + `AGENTCORE_MEMORY_ID`), which the Python scripts read
automatically.

## 2. Short-term memory: history survives restarts

Each command is a separate process, like an app restarting:

```bash
uv run python -m episode02_memory.agent --actor learner1 --session lesson1 --prompt "Hi, I'm Sam and my favorite AWS topic is serverless agents."
uv run python -m episode02_memory.agent --actor learner1 --session lesson1 --prompt "What's my name?"
```

The second answer should say *Sam*. Omit `--prompt` for an interactive chat
(type `exit` to quit).

## 3. Long-term memory: facts across sessions

Wait about a minute for extraction, then inspect:

```bash
uv run python -m episode02_memory.inspect_memory --actor learner1
```

Then ask in a **new session**, and as a **different actor**:

```bash
uv run python -m episode02_memory.agent --actor learner1 --session lesson2 --prompt "What AWS topic do I like?"
uv run python -m episode02_memory.agent --actor learner2 --session lesson1 --prompt "What AWS topic do I like?"
```

`learner1` should recall serverless agents; `learner2` should not know.

Extraction is asynchronous and not every message produces a record. If the
inspector shows nothing, wait and retry. If the agent still doesn't recall,
check that the inspector lists the fact and look for `Failed to retrieve`
messages in the output: the Memory integration logs retrieval errors and keeps
answering without long-term context.

## Keep it for Episode 3

Episode 3 reuses this Memory. Cleanup: `terraform -chdir=infra/memory destroy`
(after Episode 3's Gateway; see [setup.md](../setup.md#6-cleanup-reverse-order)).
Destroying the Memory deletes its events and records. Raw events also expire
after 30 days (`event_expiry_duration`).

| Problem | Fix |
|---|---|
| `AGENTCORE_MEMORY_ID is not set` | Run step 1; check `.env.memory` exists at the repo root |
| `ValidationException` on actor/session | Use letters, digits, `_` or `-` only |
| Terraform `ConflictException` on a strategy | Re-run `terraform -chdir=infra/memory apply` (strategies are applied one at a time) |
