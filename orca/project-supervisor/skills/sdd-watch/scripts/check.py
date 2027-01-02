# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Automation precheck: exit 0 wakes the supervisor, exit 1 stays quiet.

Without a record of supervise.py the project folder itself is watched. With one, its clone is: the end of the executor
of a step, 30 minutes without progress, and the time of a question, a wait or the hourly report wake too, each once.
Nothing wakes for a question that only the maintainer can answer, or after the tracking was stopped.
Read-only towards the project and the clone. Own state lives next to this skill, one entry per project.
Usage: check.py <project path>
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

STATE_FILE = Path(__file__).resolve().parent.parent / "state.json"
STALL_SECONDS = 30 * 60
REMIND_SECONDS = 6 * 3600
STATE_SECONDS = 2.0  # how long to wait for state.json while another check uses it
WINDOWS = os.name == "nt"
ENDED = "worker-ended:"


def load_supervise():
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # no __pycache__ in the folder of the bot
    try:
        path = Path(__file__).resolve().with_name("supervise.py")
        spec = importlib.util.spec_from_file_location("sdd_watch_supervise", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.dont_write_bytecode = keep


supervise = load_supervise()


class StateInUse(Exception):
    """Another check uses state.json for too long. It is there, so it must not count as empty and be written anew."""


class Look(NamedTuple):
    """What one check found, before it is compared with the state. No fingerprint: nothing to wake for."""

    fingerprint: str | None = None
    second_look: bool = False
    remind: bool = False
    step: dict | None = None  # an open step whose progress decides, with its mark
    mark: str = ""
    running: bool = False  # its executor is known to work
    due: list[str] | None = None  # the deadlines that have passed, when one of them has not woken yet


def run(project: Path, *cmd: str) -> tuple[int, str]:
    """(exit code, output), started like every process of supervise.py."""
    done = supervise.run(list(cmd), project, timeout=45)
    return done.returncode, done.stdout.decode("utf-8", "replace")


def head(project: Path) -> str | None:
    try:
        code, out = run(project, "git", "rev-parse", "HEAD")
    except (OSError, subprocess.SubprocessError):
        return None
    return out.strip() if code == 0 else None


def pull_requests(project: Path, number: int | None = None) -> list | None:
    """Open PRs, or the one with this number, with a coarse check result, so the end of CI is a change. None when they
    cannot be told."""
    fields = "number,mergeable,reviewDecision,statusCheckRollup"
    try:
        if number is None:
            code, out = run(project, "gh", "pr", "list", "--json", fields)
        else:
            code, out = run(project, "gh", "pr", "view", str(number), "--json", f"{fields},state")
        if code != 0:
            return None
        found = json.loads(out)
        result = []
        for pr in found if number is None else [found]:
            checks = [c.get("conclusion") or c.get("state") or "PENDING" for c in pr["statusCheckRollup"] or []]
            if any(c in ("PENDING", "EXPECTED") for c in checks):
                bucket = "pending"
            elif all(c in ("SUCCESS", "NEUTRAL", "SKIPPED") for c in checks):
                bucket = "ok"
            else:
                bucket = "failed"
            if number is not None and bucket == "ok" and "SUCCESS" not in checks:
                bucket = "skipped" if checks else "none"  # the gate does not take these for a pass
            result.append([pr["number"], bucket, pr["mergeable"] == "CONFLICTING", pr["reviewDecision"]])
            if number is not None:
                # The list holds only open ones. While GitHub has not worked out mergeable, the gate is pending.
                result[-1] += [pr.get("state"), pr["mergeable"] == "UNKNOWN"]
        return result
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError):
        return None


def running_seconds(started: object) -> float:
    try:
        begun = datetime.fromisoformat(started.replace("Z", "+00:00"))
        return (datetime.fromtimestamp(time.time(), timezone.utc) - begun).total_seconds()
    except (ValueError, TypeError, AttributeError):
        return 0  # the start is unknown


def recorded_events(project: Path) -> list[dict] | None:
    """The events of a project that was handed over, None for any other. Raises supervise.Unreadable."""
    if not any(supervise.RECORDS.glob("*.jsonl")):
        return None
    try:
        source = supervise.main_work_tree(project)
    except (supervise.Failure, OSError):
        source = None
    path = supervise.record_path(source or project)
    return supervise.read_events(path) if path.exists() else None


