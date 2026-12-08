# Episode 1 setup

Prerequisite: [common setup](../setup.md) done and `AWS_PROFILE` set in this
terminal. Commands work in bash/zsh and PowerShell 7.

## 1. Create the AgentCore CLI project

```bash
cd labs
agentcore create --name PlaylistRuntime --template empty --skip-git
cd PlaylistRuntime
agentcore add runtime --name agent --language python --protocol HTTP
cp ../../episode01_runtime/main.py app/agent/main.py
cp ../../episode01_runtime/pyproject.toml app/agent/pyproject.toml
```

`agentcore add runtime` registers a code-zip (no Docker) Python Runtime whose
code lives in `app/agent/`. The CLI reads `requires-python` from
`pyproject.toml` and selects Python 3.13 on the Runtime.

## 2. (Optional) Run it locally

Local runs still call Bedrock with your credentials.

```bash
agentcore dev
```

In a **second terminal** (in `labs/PlaylistRuntime`):

```bash
agentcore invoke --runtime agent --local --payload '{"prompt":"What is AgentCore Runtime?"}'
```

Or use `agentcore dev --mode browser` for the Agent Inspector UI. Stop the
server with `Ctrl+C`.

## 3. Deploy

```bash
agentcore deploy
agentcore status
```

The first deploy bootstraps CDK in the account/Region and takes several
minutes. `agentcore deploy` also enables CloudWatch Transaction Search (used in
Episode 5).

Copy the Runtime **ARN** (`arn:aws:bedrock-agentcore:<region>:<account>:runtime/...`,
not an endpoint ARN) from the status output into `.env` at the repository root:

```dotenv
RUNTIME_ARN=arn:aws:bedrock-agentcore:us-west-2:123456789012:runtime/agent-AbCdEf1234
```

## 4. Invoke

```bash
agentcore invoke --runtime agent --session-id playlist-episode1-demo-session-0001 --payload '{"prompt":"Explain AgentCore Runtime in two sentences."}'
agentcore invoke --runtime agent --session-id playlist-episode1-demo-session-0001 --payload '{"prompt":"Summarize your previous answer in five words."}'
agentcore invoke --runtime agent --session-id playlist-episode1-other-session-0002 --payload '{"prompt":"Summarize your previous answer in five words."}'
```

Expected: JSON with a `response` string. The second call uses the first
answer; the third (a new session, so a new microVM) has no history.
Session IDs must be at least 33 characters.

Try an invalid request — it fails fast with a client error and no model call:

```bash
agentcore invoke --runtime agent --payload '{"prompt":""}'
```

## Changing the model

Edit `MODEL_ID` in `app/agent/main.py`, or set it without code changes when
adding the Runtime: `agentcore add runtime ... --environment-variables '{"BEDROCK_MODEL_ID":"<model-id>"}'`.
Then `agentcore deploy`. Variables exported in your shell are **not** passed
to the deployed Runtime.

## Keep it for Episode 5

Leave the Runtime deployed if you plan to do Episode 5. Cleanup steps are in
[setup.md](../setup.md#6-cleanup-reverse-order).

| Problem | Fix |
|---|---|
| Runtime fails to start / health check fails | Make sure `app/agent/pyproject.toml` is the playlist version (it includes `aws-opentelemetry-distro`) |
| `AccessDeniedException` for the model | Model access in this Region; see [setup](../setup.md#model-access) |
| `424 RuntimeClientError` | The agent returned an error; check `agentcore logs runtime --since 10m` |
