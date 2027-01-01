#!/usr/bin/env bash
# Install or update agent-settings into ~/.claude and, when agy is on PATH, into ~/.gemini/config.
# When Orca has a bot named "Project Supervisor", its rules and skills are installed too.
#
#   curl -fsSL https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.sh | bash -s -- --replace
#   curl -fsSL https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.sh | bash -s -- remove
#
# Exit codes: those of tools/deploy.py, plus 3 when a required command is missing.
set -eu

# The public repository this script installs from.
DEFAULT_REPO_URL="https://github.com/flysangel/agent-settings.git"

REPO_URL="${AGENT_SETTINGS_REPO:-$DEFAULT_REPO_URL}"
CLONE_DIR="$HOME/.agent-settings"
# The name used before the project was renamed.
OLD_CLONE_DIR="$HOME/.claude-settings"
OLD_RECORD="$HOME/.claude/.claude-settings"
NEW_RECORD="$HOME/.claude/.agent-settings"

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

# Stop before any git command when both the old and the new name are present.
conflict=0
if [ -e "$OLD_CLONE_DIR/.git" ] && [ -e "$CLONE_DIR" ]; then
  printf '%-9s %s\n' conflict "~/.claude-settings and ~/.agent-settings both exist"
  conflict=1
fi
if [ -d "$OLD_RECORD" ] && [ -e "$NEW_RECORD" ]; then
  printf '%-9s %s\n' conflict "~/.claude/.claude-settings and ~/.claude/.agent-settings both exist"
  conflict=1
fi
if [ "$conflict" -ne 0 ]; then
  echo "Nothing was written. Keep only one of each pair, then run this again."
  exit 2
fi

if [ -z "$REPO_URL" ]; then
  echo "error: the repository URL is not configured in setup.sh" >&2
  exit 1
fi

# Use an old clone as it is: deploy.py renames it once it knows there are no conflicts.
if [ -e "$OLD_CLONE_DIR/.git" ]; then
  CLONE_DIR="$OLD_CLONE_DIR"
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
