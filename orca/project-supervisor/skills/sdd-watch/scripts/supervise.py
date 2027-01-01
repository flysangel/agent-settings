# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""The rules of a supervised project that can be checked: deadlines, red lines, limits, the merge gate, push, pull
requests, merges, records and the material of the reports.

The bot hands out the steps, judges what needs understanding and talks with the maintainer; sdd_drive.py decides the
next step and whether a spec is done. Everything happens in a clone next to the maintainer's folder. The maintainer's
folder is only read, and the events are kept in records/ of this skill, one file for each project.

Usage: uv run supervise.py <command> --project <the maintainer's folder> [options]
SKILL.md says when to use which command. Output is one JSON object on stdout; exit code 0 means success, 1 refused or
failed, 3 a missing prerequisite. Nothing runs when this file is imported.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

RECORDS = Path(__file__).resolve().parent.parent / "records"
VERSION = 1

ANSWER_SECONDS = 180  # without an answer the recommendation may be adopted after this time
REPORT_SECONDS = 3600
CI_START_SECONDS = 600  # a pull request without any check counts as failed after this time
STEP_LIMIT = 2  # interventions for one spec and stage
COMMAND_SECONDS = 120
NETWORK_SECONDS = 900
LOCK_SECONDS = 1.0

MAIN = "main"
NO_PUSH = "no-push://only-the-supervisor-pushes"  # the push address of the clone; git has no such transport
SOURCE_REF = "refs/agent-settings/source"  # the commit the maintainer handed over

RED_LINES = ("maintainer-changes", "protected-or-diverged", "spec-change", "checklist", "plan-input",
             "usage-or-repeated-failure", "merge-confirmation")
KINDS = ("decision", *RED_LINES)
SCOPES = ("technical", "requirement")
STAGES = ("plan", "tasks", "implement", "test", "check", "ci", "merge")

PREREQUISITES = ("dependency", "not-handed-over", "no-origin", "default-branch", "workspace-conflict",
                 "records-unreadable")
MESSAGES = {
    "usage": "wrong arguments: {}",
    "dependency": "{} is missing or cannot be used",
    "not-handed-over": "this project is not supervised; the maintainer has to hand it over first",
    "no-origin": "the project is not a git repository with a remote named origin",
    "default-branch": "the default branch of origin is not main",
    "workspace-conflict": "the folder of the clone is missing or holds something else; it was not changed",
    "source-dirty": "the maintainer has uncommitted changes in documents that have to be brought into main",
    "docs-conflict": "main and the maintainer's documents cannot be put together",
    "diverged": "{}",
    "remote-changed": "{}",
    "secret": "a text or a change looks like it holds a secret; it is not shown",
    "private": "the text holds an e-mail address or a path of this machine; write it without them",
    "busy": "{}",
    "pr-open": "pull request {} is not merged yet",
    "pr-closed": "pull request {} was closed without being merged",
    "red-line": "only the maintainer can decide this; keep waiting",
    "too-early": "the maintainer still has time to answer",
    "limit": "the same problem was already repaired 2 times; ask the maintainer",
    "gate": "the merge gate has not passed",
    "records-unreadable": "the records of this project are damaged; nothing was changed",
    "not-ready": "{}",
    "command-failed": "{}",
}


class Failure(Exception):
    def __init__(self, reason: str, *args, **fields):
        super().__init__(reason)
        self.reason = reason
        self.message = MESSAGES[reason].format(*args)
        self.fields = fields


class Unreadable(Exception):
    """A record that is damaged."""


# ------------------------------------------------------------------ processes and time


def now() -> float:
    return time.time()


