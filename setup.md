# Common setup (Windows, macOS, Linux)

Do this once before Episode 1. Budget about 30 minutes.

> **How commands are written.** Unless a block is labelled per OS, each command
> works unchanged in **bash/zsh** (macOS, Linux) and **PowerShell 7** (Windows).
> Run commands from the repository root unless a step says otherwise. Paths use
> `/`, which PowerShell also accepts.

## 1. Install the tools

| Tool | Minimum | Used for |
|---|---|---|
| [uv](https://docs.astral.sh/uv/) | 0.5 | Python 3.13 + dependencies (installs Python for you) |
| [Node.js](https://nodejs.org) + npm | 20.12 | AgentCore CLI and its CDK app |
| [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) | 2.x | Sign-in (SSO) and identity checks |
| [Terraform](https://developer.hashicorp.com/terraform/install) | 1.6 | Memory, Gateway, Cognito, Lambda |
| AgentCore CLI (`@aws/agentcore`) | 1.3 | Runtime and Harness projects |
| PowerShell (Windows only) | 7.4 | Correct quoting of JSON arguments |

Docker is **not** required (the Runtime uses a code-zip build).

**Windows** (PowerShell 7 — install it first with `winget install Microsoft.PowerShell`,
then open *PowerShell 7*, not *Windows PowerShell 5.1*):

```powershell
winget install astral-sh.uv
winget install OpenJS.NodeJS.LTS
winget install Amazon.AWSCLI
winget install Hashicorp.Terraform
# Allow npm's command shims (agentcore.ps1) to run for your user:
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Close and reopen the terminal so `PATH` updates. Keep the repository in a short
path such as `C:\src\agentcore-playlist` (the CLI's CDK `node_modules` folders
are deep), or [enable long paths](https://learn.microsoft.com/windows/win32/fileio/maximum-file-path-limitation).

**macOS** ([Homebrew](https://brew.sh)):

```bash
brew install uv node awscli hashicorp/tap/terraform
```

**Linux**:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
# Node.js 20.12+ via nvm (distro packages are often too old):
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
# open a new terminal, then:
nvm install --lts
```

Install AWS CLI v2 with the [official installer](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
(choose x86_64 or ARM) and Terraform from the
[HashiCorp package repository](https://developer.hashicorp.com/terraform/install#linux).

**All platforms** — install the AgentCore CLI (no `sudo`; with system Node on
Linux, set an [npm user prefix](https://docs.npmjs.com/resolving-eacces-permissions-errors-when-installing-packages-globally) first):

```bash
npm install -g @aws/agentcore
# Optional: opt out of anonymous CLI usage analytics
agentcore config telemetry.enabled false
```

If your npm points to a private registry that doesn't mirror `@aws/agentcore`
(`404 Not Found`), add `--registry https://registry.npmjs.org/`. If `agentcore
--version` fails, an old Python `bedrock-agentcore-starter-toolkit` may be
shadowing it: `pip uninstall bedrock-agentcore-starter-toolkit`.

Verify:

```bash
uv --version
node --version
aws --version
terraform version
agentcore --version
```

## 2. Python environment

```bash
uv sync
uv run python -m unittest discover -s tests
```

`uv sync` reads `.python-version` (3.13), downloads that Python if needed, and
creates `.venv` from `uv.lock`. You never need to activate it: `uv run` works
the same on every OS. The tests are offline.

Create your local settings file (any editor works too):

```bash
cp .env.example .env
```

## 3. AWS account, credentials and Region

Use a **sandbox/non-production account** you're allowed to create IAM roles in.
Pick one Region that supports AgentCore and your model, such as `us-west-2` or
`us-east-1` ([AgentCore Regions](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-regions.html)).

Every tool in this playlist (AWS CLI, AgentCore CLI, Terraform, Python)
signs in through one **named AWS profile** called `agentcore-playlist`. Pick
the option that matches your situation, then continue at
[3.4 Select the profile](#34-select-the-profile-in-every-terminal).

| Your situation | Use |
|---|---|
| Company or organization account; you sign in through an AWS access portal | [3.1 IAM Identity Center (SSO)](#31-option-a--iam-identity-center-sso-recommended) |
| Personal account; you want the recommended setup | Enable Identity Center once, then use [3.1](#31-option-a--iam-identity-center-sso-recommended) |
| Personal sandbox; you want the quickest setup | [3.2 IAM user access keys](#32-option-b--iam-user-access-keys-personal-sandbox-only) |
| You already have a working profile | [3.3 Reuse an existing profile](#33-option-c--reuse-an-existing-profile) |

Never use the **root user** (the account's email login) for these steps.

### 3.1 Option A — IAM Identity Center (SSO, recommended)

You get short-lived credentials that refresh with a browser login; nothing
long-lived is stored on disk.

**If you're using a company account,** ask your administrator for the
**SSO start URL**, its **SSO Region**, and a **permission set** in a sandbox
account that can create IAM roles (for example `AdministratorAccess` in a sandbox).

**If this is your own account and Identity Center isn't enabled yet** (one time):

1. Sign in to the console as an administrator and open **IAM Identity Center**.
2. Choose **Enable**. Note the Region in the top bar; that's your **SSO Region**.
3. **Users → Add user**: create yourself and accept the invitation email (set a password and MFA).
4. **Permission sets → Create permission set → Predefined → AdministratorAccess**.
5. **AWS accounts →** select your account **→ Assign users or groups →** your user **+** that permission set.
6. **Settings → Identity source**: copy the **AWS access portal URL**
   (`https://d-xxxxxxxxxx.awsapps.com/start`); that's your **SSO start URL**.

**Create the profile** (same on every OS):

```bash
aws configure sso --profile agentcore-playlist
```

Answer the prompts:

| Prompt | Answer |
|---|---|
| `SSO session name` | `agentcore-playlist` |
| `SSO start URL` | your access portal URL |
| `SSO region` | the Region where Identity Center is enabled |
| `SSO registration scopes` | press Enter (default) |
| *(browser opens)* | sign in and choose **Allow** |
| account / role | pick the sandbox account and the permission set |
| `Default client Region` | the Region you'll deploy to, e.g. `us-west-2` |
| `CLI default output format` | `json` |
| `Profile name` | press Enter (already `agentcore-playlist`) |

If no browser can open (SSH session, some WSL setups), use
`aws configure sso --profile agentcore-playlist --use-device-code` and open
the printed URL on any device.

Each day (or when you see `Token has expired`), sign in again:

```bash
aws sso login --profile agentcore-playlist
```

### 3.2 Option B — IAM user access keys (personal sandbox only)

Long-term keys work everywhere but must be protected like a password. Use
them only in an account with nothing important in it.

1. Console → **IAM → Users → Create user**, for example `agentcore-playlist`.
   Don't enable console access.
2. **Attach policies directly → AdministratorAccess** (sandbox only), then create the user.
3. Open the user → **Security credentials → Create access key → Command Line
   Interface (CLI)**. Copy the access key ID and secret access key; the secret
   is shown only once.
4. Store them in the profile:

   ```bash
   aws configure --profile agentcore-playlist
   ```

   | Prompt | Answer |
   |---|---|
   | `AWS Access Key ID` | the key ID (starts with `AKIA`) |
   | `AWS Secret Access Key` | the secret |
   | `Default region name` | the Region you'll deploy to, e.g. `us-west-2` |
   | `Default output format` | `json` |

Never put keys in `.env`, code, screenshots or chat. Deactivate and delete
the key in IAM when you finish the playlist; rotate it immediately if it
leaks. `scripts/package_for_sharing.sh` refuses to package files containing keys.

### 3.3 Option C — reuse an existing profile

Check that it can create IAM roles, then use its name instead of
`agentcore-playlist` everywhere below, or copy it under the playlist name in
`~/.aws/config`. Make sure it has a Region:

```bash
aws configure get region --profile <your-profile>
aws configure set region us-west-2 --profile <your-profile>
```

### 3.4 Select the profile in every terminal

The AgentCore CLI and Terraform read the profile from the `AWS_PROFILE`
environment variable, so set it **in each new terminal** before running any
episode command:

| Shell | Command |
|---|---|
| bash / zsh (Linux, macOS, WSL, Git Bash) | `export AWS_PROFILE=agentcore-playlist` |
| PowerShell 7 (Windows) | `$env:AWS_PROFILE = "agentcore-playlist"` |

To make it permanent, add the line to `~/.bashrc` / `~/.zshrc`, or for
PowerShell run `notepad $PROFILE` and add it there. Setting `AWS_PROFILE` in
`.env` is honored by the Python scripts only, **not** by Terraform or the
AgentCore CLI, so set it in the shell.

### 3.5 Verify

```bash
aws sts get-caller-identity
aws configure get region
```

Expected: JSON with your 12-digit `Account` and an `Arn` (a role for SSO, a
user for access keys), then your Region. If the account is wrong, fix
`AWS_PROFILE` before going further: every resource is created in this
account and Region.

Keep the Region in the profile only (leave `AWS_REGION` unset). The AgentCore
CLI, Terraform and Python then always agree; the Python scripts stop with a
clear message if Terraform outputs come from a different Region. To switch
Region later, change it in the profile and redeploy; resources don't move.

**Where the files live:** `~/.aws/config` and `~/.aws/credentials` on
Linux/macOS, `%USERPROFILE%\.aws\` on Windows. **WSL and Windows have separate
`.aws` folders:** set up the profile where you run the commands.

### Model access

Every episode uses **Amazon Nova Pro** (300K context, 10K max output, tool
use via Converse). Amazon Bedrock serverless models are enabled by default;
Nova needs no extra use-case form. Confirm in the Bedrock console
(**Model catalog → Nova Pro**) that it's available to your account.

| Where | Default | Change it in |
|---|---|---|
| Local Strands agents (Ep. 2–3) | `us.amazon.nova-pro-v1:0` | `BEDROCK_MODEL_ID` in `.env` |
| Runtime agent (Ep. 1, 5) | `us.amazon.nova-pro-v1:0` | `MODEL_ID` default in `episode01_runtime/main.py` |
| Harness (Ep. 4) | `us.amazon.nova-pro-v1:0` | `modelId` in `episode04_harness/harness.yaml` |

Nova Pro has no `global.` profile. The `us.` geo profile works from US
Regions (for example `us-west-2`, `us-east-1`) and keeps requests within the
US. In other geographies, use `eu.amazon.nova-pro-v1:0` or
`apac.amazon.nova-pro-v1:0` in all three places. In `us-east-1` you can also
use the in-Region ID `amazon.nova-pro-v1:0`.

## 4. Permissions

For a sandbox, an administrator-like role is simplest: the AgentCore CLI
bootstraps CDK and creates IAM roles, and Terraform creates IAM, Cognito,
Lambda and AgentCore resources. For least privilege, the **runtime** calls
the scripts make are:

| Episode | Actions | Resource |
|---|---|---|
| 2–3 | `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream` | model / inference profile |
| 2–3 | `bedrock-agentcore:CreateEvent`, `GetEvent`, `ListEvents`, `DeleteEvent`, `RetrieveMemoryRecords`, `ListMemoryRecords` | the Memory ARN |
| 3 | `cognito-idp:DescribeUserPoolClient` | the playlist user pool |
| 4 | `bedrock-agentcore:InvokeHarness`, `bedrock-agentcore:InvokeAgentRuntime` | the Harness ARN |
| 5 | `bedrock-agentcore:InvokeAgentRuntime` | the Runtime ARN (and its endpoint) |

See [CLI deploy permissions](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-permissions.html#runtime-permissions-cli).

## 5. Costs, data and safety

Charges can come from Bedrock inference, Runtime/Harness sessions, Memory
events and records, Gateway calls, Lambda, Cognito, CloudWatch logs/traces and
CloudFormation/CDK assets in S3. `agentcore deploy` may bootstrap CDK and turn
on CloudWatch Transaction Search in the account/Region. Set an
[AWS Budget](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-create.html)
and clean up after each session.

Prompts, memories and traces may contain personal data: use synthetic
examples. Actor IDs passed on the command line are **not authentication**; a
real application must derive them from a verified identity. Terraform state
(`infra/*/terraform.tfstate`, git-ignored) contains the Cognito client secret,
so keep it private or use an encrypted remote backend for team use.

## 6. Cleanup (reverse order)

Run what applies to the episodes you completed:

```bash
# Episode 4 — Harness (remove first: it may reference the Gateway)
cd labs/PlaylistHarness
agentcore remove all --yes
agentcore deploy --yes
cd ../..

# Episodes 3–4 — Gateways, Lambda, Cognito
terraform -chdir=infra/gateway destroy

# Episode 2 — Memory (deletes stored events and records)
terraform -chdir=infra/memory destroy

# Episodes 1 and 5 — Runtime
cd labs/PlaylistRuntime
agentcore remove all --yes
agentcore deploy --yes
cd ../..
```

Then check the console for leftovers: CloudWatch log groups
(`/aws/bedrock-agentcore/...`, `/aws/lambda/agentcore-playlist-...`) and the
shared `CDKToolkit` stack (delete it only if nothing else in the account uses CDK).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `agentcore.ps1 cannot be loaded… running scripts is disabled` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (Windows) |
| JSON argument errors like `Unexpected token` on Windows | Use PowerShell 7.4+, not Windows PowerShell 5.1 |
| `npm error 404 … @aws/agentcore` | `npm install -g @aws/agentcore --registry https://registry.npmjs.org/` |
| `Filename too long` / `ENAMETOOLONG` during `agentcore create` | Move the repo to a short path or enable Windows long paths |
| `ExpiredToken`, `Token has expired` | `aws sso login --profile agentcore-playlist` |
| `The config profile (agentcore-playlist) could not be found` | Create it (step 3), or check you're in the same OS/WSL environment where you created it |
| `Unable to locate credentials` | `AWS_PROFILE` isn't set in this terminal (step 3.4) |
| `InvalidClientTokenId` / `SignatureDoesNotMatch` | Access key wrong or deleted; re-run `aws configure --profile agentcore-playlist` |
| `aws sts get-caller-identity` shows the wrong account | Fix `AWS_PROFILE` before deploying anything |
| `Configuration error: No AWS Region configured` | `aws configure set region <region> --profile <profile>` |
| `Configuration error: … was created in <region>` | Use the profile/Region you ran Terraform with |
| `AccessDeniedException` on model calls | Check Nova Pro is available to your account; use the profile prefix (`us.`/`eu.`/`apac.`) for your Region's geography |
| `ValidationException … model identifier is invalid` | The geo prefix doesn't match your Region (e.g. `us.` from an EU Region) |
| `UnicodeEncodeError` on old Windows consoles | Already handled by the scripts; alternatively set `PYTHONUTF8=1` |
