#!/usr/bin/env bash
# Package this repository for sharing, without local secrets, state or caches.
#
# Usage (from anywhere; works on Linux, macOS, WSL and Git Bash on Windows):
#   scripts/package_for_sharing.sh            # create dist/agentcore-playlist-<date>.tar.gz (+ .zip)
#   scripts/package_for_sharing.sh --dry-run  # list the files that would be shared
#   scripts/package_for_sharing.sh --clean    # also delete regenerable caches in place
#
# The archive never contains: .env, .env.memory/.env.gateway, Terraform state,
# tfvars, .terraform/, .venv/, caches, labs/ projects, build output or .git.
# Your working copy is not modified unless you pass --clean, and even then
# .env files, Terraform state and labs/ projects are kept (they track the
# AWS resources you deployed).

set -euo pipefail

NAME="agentcore-playlist"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DRY_RUN=0
CLEAN=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --clean) CLEAN=1 ;;
    -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $arg (use --help)" >&2; exit 2 ;;
  esac
done

cd "$ROOT"

if [ "$CLEAN" -eq 1 ]; then
  echo "Removing regenerable caches (recreate .venv with: uv sync)..."
  find . -path ./.venv -prune -o -type d \( -name __pycache__ -o -name .pytest_cache \) -prune -exec rm -rf {} +
  rm -rf .venv dist infra/*/.build
fi

# Print every file that is safe to share (NUL-separated).
list_files() {
  find . \
    \( -type d \( -name .git -o -name .venv -o -name __pycache__ -o -name .pytest_cache \
                 -o -name .terraform -o -name .build -o -name node_modules \) \
       -o -path ./dist \
       -o \( -path './labs/*' ! -name .gitkeep ! -name README.md \) \
    \) -prune \
    -o -type f \
       ! -name '*.py[cod]' ! -name '*.tfstate' ! -name '*.tfstate.*' ! -name '*.tfvars' \
       ! -name crash.log ! -name .DS_Store ! -name Thumbs.db ! -name .env \
       \( ! -name '.env.*' -o -name .env.example \) \
       -print0
}

if [ "$DRY_RUN" -eq 1 ]; then
  list_files | tr '\0' '\n' | sed 's|^\./||' | sort
  exit 0
fi

STAGING="$(mktemp -d)"
trap 'rm -rf "$STAGING"' EXIT
DEST="$STAGING/$NAME"
mkdir -p "$DEST"

count=0
while IFS= read -r -d '' file; do
  mkdir -p "$DEST/$(dirname "$file")"
  cp -p "$file" "$DEST/$file"
  count=$((count + 1))
done < <(list_files)

# Refuse to package anything that looks like a credential or a real account ID.
# 123456789012 is the AWS documentation placeholder used in the guides.
secret_pattern='AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|aws_secret_access_key|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.'
findings="$(grep -rIlE "$secret_pattern" "$DEST" --exclude=uv.lock --exclude=package_for_sharing.sh || true)"
accounts="$(grep -rIoE 'arn:aws[a-z-]*:[a-z0-9-]+:[a-z0-9-]*:[0-9]{12}' "$DEST" \
  --exclude=package_for_sharing.sh | grep -v ':123456789012$' || true)"
if [ -n "$findings$accounts" ]; then
  echo "Aborting: possible secrets or real AWS account IDs found:" >&2
  if [ -n "$findings" ]; then echo "$findings" | sed "s|$DEST/||" >&2; fi
  if [ -n "$accounts" ]; then echo "$accounts" | sed "s|$DEST/||" >&2; fi
  exit 1
fi

mkdir -p "$ROOT/dist"
stamp="$(date +%Y%m%d)"
tarball="$ROOT/dist/$NAME-$stamp.tar.gz"
tar -czf "$tarball" -C "$STAGING" "$NAME"
echo "Packaged $count files:"
echo "  $tarball"

if command -v zip >/dev/null 2>&1; then
  zipfile="$ROOT/dist/$NAME-$stamp.zip"
  rm -f "$zipfile"
  (cd "$STAGING" && zip -qr "$zipfile" "$NAME")
  echo "  $zipfile"
fi

# Remind about deployments whose local tracking files stay on this machine.
deployed=""
for state in infra/*/terraform.tfstate; do
  if [ -f "$state" ] && grep -q '"type": "aws_' "$state"; then
    deployed="$deployed ${state%/terraform.tfstate}"
  fi
done
for project in labs/PlaylistRuntime labs/PlaylistHarness; do
  if [ -d "$project" ]; then deployed="$deployed $project"; fi
done
if [ -n "$deployed" ]; then
  echo
  echo "Note: these local folders may still have AWS resources deployed:$deployed"
  echo "They are not in the archive. If you're done, follow the cleanup in setup.md."
fi
echo
echo "Your friend should: extract, cd $NAME, then follow README.md and setup.md."