def run(args: list[str], cwd: Path, *, stdin: bytes | None = None, env: dict[str, str] | None = None,
        timeout: float = COMMAND_SECONDS) -> subprocess.CompletedProcess:
    """Every process this script starts. Raises FileNotFoundError when the command does not exist."""
    command = shutil.which(args[0])  # Windows needs the full name of a .cmd file
    if command is None:
        raise FileNotFoundError(args[0])
    extra = {"creationflags": 0x08000000} if os.name == "nt" else {}  # no console window
    source = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
    return subprocess.run(
        [command, *args[1:]], cwd=cwd, capture_output=True, timeout=timeout,
        # Without optional locks git does not refresh the index of a folder that is only read.
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0", **(env or {})}, **source, **extra)


def call(args: list[str], cwd: Path, **options) -> subprocess.CompletedProcess:
    """run for a command that has to exist and to end in time."""
    name = " ".join(args[:2]) if args[0] != "git" else f"git {next((a for a in args[1:] if a[0] != '-'), '')}"
    try:
        return run(args, cwd, **options)
    except FileNotFoundError:
        if not Path(cwd).is_dir():
            raise Failure("workspace-conflict")
        raise Failure("dependency", args[0])
    except NotADirectoryError:
        raise Failure("workspace-conflict")
    except subprocess.TimeoutExpired:
        raise Failure("command-failed", f"{name} took too long")


def git_try(cwd: Path, *args: str, **options) -> str | None:
    """The output of git without the last newline, or None when it failed."""
    done = call(["git", *args], cwd, **options)
    return done.stdout.decode("utf-8", "replace").removesuffix("\n") if done.returncode == 0 else None


def git(cwd: Path, *args: str, **options) -> str:
    out = git_try(cwd, *args, **options)
    if out is None:
        # The message of git is not repeated: it can hold an address with a password.
        raise Failure("command-failed", f"git {args[0]} failed")
    return out


def format_time(seconds: float) -> str:
    return datetime.fromtimestamp(int(seconds), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(text: str) -> float:
    """Raises ValueError."""
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


# ------------------------------------------------------------------ the deployed skills

_drive: dict[Path, object] = {}


def drive_path() -> Path:
    return Path.home() / ".claude" / "skills" / "sdd-drive" / "scripts" / "sdd_drive.py"


def drive():
    """The deployed sdd_drive.py as a module, with sdd-grill's loaded. Used for its lists and the forms of its files;
    its commands are always run as the command line."""
    path = drive_path()
    if path not in _drive:
        keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec = importlib.util.spec_from_file_location(f"_supervise_sdd_drive_{len(_drive)}", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            usable = module.load_grill() is not None
        except Exception:
            usable = False
        finally:
            sys.dont_write_bytecode = keep
        if not usable:
            raise Failure("dependency", "the deployed sdd-drive or sdd-grill skill")
        _drive[path] = module
    return _drive[path]


def grill():
    return drive().G()


# ------------------------------------------------------------------ texts

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
MACHINE_PATH = re.compile(r"(?<![\w.])/(?:home|Users|root|mnt|media)/\w|\b[A-Za-z]:[\\/]\w")


def is_private(text: str, folders: list[Path]) -> bool:
    if EMAIL.search(text) or MACHINE_PATH.search(text):
        return True
    return any(len(form) > 3 and form in text for folder in folders for form in (str(folder), folder.as_posix()))


def check_text(text: str, folders: list[Path]) -> None:
    """Every text that the bot writes, and everything that goes to the maintainer or to GitHub."""
    if grill().looks_like_secret(text):
        raise Failure("secret")
    if is_private(text, [*folders, Path.home()]):
        raise Failure("private")


# ------------------------------------------------------------------ records

EVENT_FIELDS = {
    "handover": ("source", "workspace", "commit", "specs"),
    "dispatch": ("spec", "phase", "step", "agent", "model", "session", "reason"),
    "delivery": ("branch", "spec", "pr", "head"),
    "question": ("kind", "spec", "background", "options", "recommended", "scope"),
    "answer": ("question", "text"),
    "adoption": ("question", "option", "why"),
    "intervention": ("spec", "stage", "problem", "options", "action", "why", "scope", "repair_task"),
    "judgement": ("spec", "item", "value", "why", "head"),
    "confirmation": ("spec", "condition", "text", "head"),
    "wait": ("until", "reason"),
    "merge": ("pr", "spec", "head"),
    "report": ("kind",),
    "stop": ("reason",),
}


def read_events(path: Path) -> list[dict]:
    """The events of a record. An incomplete last line is left out. Raises Unreadable for anything else that is wrong."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return []
    except OSError:
        raise Unreadable
    events: list[dict] = []
    for line in data.split(b"\n")[:-1]:
        try:
            event = json.loads(line.decode("utf-8"))
            if not (isinstance(event, dict) and event["v"] == VERSION and type(event["id"]) is int
                    and event["id"] > (events[-1]["id"] if events else 0)
                    and all(name in event for name in EVENT_FIELDS[event["type"]])):
                raise ValueError
            parse_time(event["at"])
            if event["type"] == "wait":
                parse_time(event["until"])
        except (ValueError, KeyError, TypeError):
            raise Unreadable
        events.append(event)
    return events


def append_events(path: Path, events: list[dict], new: list[dict]) -> list[dict]:
    """Add events (type and fields) after the ones read before, in one write; returns them as they were written."""
    written = []
    number = events[-1]["id"] if events else 0
    for event in new:
        assert set(event) == {"type", *EVENT_FIELDS[event["type"]]}, event
        number += 1
        written.append({"v": VERSION, "id": number, "at": format_time(now()), **event})
    lines = "".join(json.dumps(event, ensure_ascii=False) + "\n" for event in written).encode("utf-8")
    with open(path, "a+b") as handle:
        handle.seek(0)
        data = handle.read()
        if data and not data.endswith(b"\n"):
            handle.truncate(data.rfind(b"\n") + 1)  # the rest of a write that was interrupted
        handle.seek(0, os.SEEK_END)
        handle.write(lines)
        handle.flush()
        os.fsync(handle.fileno())
    events.extend(written)
    return written


class Lock:
    """An operating-system lock on a file; released when the process ends."""

    def __init__(self, path: Path):
        self.path = path

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = open(self.path, "a+b")
        deadline = time.monotonic() + LOCK_SECONDS
        while True:
            try:
                if os.name == "nt":
                    import msvcrt

                    self.handle.seek(0)
                    msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except OSError:
                if time.monotonic() >= deadline:
                    self.handle.close()
                    raise Failure("busy", "another command is running for this project")
                time.sleep(0.05)

    def __exit__(self, *exc):
        if os.name == "nt":
            import msvcrt

            self.handle.seek(0)
            msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
        self.handle.close()


def main_work_tree(project: Path) -> Path | None:
    """The folder of the main work tree; None when project is not in a git repository. All work trees share it."""
    if not project.is_dir():
        return None
    first = (git_try(project, "worktree", "list", "--porcelain") or "").split("\n")[0]
    return Path(first.removeprefix("worktree ")).resolve() if first.startswith("worktree ") else None


def record_path(source: Path) -> Path:
    digest = hashlib.sha256(str(source).encode("utf-8", "surrogatepass")).hexdigest()
    return RECORDS / f"{source.name}-{digest[:8]}.jsonl"


# What the events say. check.py uses these functions too, so they need nothing but the events.


def of_type(events: list[dict], *kinds: str) -> list[dict]:
    return [event for event in events if event["type"] in kinds]


def active_handover(events: list[dict]) -> dict | None:
    """The latest handover, unless the tracking was stopped after it."""
    last = (of_type(events, "handover", "stop") or [None])[-1]
    return last if last is not None and last["type"] == "handover" else None


def this_period(events: list[dict]) -> list[dict]:
    """The events since the last stop before the current handover."""
    stops = [index for index, event in enumerate(events) if event["type"] == "stop"]
    return events[stops[-1] + 1:] if stops else events


def open_delivery(events: list[dict]) -> dict | None:
    """The delivery whose pull request is not merged yet."""
    last = (of_type(events, "delivery") or [None])[-1]
    if last is None or any(event["pr"] == last["pr"] for event in of_type(events, "merge")):
        return None
    return last


# ------------------------------------------------------------------ a project


class Work:
    """A supervised project: where its things are and its events."""

    def __init__(self, source: Path):
        self.source = source
        self.workspace = source.parent / f"{source.name}-bot"
        self.path = record_path(source)
        self.events: list[dict] = []

    def load(self) -> None:
        try:
            self.events = read_events(self.path)
        except Unreadable:
            raise Failure("records-unreadable")

    @property
    def handover(self) -> dict:
        found = active_handover(self.events)
        if found is None:
            raise Failure("not-handed-over")
        return found

    def check(self, *texts: str) -> None:
        for text in texts:
            check_text(text, [self.source, self.workspace])

    def add(self, kind: str, **fields) -> dict:
        return append_events(self.path, self.events, [{"type": kind, **fields}])[0]

    def add_once(self, kind: str, **fields) -> dict:
        """add, unless the latest event of this kind already says the same."""
        last = (of_type(self.events, kind) or [None])[-1]
        if last is not None and last["id"] > self.handover["id"] and all(last[k] == v for k, v in fields.items()):
            return last
        return self.add(kind, **fields)

    def is_ours(self) -> bool:
        """Whether the folder of the clone is the clone of this project."""
        if not (self.workspace / ".git").exists():
            return False
        return git_try(self.workspace, "config", "--local", "--get", "agentsettings.source") == str(self.source)

    def need_workspace(self) -> Path:
        if not self.is_ours():
            raise Failure("workspace-conflict")
        return self.workspace


# ------------------------------------------------------------------ files of a commit


def blobs(repo: Path, revision: str, paths: list[str]) -> dict[str, bytes]:
    """The content of the files at a commit; a path that does not exist there is left out."""
    if not paths:
        return {}
    request = "".join(f"{revision}:{path}\n" for path in paths).encode("utf-8", "surrogateescape")
    done = call(["git", "cat-file", "--batch"], repo, stdin=request)
    data, found = done.stdout, {}
    for path in paths:
        header, _, data = data.partition(b"\n")
        if header.endswith(b" missing"):
            continue
        size = int(header.rsplit(b" ", 1)[1])
        found[path], data = data[:size], data[size + 1:]
    return found


def specs_at(repo: Path, revision: str) -> dict[str, bool]:
    """Every spec folder at a commit, and whether all its tasks are checked."""
    names = (git_try(repo, "ls-tree", "-r", "-z", "--name-only", revision, "--", "specs/") or "").split("\0")
    folders = {name.split("/")[1] for name in names if name.count("/") >= 2}
    folders = {name for name in folders if grill().spec_number(name) is not None}
    tasks = blobs(repo, revision, [f"specs/{name}/tasks.md" for name in sorted(folders)])
    result = {}
    for name in folders:
        text = grill().normalize_newlines(tasks.get(f"specs/{name}/tasks.md", b"")).decode("utf-8", "replace")
        entries = drive().task_entries(text)
        result[name] = bool(entries) and all(checked for _, checked in entries)
    return result


def in_number_order(names) -> list[str]:
    return sorted(names, key=lambda name: (int(grill().spec_number(name).replace("-", "")), name))


SPECKIT_SKILL = re.compile(r"\.(?:claude|agents)/skills/speckit-[^/]+/")


def is_document(path: str, wanted) -> bool:
    """Whether the documents of a handover include this file. wanted(spec) tells for which specs."""
    if path.startswith(".specify/"):
        # Not the run records of the SDD skills and the local state of Spec Kit, in case they were committed.
        return path != drive().FEATURE_JSON and not re.match(r"\.specify/sdd-[^/]+/", path)
    if SPECKIT_SKILL.match(path):
        return True
    parts = path.split("/")
    if len(parts) < 3 or parts[0] != "specs" or grill().spec_number(parts[1]) is None or not wanted(parts[1]):
        return False
    return parts[2] == "checklists" if len(parts) > 3 else parts[2] in ("spec.md", grill().PLAN_INPUT_NAME)


def changed_files(repo: Path) -> list[str]:
    """Uncommitted changes, with the untracked files; nothing in the folder is written."""
    parts = iter(git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all").split("\0"))
    result = set()
    for item in parts:
        if len(item) > 3:
            result.add(item[3:])
            if item[0] in "RC":
                result.add(next(parts, ""))
    return sorted(path for path in result if path and not drive().excluded(path.rstrip("/")))


# ------------------------------------------------------------------ handover, stop


def command_handover(project: Path, options) -> dict:
    source = main_work_tree(project)
    root = git_try(project, "rev-parse", "--show-toplevel") if source else None
    url = git_try(source, "remote", "get-url", "origin") if root else None
    if not url:
        raise Failure("no-origin")
    root = Path(root)
    if git_try(root, "config", "--local", "--get", "agentsettings.source"):
        raise Failure("usage", "this folder is the clone of the supervisor, not the maintainer's project")
    default = git(source, "ls-remote", "--symref", "origin", "HEAD", timeout=NETWORK_SECONDS)
    if default.split("\n")[0] != f"ref: refs/heads/{MAIN}\tHEAD":
        raise Failure("default-branch")
    work = Work(source)
    with Lock(work.path.with_suffix(".lock")):
        work.load()
        created = make_workspace(work, url)
        clone = work.workspace
        # The maintainer's folder is only read. This ref is outside refs/remotes, where sdd-drive looks for pushes.
        git(clone, "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", str(root), f"+HEAD:{SOURCE_REF}",
            timeout=NETWORK_SECONDS)
        commit = git(clone, "rev-parse", f"{SOURCE_REF}^{{commit}}")
        theirs, ours = specs_at(clone, commit), specs_at(clone, f"origin/{MAIN}")
        finished = {name for state in (theirs, ours) for name, done in state.items() if done}
        dirty = [path for path in changed_files(root) if is_document(path, lambda spec: spec not in finished)]
        if dirty:
            raise Failure("source-dirty", paths=[drive().clean_path(path) for path in dirty])
        event, recorded = active_handover(work.events), False
        if event is None or (event["commit"], event["workspace"]) != (commit, str(clone)):
            event = work.add("handover", source=str(source), workspace=str(clone), commit=commit,
                             specs=in_number_order({*theirs, *ours} - finished))
            recorded = True
    return {"project": work.path.stem, **{key: event[key] for key in ("source", "workspace", "commit", "specs")},
            "created": created, "recorded": recorded}


def make_workspace(work: Work, url: str) -> bool:
    """Make the clone or bring its settings and refs up to date; whether it was made now."""
    clone, created = work.workspace, False
    if not os.path.lexists(clone):
        # The mark is set before anything is fetched, so an interrupted clone is still known as ours.
        git(work.source, "clone", "--quiet", "-c", f"agentsettings.source={work.source}",
            "-c", f"remote.origin.pushurl={NO_PUSH}", url, str(clone), timeout=NETWORK_SECONDS)
        created = True
    elif not work.is_ours():
        raise Failure("workspace-conflict")
    settings = {"remote.origin.pushurl": NO_PUSH}
    for name in ("user.name", "user.email"):
        value = git_try(work.source, "config", "--local", "--get", name)
        if value:
            settings[name] = value
    for name, value in settings.items():
        if git_try(clone, "config", "--local", "--get", name) != value:
            git(clone, "config", "--local", name, value)
    if not created:
        fetch(clone)
    if git_try(clone, "rev-parse", "--verify", "--quiet", "HEAD") is None:  # the clone was interrupted
        git(clone, "switch", "--quiet", "--force-create", MAIN, "--track", f"origin/{MAIN}")
    return created


def fetch(clone: Path) -> None:
    git(clone, "fetch", "--quiet", "--prune", "origin", timeout=NETWORK_SECONDS)


def command_stop(work: Work, options) -> dict:
    work.handover
    work.check(options.reason)
    delivery = open_delivery(work.events)
    return {"event": work.add("stop", reason=options.reason), "open_pr": delivery["pr"] if delivery else None}


# ------------------------------------------------------------------ waiting


def command_wait(work: Work, options) -> dict:
    work.handover
    work.check(options.reason)
    return {"event": work.add_once("wait", until=options.until, reason=options.reason)}


# ------------------------------------------------------------------ the command line


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # The message of argparse repeats the arguments, which can hold a secret.
        raise Failure("usage", f"see SKILL.md for {self.prog.split()[-1]}")


def spec_name(text: str) -> str:
    name = text.replace("\\", "/").removeprefix("specs/").rstrip("/")
    if not re.fullmatch(r"(?:\d{8}-\d{6}|\d{3,})-[^/\s]+", name):
        raise ValueError
    return name


def filled(text: str) -> str:
    if not text.strip():
        raise ValueError
    return text.strip()


def one_line(text: str) -> str:
    return " ".join(filled(text).split())


def utc(text: str) -> str:
    return format_time(parse_time(text))


def positive(text: str) -> int:
    if not re.fullmatch(r"[1-9]\d{0,8}", text, re.ASCII):
        raise ValueError
    return int(text)


def make_parser() -> Parser:
    parser = Parser(prog="supervise", add_help=False, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Parser)

    def command(name: str):
        sub = commands.add_parser(name, add_help=False, allow_abbrev=False)
        sub.add_argument("--project", required=True, type=filled)
        return sub

    def text(sub, *names: str) -> None:
        for name in names:
            sub.add_argument(name, required=True, type=filled)

    def target(sub) -> None:
        either = sub.add_mutually_exclusive_group(required=True)
        either.add_argument("--spec", type=spec_name)
        either.add_argument("--docs", action="store_true")

    for name in ("handover", "status", "docs", "sync"):
        command(name)
    for name in ("deliver", "gate", "merge"):
        target(command(name))
    sub = command("dispatch")
    sub.add_argument("--step", required=True, type=positive)
    text(sub, "--session")
    sub = command("judge")
    target(sub)
    sub.add_argument("--item", required=True, choices=("platforms", "leftovers", "acceptance", "risk"))
    sub.add_argument("--value", required=True, choices=("pass", "fail", "low", "high"))
    text(sub, "--why")
    sub = command("confirm")
    target(sub)
    sub.add_argument("--condition", required=True,
                     choices=("protected", "secrets", "leftovers", "acceptance", "risk", "decisions"))
    text(sub, "--text")
    sub = command("ask")
    sub.add_argument("--kind", required=True, choices=KINDS)
    sub.add_argument("--spec", type=spec_name)
    text(sub, "--background")
    sub.add_argument("--option", required=True, action="append", type=filled)
    sub.add_argument("--recommended", required=True, type=positive)
    sub.add_argument("--scope", required=True, choices=SCOPES)
    sub = command("answer")
    sub.add_argument("--question", required=True, type=positive)
    text(sub, "--text")
    sub = command("adopt")
    sub.add_argument("--question", required=True, type=positive)
    text(sub, "--why")
    sub = command("intervene")
    sub.add_argument("--spec", required=True, type=spec_name)
    sub.add_argument("--stage", required=True, choices=STAGES)
    text(sub, "--problem")
    sub.add_argument("--option", required=True, action="append", type=filled)
    text(sub, "--action", "--why")
    sub.add_argument("--scope", required=True, choices=SCOPES)
    sub.add_argument("--repair-task", type=one_line)
    sub = command("wait")
    sub.add_argument("--until", required=True, type=utc)
    text(sub, "--reason")
    sub = command("report")
    either = sub.add_mutually_exclusive_group(required=True)
    either.add_argument("--hourly", dest="kind", action="store_const", const="hourly")
    either.add_argument("--final", dest="kind", action="store_const", const="final")
    sub.add_argument("--sent", action="store_true")
    text(command("stop"), "--reason")
    return parser


READ_ONLY = ("status", "gate")  # and report without --sent: these take no lock


def execute(argv: list[str]) -> dict:
    options = make_parser().parse_args(argv)
    if options.command in ("ask", "intervene") and len(options.option) < 2:
        raise Failure("usage", "give at least two options")
    if options.command == "ask" and options.recommended > len(options.option):
        raise Failure("usage", "--recommended is the number of one of the options")
    if options.command == "judge" and (options.item == "risk") != (options.value in ("low", "high")):
        raise Failure("usage", "the value is low or high for risk, pass or fail for the others")
    drive()
    project = Path(options.project).resolve()
    if options.command == "handover":
        return command_handover(project, options)
    source = main_work_tree(project)
    if source is None:
        raise Failure("not-handed-over")
    work = Work(source)
    handler = globals()["command_" + options.command]
    if options.command in READ_ONLY or (options.command == "report" and not options.sent):
        work.load()
        return handler(work, options)
    if not work.path.exists():  # nothing is written for a project nobody handed over
        raise Failure("not-handed-over")
    with Lock(work.path.with_suffix(".lock")):
        work.load()
        return handler(work, options)


def main(argv: list[str] | None = None, stdout=None) -> int:
    code = 0
    try:
        data = execute(sys.argv[1:] if argv is None else argv)
    except Failure as error:
        data = {"error": error.message, "reason": error.reason, **error.fields}
        code = 3 if error.reason in PREREQUISITES else 1
    except OSError as error:
        data = {"error": f"could not read or write a file: {error.strerror}", "reason": "command-failed"}
        code = 1
    out = sys.stdout.buffer if stdout is None else stdout
    out.write((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8", "replace"))
    out.flush()
    return code


if __name__ == "__main__":
    sys.exit(main())
