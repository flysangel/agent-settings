# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Automation precheck: exit 0 wakes the supervisor, exit 1 stays quiet.

Read-only towards the project. Own state lives next to this skill, one entry per project.
Usage: check.py <project path>
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

STATE_FILE = Path(__file__).resolve().parent.parent / "state.json"
STALL_SECONDS = 30 * 60
REMIND_SECONDS = 6 * 3600


def run(project: Path, *cmd: str) -> subprocess.CompletedProcess:
    # Without optional locks git does not refresh the index of the project.
    return subprocess.run(
        cmd, cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )


def head(project: Path) -> str | None:
    try:
        done = run(project, "git", "rev-parse", "HEAD")
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def pull_requests(project: Path) -> list | None:
    """Open PRs with a coarse check result, so the end of CI is a change. None when they cannot be told."""
    try:
        done = run(project, "gh", "pr", "list", "--json", "number,mergeable,reviewDecision,statusCheckRollup")
        if done.returncode != 0:
            return None
        result = []
        for pr in json.loads(done.stdout):
            checks = [c.get("conclusion") or c.get("state") or "PENDING" for c in pr["statusCheckRollup"] or []]
            if any(c in ("PENDING", "EXPECTED") for c in checks):
                bucket = "pending"
            elif all(c in ("SUCCESS", "NEUTRAL", "SKIPPED") for c in checks):
                bucket = "ok"
            else:
                bucket = "failed"
            result.append([pr["number"], bucket, pr["mergeable"] == "CONFLICTING", pr["reviewDecision"]])
        return result
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError):
        return None


def running_seconds(started: object) -> float:
    try:
        begun = datetime.fromisoformat(started.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - begun).total_seconds()
    except (ValueError, TypeError, AttributeError):
        return 0  # the start is unknown


def observe(project: Path) -> tuple[str | None, bool, bool]:
    """Return (fingerprint, needs_second_look, remind). No fingerprint: a step is running normally."""
    drive = Path.home() / ".claude/skills/sdd-drive/scripts/sdd_drive.py"
    try:
        status = json.loads(run(project, "uv", "run", str(drive), "status").stdout)
        if not isinstance(status, dict):
            raise ValueError("not an object")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        return f"status-unreadable:{type(error).__name__}", True, True
    if status.get("locked") or status.get("open_step"):
        # While the tests run there is no open step; holder tells when they started.
        step = status.get("open_step") or status.get("holder") or {}
        started = step.get("started_at")
        if running_seconds(started) > STALL_SECONDS:
            return f"stalled:{step.get('spec')}:{started}", False, False
        return None, False, False
    following = status.get("next") or {}
    last = status.get("last_attempt") or {}
    fingerprint = json.dumps([
        status.get("reason"), status.get("branch"), head(project),
        following.get("action"), following.get("spec"), following.get("phase"),
        last.get("ended_at"), status.get("dirty"), pull_requests(project),
    ])
    # There is briefly no open step between two phases.
    return fingerprint, True, True


def is_record(entry: object) -> bool:
    return (
        isinstance(entry, dict)
        and isinstance(entry.get("seen"), (str, type(None)))
        and isinstance(entry.get("woken"), (str, type(None)))
        and type(entry.get("woken_at", 0)) in (int, float)
    )


def load_state() -> dict:
    """The records by project path. Anything else, such as the older format of one flat record, is left out."""
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {key: entry for key, entry in data.items() if is_record(entry)}


def save_state(state: dict) -> None:
    temporary = STATE_FILE.with_name(f"{STATE_FILE.name}.{os.getpid()}.tmp")
    try:
        temporary.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, STATE_FILE)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or not args[0]:
        print("usage: check.py <project path>", file=sys.stderr)
        return 1
    project = Path(args[0]).resolve()
    fingerprint, second_look, remind = observe(project)
    state = load_state()  # after the slow part: the check of another project may have written meanwhile
    saved = state.setdefault(str(project), {})
    wake = False
    if fingerprint is not None:
        known = saved.get("woken") == fingerprint
        confirmed = not second_look or saved.get("seen") == fingerprint
        overdue = remind and time.time() - saved.get("woken_at", 0) > REMIND_SECONDS
        wake = confirmed and (not known or overdue)
    saved["seen"] = fingerprint
    if wake:
        saved.update(woken=fingerprint, woken_at=time.time())
    save_state(state)
    # A console may lack characters of the fingerprint.
    print("wake" if wake else "quiet", ascii(fingerprint))
    return 0 if wake else 1


if __name__ == "__main__":
    sys.exit(main())