def progress_mark(clone: Path, step: dict, dirty: list[str]) -> str:
    """Changes with HEAD, the uncommitted files and the tasks."""
    files = []
    for name in dirty:
        try:
            found = (clone / name).stat()
            files.append([name, found.st_size, found.st_mtime_ns])
        except (OSError, ValueError):
            files.append([name])
    try:
        text = (clone / "specs" / str(step.get("spec")) / "tasks.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        text = ""
    boxes = re.findall(r"^\s*- \[([ xX])\] T\d{3,}\b", text, re.MULTILINE)
    facts = [head(clone), files, len(boxes) - boxes.count(" "), len(boxes)]
    return hashlib.sha256(json.dumps(facts).encode("utf-8")).hexdigest()


def look_at_step(clone: Path, events: list[dict], step: dict, dirty: list[str]) -> Look:
    state, worker = supervise.worker_state(events, step, clone)
    if state == "ended":
        return Look(f"{ENDED}{step.get('spec')}:{step.get('id')}:{step.get('started_at')}:{worker['state'] or 'gone'}")
    return Look(step=step, mark=progress_mark(clone, step, dirty), running=state == "running")


def look_at(folder: Path, events: list[dict] | None = None) -> Look:
    """Look at a project, or with events at the clone of a supervised one."""
    drive = Path.home() / ".claude/skills/sdd-drive/scripts/sdd_drive.py"
    try:
        status = json.loads(run(folder, "uv", "run", str(drive), "status")[1])
        if not isinstance(status, dict):
            raise ValueError("not an object")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        return Look(f"status-unreadable:{type(error).__name__}", second_look=True, remind=events is None)
    if events is not None and status.get("open_step"):
        return look_at_step(folder, events, status["open_step"], status.get("dirty") or [])
    if status.get("locked") or status.get("open_step"):
        # While the tests run there is no open step; holder tells when they started.
        step = status.get("open_step") or status.get("holder") or {}
        started = step.get("started_at")
        return Look(f"stalled:{step.get('spec')}:{started}" if running_seconds(started) > STALL_SECONDS else None)
    if events is not None and (supervise.pending_questions(events) or supervise.current_wait(events)):
        return Look()  # first the maintainer has to answer, or the time has to come
    if events is None:
        pulls = pull_requests(folder)
    else:
        delivery = supervise.open_delivery(events)
        pulls = pull_requests(folder, delivery["pr"]) if delivery else []
    following = status.get("next") or {}
    last = status.get("last_attempt") or {}
    fingerprint = json.dumps([
        status.get("reason"), status.get("branch"), head(folder),
        following.get("action"), following.get("spec"), following.get("phase"),
        last.get("ended_at"), status.get("dirty"), pulls,
    ])
    # There is briefly no open step between two phases.
    return Look(fingerprint, second_look=True, remind=True)


def observe(project: Path) -> Look:
    try:
        events = recorded_events(project)
    except supervise.Unreadable:
        return Look("records-unreadable", second_look=True)
    if events is None:
        return look_at(project)
    handover = supervise.active_handover(events)
    if handover is None:
        return Look()
    due = supervise.deadlines(events)
    if woken_deadlines(load_state().get(str(project), {}), due) != due:
        return Look(due=due)  # wakes now; the rest can wait for the next check
    return look_at(Path(handover["workspace"]), events)


def woken_deadlines(saved: dict, due: list[str]) -> list[str]:
    """Those of the deadlines that already woke the supervisor during the last hours."""
    times = saved.get("deadlines")
    times = times if isinstance(times, dict) else {}
    return [name for name in due if type(times.get(name)) in (int, float) and time.time() - times[name] <= REMIND_SECONDS]


def stalled(saved: dict, look: Look) -> str | None:
    """The fingerprint of an open step without progress. Keeps in the entry since when there is none."""
    resumed = look.running and (saved.get("woken") or "").startswith(ENDED)
    if resumed:
        del saved["woken"]  # the next end wakes again
    started = look.step.get("started_at")
    step = f"{look.step.get('id')}:{started}:"
    mark = step + look.mark
    try:
        before, since = str(saved["progress"]["mark"]), saved["progress"]["since"]
        supervise.parse_time(since)
    except (KeyError, TypeError, ValueError):
        before, since = "", started
    if resumed or (before.startswith(step) and before != mark):
        since = supervise.format_time(time.time())  # the time spent waiting for input does not count either
    elif before != mark:
        since = started
    saved["progress"] = {"mark": mark, "since": since}
    return f"stalled:{look.step.get('spec')}:{since}" if running_seconds(since) > STALL_SECONDS else None


def is_record(entry: object) -> bool:
    return (
        isinstance(entry, dict)
        and isinstance(entry.get("seen"), (str, type(None)))
        and isinstance(entry.get("woken"), (str, type(None)))
        and type(entry.get("woken_at", 0)) in (int, float)
    )


def patiently(action):
    """The result of an action on state.json. Windows denies it for a moment while another check reads or replaces the
    file; other systems never do, so there it is a real problem at once."""
    deadline = time.monotonic() + STATE_SECONDS
    while True:
        try:
            return action()
        except PermissionError:
            if not WINDOWS or time.monotonic() >= deadline:
                raise
        time.sleep(0.05)


def load_state() -> dict:
    """The records by project path. Anything else, such as the older format of one flat record, is left out. Raises
    StateInUse."""
    try:
        data = json.loads(patiently(lambda: STATE_FILE.read_text(encoding="utf-8")))
    except PermissionError:
        if WINDOWS:
            raise StateInUse
        return {}
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {key: entry for key, entry in data.items() if is_record(entry)}


def save_state(state: dict) -> None:
    temporary = STATE_FILE.with_name(f"{STATE_FILE.name}.{os.getpid()}.tmp")
    try:
        temporary.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        patiently(lambda: os.replace(temporary, STATE_FILE))
    finally:
        temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or not args[0]:
        print("usage: check.py <project path>", file=sys.stderr)
        return 1
    project = Path(args[0]).resolve()
    try:
        look = observe(project)  # the slow part, without the lock
        try:
            with supervise.Lock(supervise.RECORDS / "state.lock"):  # the checks of other projects write the same file
                return settle(project, look)
        except supervise.Failure:
            raise StateInUse
    except StateInUse:
        print("quiet", "busy")  # the next check sees the same
        return 1


def settle(project: Path, look: Look) -> int:
    """Compare what was found with the state, and write that."""
    state = load_state()
    saved = state.setdefault(str(project), {})
    if look.due is not None:
        known = woken_deadlines(saved, look.due)
        saved["deadlines"] = {name: saved["deadlines"][name] if name in known else time.time() for name in look.due}
        save_state(state)
        print("wake", ascii(f"due:{','.join(look.due)}"))
        return 0
    fingerprint = stalled(saved, look) if look.step else look.fingerprint
    wake = False
    if fingerprint is not None:
        known = saved.get("woken") == fingerprint
        confirmed = not look.second_look or saved.get("seen") == fingerprint
        overdue = look.remind and time.time() - saved.get("woken_at", 0) > REMIND_SECONDS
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
