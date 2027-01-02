#!/usr/bin/env bash
# Install or update agent-settings into ~/.claude and, when agy is on PATH, into ~/.gemini/config.
# When Orca has a bot named "Project Supervisor", its rules and skills are installed too.
#
#   curl -fsSL https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.sh | bash
#
# Exit codes: those of tools/deploy.py, plus 3 when a required command is missing.
set -eu

# The public repository this script installs from.
DEFAULT_REPO_URL="https://github.com/flysangel/agent-settings.git"

REPO_URL="${AGENT_SETTINGS_REPO:-$DEFAULT_REPO_URL}"
CLONE_DIR="$HOME/.agent-settings"

missing=0
for cmd in git uv; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    printf '%-9s %s\n' missing "$cmd"
    missing=1
  fi
done
if [ "$missing" -ne 0 ]; then
  echo "Install the missing commands and run this again. Nothing was written."
  exit 3
fi

if [ -z "$REPO_URL" ]; then
  echo "error: the repository URL is not configured in setup.sh" >&2
  exit 1
fi

if [ -e "$CLONE_DIR/.git" ]; then
  if ! git -C "$CLONE_DIR" pull --ff-only --quiet; then
    echo "error: could not update $CLONE_DIR" >&2
    exit 1
  fi
elif [ -e "$CLONE_DIR" ]; then
  echo "error: $CLONE_DIR exists and is not a clone made by this tool" >&2
  exit 1
else
  if ! git clone --quiet "$REPO_URL" "$CLONE_DIR"; then
    echo "error: could not clone $REPO_URL" >&2
    exit 1
  fi
fi

exec uv run --quiet "$CLONE_DIR/tools/deploy.py" "$@"
