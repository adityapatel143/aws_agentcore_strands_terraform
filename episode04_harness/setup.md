# Episode 4 setup

Prerequisite: [common setup](../setup.md) and `AWS_PROFILE` set in this
terminal. Part 2 also needs the Episode 3 Terraform stack.

## 1. Create and deploy the Harness

```bash
cd labs
agentcore create --name PlaylistHarness --skip-git
cd PlaylistHarness
agentcore add harness --name PlaylistHarness
cp ../../episode04_harness/harness.yaml app/PlaylistHarness/harness.yaml
cp ../../episode04_harness/system-prompt.md app/PlaylistHarness/system-prompt.md
agentcore deploy
agentcore status
```

`agentcore create` without a template makes an empty project, and
`agentcore add harness` adds the Harness. The copied YAML replaces the
generated defaults with this episode's settings. The CLI creates the execution
role and managed Memory.

Copy the Harness **ARN** from `agentcore status` into `.env` at the repository root:

```dotenv
HARNESS_ARN=arn:aws:bedrock-agentcore:us-west-2:123456789012:harness/PlaylistHarness-AbCdEf1234
```

## 2. Invoke from Python

Back at the repository root (`cd ../..`):

```bash
uv run python -m episode04_harness.invoke --actor learner1 --prompt "Hi, I'm Sam. I'm learning AgentCore Memory."
```

The session ID is printed to stderr (`session: …`). Continue that session:

```bash
uv run python -m episode04_harness.invoke --actor learner1 --session <session-id> --prompt "What am I learning?"
```

A minute or two later, start a new session (omit `--session`) and ask
*"What do you know about me?"* to see long-term memory.

The CLI equivalent, from `labs/PlaylistHarness`:
`agentcore invoke --harness PlaylistHarness --prompt "Hello"` (omit `--prompt` for interactive chat).

## 3. Part 2 — connect the Gateway tool (optional)

The Harness signs Gateway calls with its IAM role, so it needs an `AWS_IAM`
Gateway (the Episode 3 Gateway accepts only Cognito JWTs).

1. In any editor, create `infra/gateway/terraform.tfvars` containing:

   ```hcl
   enable_harness_gateway = true
   ```

   Keeping it in this file, rather than passing `-var`, avoids accidentally
   deleting the IAM Gateway on a later `apply`.

2. Apply from the repository root:

   ```bash
   terraform -chdir=infra/gateway apply
   ```

   `.env.gateway` now contains `HARNESS_GATEWAY_ARN`.

3. In `labs/PlaylistHarness/app/PlaylistHarness/harness.yaml`, replace the
   `tools: []` / `allowedTools` lines with the commented Gateway block and
   paste the ARN. Then, from `labs/PlaylistHarness`:

   ```bash
   agentcore deploy
   ```

4. From the repository root:

   ```bash
   uv run python -m episode04_harness.invoke --actor learner1 --prompt "Use the catalog tool to look up the harness topic."
   ```

The allowlist selector `@catalog/catalog___lookup_topic` permits exactly that
one Gateway tool. When the Harness execution role is created by the CLI, the
deploy grants access to configured features. If you see `AccessDenied` for
`bedrock-agentcore:InvokeGateway`, add that permission for the Gateway ARN as
described in [Harness security](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-security.html).

## Cleanup

Remove the Harness **before** destroying the Gateway stack; see the
[cleanup order](../setup.md#6-cleanup-reverse-order). Removing the Harness also
deletes its managed Memory.

| Problem | Fix |
|---|---|
| `HARNESS_ARN is not set` | Copy it from `agentcore status` into `.env` |
| `Harness did not finish normally (stop reason: 'max_iterations_exceeded')` | Expected guard; raise `maxIterations` in YAML if needed |
| `--session must be at least 33 characters` | Use the full UUID printed by the first call |
| Gateway tool not used | Check the `allowedTools` selector and that you redeployed |
