"""Unit tests for claude/skills/sdd-drive/scripts/sdd_drive.py: the next step, start, finish, abandon and test.

The contract is specs/019-sdd-drive-slim/contracts/cli.md and data-model.md. Every test builds its own fake project
under tmp_path; HOME points at a temporary folder and git ignores the global and system settings. No model is started:
a test plays the executor by changing the files of the project itself, between start and finish.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from conftest import REPO_ROOT, git_run, tree_snapshot, write_tree

SCRIPT = REPO_ROOT / "claude" / "skills" / "sdd-drive" / "scripts" / "sdd_drive.py"
OWN_GITIGNORE = b"# Created by sdd-drive. Local run records; never committed.\n*\n"
SECRET_TEXT = "(not shown: looks like a secret)"
SECRET_VALUE = "ghp_" + "a" * 30
PY = sys.executable
PASS_CMD = f'"{PY}" -c "import sys; sys.exit(0)"'
FAIL_CMD = f'"{PY}" -c "import sys; print(\'boom\'); sys.exit(3)"'


# ------------------------------------------------------------------ fixtures


@pytest.fixture(scope="session")
def drive_module():
    spec = importlib.util.spec_from_file_location("sdd_drive_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(autouse=True)
def drive_env(tmp_path, monkeypatch):
    home = tmp_path / "fake-home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    empty = home / "empty-gitconfig"
    empty.write_bytes(b"")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    for variable in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(variable, raising=False)
    return tmp_path


class Result:
    def __init__(self, code: int, out: bytes, err: bytes):
        self.code = code
        self.out = out
        self.err = err

    def describe(self) -> str:
        """The whole outcome, for assertion messages: when CI fails, the log shows why."""
        return (f"exit code {self.code}\nstdout:\n{self.out.decode('utf-8', 'replace')}\n"
                f"stderr:\n{self.err.decode('utf-8', 'replace')}")

    @property
    def json(self) -> dict:
        try:
            return json.loads(self.out.decode("utf-8"))
        except ValueError:
            raise AssertionError("output is not JSON\n" + self.describe()) from None

    @property
    def text(self) -> str:
        return self.out.decode("utf-8")


def drive(module, root: Path, *argv: str) -> Result:
    """Call main the way `uv run sdd_drive.py <argv>` would, in root."""
    out, err = io.BytesIO(), io.BytesIO()
    code = module.main(list(argv), root=root, stdout=out, stderr=err)
    return Result(code, out.getvalue(), err.getvalue())


def drive_real(root: Path, *argv: str, script: Path = SCRIPT, **kwargs) -> subprocess.CompletedProcess:
    """Run the real script through uv in root."""
    return subprocess.run(["uv", "run", "--quiet", str(script), *argv], cwd=root, capture_output=True,
                          stdin=subprocess.DEVNULL, **kwargs)


SPECKIT_SKILLS = ("speckit-plan", "speckit-tasks", "speckit-implement", "speckit-converge")


GIT_SETTINGS = "[user]\n\tname = test\n\temail = test@example.invalid\n[core]\n\tautocrlf = false\n"


SKILL_DIRS = {"claude": ".claude/skills", "agy": ".agents/skills"}
AGENTS = tuple(SKILL_DIRS)


def make_project(tmp_path: Path, name: str = "proj", git: bool = True, skills=SPECKIT_SKILLS, specs: dict | None = None,
                 commit: bool = True, agents=AGENTS) -> Path:
    """A fake project: Spec Kit's templates and scripts copied from this repo, minimal speckit-* skills for each of
    agents."""
    root = tmp_path / name
    root.mkdir()
    shutil.copytree(REPO_ROOT / ".specify" / "templates", root / ".specify" / "templates")
    shutil.copytree(REPO_ROOT / ".specify" / "scripts", root / ".specify" / "scripts")
    files = {".specify/memory/constitution.md": "# Constitution\n\nTests run with pytest.\n"}
    for agent in agents:
        for skill in skills:
            files[f"{SKILL_DIRS[agent]}/{skill}/SKILL.md"] = f"---\nname: {skill}\n---\n{skill}\n"
    write_tree(root, files)
    for spec_name, options in (specs or {}).items():
        add_spec(root, spec_name, **options)
    if git:
        git_run(root, "init", "--quiet")
        # The same three settings as `git config user.name test` and so on, without three more processes
        # (each process start costs much more on Windows; test_project_git_settings checks the result).
        with open(root / ".git" / "config", "a", encoding="utf-8", newline="\n") as config:
            config.write(GIT_SETTINGS)
        if commit:
            commit_all(root, "initial")
    return root


def test_project_git_settings(tmp_path):
    root = make_project(tmp_path)
    assert git_run(root, "config", "--local", "--get", "user.name").strip() == "test"
    assert git_run(root, "config", "--local", "--get", "user.email").strip() == "test@example.invalid"
    assert git_run(root, "config", "--local", "--get", "core.autocrlf").strip() == "false"
    assert git_run(root, "log", "--format=%an <%ae>").strip() == "test <test@example.invalid>"


def commit_all(root: Path, message: str = "commit") -> None:
    git_run(root, "add", "-A")
    git_run(root, "commit", "--quiet", "--allow-empty", "-m", message)


def spec_text(name: str, requirements: int = 3, stories: int = 2) -> str:
    lines = [f"# Feature Specification: {name}", ""]
    lines += [f"### User Story {i} - story (Priority: P1)" for i in range(1, stories + 1)]
    lines += [f"- **FR-{i:03d}**: requirement {i}" for i in range(1, requirements + 1)]
    return "\n".join(lines) + "\n"


def plan_text(name: str, command: str | None = PASS_CMD) -> str:
    testing = f"**Testing**: `{command}`" if command is not None else "**Testing**: pytest"
    return f"# Implementation Plan: {name}\n\n**Language/Version**: Python 3.11\n\n{testing}\n\nBody.\n"


def tasks_text(name: str, total: int, checked: int = 0) -> str:
    lines = [f"# Tasks: {name}", "", "## Phase 1: Setup", ""]
    for i in range(1, total + 1):
        mark = "x" if i <= checked else " "
        lines.append(f"- [{mark}] T{i:03d} Do step {i}")
    return "\n".join(lines) + "\n"


def add_spec(root: Path, name: str, plan: bool | str = False, tasks: tuple[int, int] | str | None = None,
             command: str | None = PASS_CMD) -> None:
    files = {f"specs/{name}/spec.md": spec_text(name)}
    if plan is True:
        files[f"specs/{name}/plan.md"] = plan_text(name, command)
    elif isinstance(plan, str):
        files[f"specs/{name}/plan.md"] = plan
    if isinstance(tasks, tuple):
        files[f"specs/{name}/tasks.md"] = tasks_text(name, *tasks)
    elif isinstance(tasks, str):
        files[f"specs/{name}/tasks.md"] = tasks
    write_tree(root, files)


def bare_remote(tmp_path: Path, root: Path) -> Path:
    remote = tmp_path / "remote.git"
    git_run(tmp_path, "init", "--quiet", "--bare", str(remote))
    git_run(root, "remote", "add", "origin", str(remote))
    git_run(root, "push", "--quiet", "origin", "HEAD")
    git_run(root, "fetch", "--quiet", "origin")
    return remote


def state_file(root: Path) -> Path:
    return root / ".specify" / "sdd-drive" / "state.json"


def read_state(root: Path) -> dict:
    """state.json; on Windows a read may meet a command replacing the file, so PermissionError is retried."""
    deadline = time.monotonic() + 5
    while True:
        try:
            data = state_file(root).read_bytes()
            break
        except PermissionError:
            if os.name != "nt" or time.monotonic() >= deadline:
                raise
            time.sleep(0.02)
    return json.loads(data.decode("utf-8"))


def write_state(root: Path, state: dict) -> None:
    folder = root / ".specify" / "sdd-drive"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / ".gitignore").write_bytes(OWN_GITIGNORE)
    state_file(root).write_bytes((json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def blank_state(baseline=(), **changes) -> dict:
    state = {"tool": "sdd-drive", "schema": 2, "attempts": [], "baseline": list(baseline), "baseline_reset": False,
             "tests": []}
    state.update(changes)
    return state


T0 = "2026-11-21T10:00:00Z"
T1 = "2026-11-21T10:05:00Z"


def attempt(id: int = 1, spec: str = "001-alpha", phase: str = "plan", outcome: str | None = "succeeded",
            **changes) -> dict:
    record = {
        "id": id, "spec": spec, "phase": phase, "agent": "claude", "model": "opus", "reason": "Design work.",
        "started_at": T0, "ended_at": None if outcome is None else T1, "outcome": outcome, "report": None,
        "problems": [], "worktree": None, "task_ids": None, "convergence": None, "tasks_hash": None, "appended": None,
    }
    record.update(changes)
    return record


def test_record(spec: str, tasks_hash: str, exit_code: int = 0, head: str | None = None, command: str = "pytest") -> dict:
    return {"spec": spec, "tasks_hash": tasks_hash, "command": command, "exit_code": exit_code, "head": head, "at": T0}


test_record.__test__ = False  # not a test function


def head_of(root: Path) -> str:
    return git_run(root, "rev-parse", "HEAD").strip()


def hash_of(module, root: Path, spec: str) -> str:
    module.load_grill()
    return module.tasks_hash(root, spec)


LOCK_HOLDER = r"""
import os, sys, time
path = sys.argv[1]
os.makedirs(os.path.dirname(path), exist_ok=True)
handle = open(path, "a+b")
if os.name == "nt":
    import msvcrt
    handle.seek(0)
    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
else:
    import fcntl
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
print("locked", flush=True)
sys.stdin.readline()
"""


@contextlib.contextmanager
def hold_lock(root: Path):
    """Another process holds .specify/sdd-drive/lock until the block ends.

    Inside the block every platform behaves like Windows: reading the lock file fails (windows_lock_reads).
    """
    folder = root / ".specify" / "sdd-drive"
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / ".gitignore").exists():
        (folder / ".gitignore").write_bytes(OWN_GITIGNORE)
    holder = subprocess.Popen([PY, "-c", LOCK_HOLDER, str(folder / "lock")], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE)
    try:
        assert holder.stdout.readline().strip() == b"locked"
        with pytest.MonkeyPatch.context() as patch, windows_lock_reads(patch, root):
            yield holder
    finally:
        if holder.poll() is None:
            holder.stdin.close()
            holder.wait(timeout=30)


LOCK_REL = ".specify/sdd-drive/lock"


def snapshot_without_lock(root: Path) -> dict:
    """tree_snapshot that never opens the lock file: while it is locked, Windows refuses to read its bytes."""
    return tree_snapshot(root, exclude=(LOCK_REL,))


class LockedRead:
    """A file object for the lock file that behaves like Windows while the byte range is locked: open succeeds,
    reading fails with PermissionError, everything else (seek, fileno, close) works."""

    def __init__(self, handle):
        self._handle = handle

    def _refuse(self, *args, **kwargs):
        raise PermissionError(13, "Permission denied")

    read = readall = readinto = readline = readlines = _refuse

    def __iter__(self):
        self._refuse()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._handle.close()
        return False

    def __getattr__(self, name):
        return getattr(self._handle, name)


@contextlib.contextmanager
def windows_lock_reads(monkeypatch, root: Path):
    """While active, any open() of the lock file returns LockedRead (builtins.open, io.open and Path.open)."""
    import builtins

    target = os.path.normcase(os.path.abspath(root / LOCK_REL))
    real_open = io.open

    def locked_open(file, *args, **kwargs):
        handle = real_open(file, *args, **kwargs)
        if isinstance(file, (str, os.PathLike)) and os.path.normcase(os.path.abspath(file)) == target:
            return LockedRead(handle)
        return handle

    with monkeypatch.context() as patch:
        patch.setattr(builtins, "open", locked_open)
        patch.setattr(io, "open", locked_open)
        yield


def start_step(module, root: Path, spec: str, phase: str, agent: str = "claude", model: str = "sonnet",
               reason: str = "Mechanical work.", *extra: str) -> Result:
    return drive(module, root, "start", "--spec", spec, "--phase", phase, "--agent", agent, "--model", model,
                 "--reason", reason, *extra)


def finish_step(module, root: Path, *extra: str, id: int | None = None, status: str = "completed",
                summary: str = "Done.") -> Result:
    """finish for the last attempt, or for id."""
    number = read_state(root)["attempts"][-1]["id"] if id is None else id
    return drive(module, root, "finish", "--id", str(number), "--status", status, "--summary", summary, *extra)


FAILED = ("--kind", "other", "--step", "T002", "--failure-reason", "It broke.")


def good_work(root: Path, spec: str, phase: str) -> None:
    """What an executor that does its work leaves behind, not committed."""
    folder = root / "specs" / spec
    if phase == "plan":
        write_tree(folder, {"plan.md": plan_text(spec)})
    elif phase == "tasks":
        write_tree(folder, {"tasks.md": tasks_text(spec, 3)})
    elif phase == "implement":
        text = (folder / "tasks.md").read_text(encoding="utf-8")
        write_tree(root, {f"specs/{spec}/tasks.md": text.replace("- [ ]", "- [x]"), f"src/{spec}.py": "x = 1\n"})


def run_phase(module, root: Path, spec: str, phase: str, agent: str = "claude", work=good_work, commit: bool = True,
              convergence: str = "converged", *extra: str) -> dict:
    """start, the work of an executor, finish with status completed; the output of finish."""
    started = start_step(module, root, spec, phase, agent, "sonnet", "Mechanical work.", *extra)
    assert started.code == 0, started.describe()
    work(root, spec, phase)
    if commit and (root / ".git").exists() and git_run(root, "status", "--porcelain").strip():
        commit_all(root, f"{phase} of {spec}")
    done = finish_step(module, root, *(("--convergence", convergence) if phase == "check" else ()))
    assert done.code == 0, done.describe()
    return done.json


def status(module, root: Path) -> dict:
    result = drive(module, root, "status")
    assert result.code == 0, result.out
    return result.json


# ======================================================== arguments and output


START = ["start", "--spec", "001-alpha", "--phase", "plan", "--agent", "claude", "--model", "opus", "--reason", "r"]
FINISH = ["finish", "--id", "1", "--status", "completed", "--summary", "s"]
FINISH_FAILED = ["finish", "--id", "1", "--status", "failed", "--summary", "s", *FAILED]


def changed_argv(argv: list[str], **values) -> list[str]:
    """argv with the value after --name replaced, or without the option when the value is None."""
    result = list(argv)
    for name, value in values.items():
        index = result.index("--" + name.replace("_", "-"))
        result[index:index + 2] = [] if value is None else [result[index], value]
    return result


@pytest.mark.parametrize("argv", [
    [], ["nope"], ["status", "extra"], ["status", "--ignore-checklists"], ["test"], ["clear", "--all"],
    ["test", "--spec", "001-alpha", "--spec", "001-alpha"], ["keep-plan"], ["abandon"], ["abandon", "--id", "x"],
    START[:-1], [*START, "--ignore-checklists", "--ignore-checklists"],
    *[changed_argv(START, **{name: None}) for name in ("spec", "phase", "agent", "model", "reason")],
    changed_argv(START, spec="../x"), changed_argv(START, phase="test"), changed_argv(START, agent="codex"),
    changed_argv(START, model="bad model"), changed_argv(START, model="x" * 65), changed_argv(START, model="opus\n"),
    changed_argv(START, reason="x" * 301), changed_argv(START, reason="two\nlines"), changed_argv(START, reason="  "),
    *[changed_argv(FINISH, **{name: None}) for name in ("id", "status", "summary")],
    changed_argv(FINISH, id="0"), changed_argv(FINISH, id="-1"), changed_argv(FINISH, id="1.0"),
    changed_argv(FINISH, status="done"), changed_argv(FINISH, summary="x" * 1001),
    changed_argv(FINISH, summary="a\nb"), changed_argv(FINISH, summary=""),
    [*FINISH, "--tasks", "T001"], [*FINISH, *FAILED], [*FINISH, "--kind", "other"], [*FINISH, "--convergence", "maybe"],
    *[changed_argv(FINISH_FAILED, **{name: None}) for name in ("kind", "step", "failure_reason")],
    changed_argv(FINISH_FAILED, kind="bug"), changed_argv(FINISH_FAILED, step="x" * 201),
    changed_argv(FINISH_FAILED, failure_reason="x" * 1001), changed_argv(FINISH_FAILED, failure_reason="a\rb"),
    [*FINISH_FAILED, "--tasks", "T1"], [*FINISH_FAILED, "--tasks", "T001,"], [*FINISH_FAILED, "--tasks", ""],
    [*FINISH_FAILED, "--convergence", "converged"],
])
def test_usage_errors(drive_module, tmp_path, argv):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    before = tree_snapshot(root)
    result = drive(drive_module, root, *argv)
    assert result.code == 1
    data = result.json
    assert data["reason"] == "usage"
    assert result.err.decode("utf-8").strip() == data["error"]
    assert tree_snapshot(root) == before


@pytest.mark.parametrize("command", ["run", "watch", "cancel", "finalize", "brief", "batch-start", "batch-end",
                                     "_drive"])
def test_removed_commands_are_usage(drive_module, tmp_path, command):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    result = drive(drive_module, root, command)
    assert (result.code, result.json["reason"]) == (1, "usage")


STATUS_KEYS = ["speckit", "agents", "git", "branch", "own_dir", "locked", "open_step", "last_attempt", "dirty",
               "leftovers", "specs", "plan_inputs", "next"]


def test_output_is_one_utf8_json_object_with_lf_and_indent_two(drive_module, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    result = drive(drive_module, root, "status")
    assert result.code == 0, result.describe()
    text = result.out.decode("utf-8")
    assert text.endswith("}\n") and "\r" not in text
    assert text == json.dumps(json.loads(text), ensure_ascii=False, indent=2) + "\n"
    assert list(result.json) == STATUS_KEYS


def test_non_ascii_is_kept_as_is(drive_module, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {"plan": True, "tasks": (1, 0)}})
    write_state(root, blank_state(attempts=[attempt(reason="理由是設計工作。")]))
    out = drive(drive_module, root, "status").out.decode("utf-8")
    assert "\\u" not in out


def copy_skill_without_grill(tmp_path: Path) -> Path:
    skills = tmp_path / "skills-copy"
    shutil.copytree(SCRIPT.parent.parent, skills / "sdd-drive", ignore=shutil.ignore_patterns("__pycache__"))
    return skills / "sdd-drive" / "scripts" / "sdd_drive.py"


@pytest.mark.parametrize("argv", [["status"], START, FINISH, ["test", "--spec", "001-alpha"],
                                  ["keep-plan", "--spec", "001-alpha"], ["clear"]])
def test_missing_sdd_grill_is_dependency_for_every_command(tmp_path, argv):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    script = copy_skill_without_grill(tmp_path)
    done = drive_real(root, *argv, script=script)
    assert done.returncode == 3, done.stdout
    data = json.loads(done.stdout.decode("utf-8"))
    assert data["reason"] == "dependency"
    assert data["error"] in done.stderr.decode("utf-8")


def test_real_script_runs_through_uv(tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    done = drive_real(root, "status")
    assert done.returncode == 0, done.stderr
    data = json.loads(done.stdout.decode("utf-8"))
    assert data["next"]["action"] == "start"
    text = done.stdout.decode("utf-8")
    assert str(tmp_path) not in text and str(Path.home()) not in text


def test_no_output_holds_an_absolute_home_path(drive_module, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    outputs = [drive(drive_module, root, "status").text, start_step(drive_module, root, "001-alpha", "plan").text,
               (root / ".specify/sdd-drive/brief.md").read_text(encoding="utf-8")]
    outputs.append(finish_step(drive_module, root, *FAILED, status="failed").text)
    for text in outputs:
        assert os.environ["HOME"] not in text
        assert str(root) not in text


# ======================================================== own folder and atomic writes


def test_own_dir_none_ours_conflict(drive_module, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    assert status(drive_module, root)["own_dir"] == "none"
    write_state(root, blank_state())
    assert status(drive_module, root)["own_dir"] == "ours"
    (root / ".specify" / "sdd-drive" / "lock").write_bytes(b"")
    (root / ".specify" / "sdd-drive" / ".state.json.abc.tmp").write_bytes(b"{}")
    assert status(drive_module, root)["own_dir"] == "ours"
    for name in ("open-step.json", "brief.md", "cancel", "batches.json", "plan-handover.json",
                 ".open-step.json.a.tmp", ".brief.md.b.tmp", "..gitignore.def.tmp", ".cancel.ghi.tmp"):
        (root / ".specify" / "sdd-drive" / name).write_bytes(b"")
    assert status(drive_module, root)["own_dir"] == "ours"
    (root / ".specify" / "sdd-drive" / ".other.jkl.tmp").write_bytes(b"")
    assert drive(drive_module, root, "status").json["own_dir"] == "conflict"


@pytest.mark.parametrize("change", ["stranger", "gitignore", "folder"])
def test_own_dir_conflict(drive_module, tmp_path, change):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    write_state(root, blank_state())
    folder = root / ".specify" / "sdd-drive"
    if change == "stranger":
        (folder / "notes.txt").write_bytes(b"mine")
    elif change == "gitignore":
        (folder / ".gitignore").write_bytes(b"*\n")
    else:
        (folder / "sub").mkdir()
    before = tree_snapshot(root)
    result = drive(drive_module, root, "status")
    assert (result.code, result.json["reason"], result.json["own_dir"]) == (1, "conflict", "conflict")
    for argv in (["clear"], ["test", "--spec", "001-alpha"], ["keep-plan", "--spec", "001-alpha"], START, FINISH):
        result = drive(drive_module, root, *argv)
        assert (result.code, result.json["reason"]) == (1, "conflict"), argv
    assert tree_snapshot(root) == before


def test_own_dir_ignores_entries_that_vanish_while_it_is_read(drive_module, tmp_path, monkeypatch):
    """A command renames its temporary file over state.json and removes open-step.json while status lists the folder.

    Before the fix such an entry was seen as "not a regular file" and every reader stopped with conflict.
    """
    root = make_project(tmp_path, specs={"001-alpha": {}})
    write_state(root, blank_state())
    folder = root / ".specify" / "sdd-drive"
    real_iterdir = Path.iterdir

    def iterdir_with_ghosts(self):
        yield from real_iterdir(self)
        if self == folder:
            yield folder / ".state.json.gone.tmp"
            yield folder / "open-step.json"

    monkeypatch.setattr(Path, "iterdir", iterdir_with_ghosts)
    drive_module.load_grill()
    assert drive_module.own_dir_state(root) == "ours"
    assert status(drive_module, root)["own_dir"] == "ours"


def test_own_dir_stays_ours_while_state_is_rewritten(drive_module, tmp_path):
    """A writer thread replaces state.json over and over; no read may see conflict or an unreadable file."""
    import threading

    root = make_project(tmp_path, specs={"001-alpha": {}})
    drive_module.load_grill()
    state = drive_module.empty_state([])
    drive_module.save_state(root, state)
    stop = threading.Event()

    def writer():
        while not stop.is_set():
            drive_module.save_state(root, state)

    thread = threading.Thread(target=writer)
    thread.start()
    try:
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:
            assert drive_module.own_dir_state(root) == "ours"
            assert drive_module.load_state(root) is not None
    finally:
        stop.set()
        thread.join()


def test_state_reads_and_writes_wait_out_windows_sharing_violations(drive_module, tmp_path, monkeypatch):
    """Windows refuses to replace an open file and to open a file being replaced; both sides retry briefly."""
    root = make_project(tmp_path, specs={"001-alpha": {}})
    m = drive_module
    m.load_grill()
    m.save_state(root, m.empty_state([]))
    monkeypatch.setattr(m, "WINDOWS", True)
    failures = {"replace": 3, "read": 3}
    real_replace, real_read_bytes = os.replace, Path.read_bytes

    def busy_replace(src, dst):
        if failures["replace"]:
            failures["replace"] -= 1
            raise PermissionError(13, "Access is denied", str(dst))
        return real_replace(src, dst)

    def busy_read_bytes(self):
        if self.name == "state.json" and failures["read"]:
            failures["read"] -= 1
            raise PermissionError(13, "Permission denied", str(self))
        return real_read_bytes(self)

    monkeypatch.setattr(m.os, "replace", busy_replace)
    monkeypatch.setattr(Path, "read_bytes", busy_read_bytes)
    state = m.empty_state(["001-alpha"])
    m.save_state(root, state)
    assert m.load_state(root)["baseline"] == ["001-alpha"]
    assert failures == {"replace": 0, "read": 0}
    assert not [p.name for p in (root / ".specify" / "sdd-drive").iterdir() if p.name.endswith(".tmp")]


def test_permission_errors_are_not_retried_outside_windows(drive_module, tmp_path, monkeypatch):
    m = drive_module
    monkeypatch.setattr(m, "WINDOWS", False)
    seen = []

    def refuse():
        seen.append(1)
        raise PermissionError(13, "Permission denied")

    with pytest.raises(PermissionError):
        m.shared(refuse)
    assert seen == [1]
    monkeypatch.setattr(m, "WINDOWS", True)
    monkeypatch.setattr(m, "SHARING_SECONDS", 0.1)
    seen.clear()
    with pytest.raises(PermissionError):
        m.shared(refuse)
    assert len(seen) > 1


def test_state_write_replaces_through_a_temporary_file(drive_module, tmp_path, monkeypatch):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    write_state(root, blank_state())
    before = state_file(root).read_bytes()
    drive_module.load_grill()

    def broken(src, dst):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(drive_module.os, "replace", broken)
    result = drive(drive_module, root, "clear")
    assert (result.code, result.json["reason"]) == (1, "os-error")
    assert state_file(root).read_bytes() == before
    assert [p.name for p in state_file(root).parent.iterdir() if p.name.endswith(".tmp")] == []


def test_atomic_write_leaves_no_temporary_file(drive_module, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    drive(drive_module, root, "clear")
    assert [p.name for p in state_file(root).parent.iterdir() if p.name.endswith(".tmp")] == []


# ======================================================== lock


def test_held_lock_refuses_writers_but_not_status(drive_module, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {"plan": True, "tasks": (1, 1)}})
    write_state(root, blank_state(attempts=[attempt(1, phase="implement")]))
    with hold_lock(root):
        data = status(drive_module, root)
        assert data["locked"] is True and data["next"]["action"] == "test"
        before = snapshot_without_lock(root)
        assert LOCK_REL not in before and ".specify/sdd-drive/state.json" in before
        for argv in (START, FINISH, ["test", "--spec", "001-alpha"], ["keep-plan", "--spec", "001-alpha"], ["clear"]):
            result = drive(drive_module, root, *argv)
            assert (result.code, result.json["reason"]) == (1, "locked"), argv
        assert snapshot_without_lock(root) == before
        assert (root / LOCK_REL).is_file()
    assert status(drive_module, root)["locked"] is False


def test_windows_lock_reads_refuses_like_windows(tmp_path, monkeypatch):
    """The simulation itself: open succeeds, read fails, other files are untouched, tree_snapshot fails without
    exclude and succeeds with it."""
    root = tmp_path / "proj"
    write_tree(root, {LOCK_REL: "", "other.txt": "x"})
    with windows_lock_reads(monkeypatch, root):
        with open(root / LOCK_REL, "rb") as handle:
            handle.seek(0)
            assert isinstance(handle.fileno(), int)
            with pytest.raises(PermissionError):
                handle.read()
        with pytest.raises(PermissionError):
            (root / LOCK_REL).read_bytes()
        assert (root / "other.txt").read_bytes() == b"x"
        with pytest.raises(PermissionError):
            tree_snapshot(root)
        assert set(tree_snapshot(root, exclude=(LOCK_REL,))) == {".specify", ".specify/sdd-drive", "other.txt"}


def test_script_never_reads_the_lock_file_while_it_is_held(drive_module, tmp_path, monkeypatch):
    """On Windows a locked byte range cannot be read; the fingerprint, the tree hashes and status must skip it."""
    root = make_project(tmp_path, specs={"001-alpha": {"plan": True, "tasks": (1, 1)}})
    write_state(root, blank_state(attempts=[attempt(1, phase="implement")]))
    drive_module.load_grill()
    with hold_lock(root):
        assert (root / LOCK_REL).is_file()
        (root / "specs" / "001-alpha" / "dirty.txt").write_bytes(b"x")
        assert drive_module.worktree_fingerprint(root).startswith("sha256:")
        hashes = drive_module.tree_hashes(root, True)
        assert not any(k.startswith(".specify/sdd-drive") for k in hashes)
        assert drive_module.own_dir_state(root) == "ours"
        assert status(drive_module, root)["locked"] is True


class FakeMsvcrt:
    """msvcrt.locking on top of flock, so the Windows branch of Lock runs here; it also checks how it is called."""
    LK_UNLCK, LK_NBLCK = 0, 2

    def __init__(self):
        self.calls = []

    def locking(self, fd, mode, nbytes):
        import fcntl

        self.calls.append((mode, nbytes, os.lseek(fd, 0, os.SEEK_CUR)))
        assert nbytes == 1 and os.lseek(fd, 0, os.SEEK_CUR) == 0, "lock byte 0 of the file"
        if mode == self.LK_NBLCK:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise PermissionError(13, "Permission denied") from None
        elif mode == self.LK_UNLCK:
            fcntl.flock(fd, fcntl.LOCK_UN)
        else:
            raise AssertionError(f"unexpected mode {mode}")


def test_windows_lock_branch(drive_module, tmp_path, monkeypatch):
    """Elsewhere FakeMsvcrt stands in for msvcrt; on Windows the real one is used."""
    m = drive_module
    m.load_grill()
    root = make_project(tmp_path, specs={"001-alpha": {}})
    fake = FakeMsvcrt()
    if os.name != "nt":
        monkeypatch.setitem(sys.modules, "msvcrt", fake)
    monkeypatch.setattr(m, "WINDOWS", True)
    assert m.lock_held(root) is False and not (root / LOCK_REL).exists()  # the probe never creates the file
    first = m.Lock(root)
    assert first.try_acquire() is True
    assert m.lock_held(root) is True
    assert m.Lock(root).try_acquire() is False
    first.release()
    assert m.lock_held(root) is False
    second = m.Lock(root)
    assert second.acquire(1) is True
    second.release()
    if os.name != "nt":
        assert {mode for mode, _, _ in fake.calls} == {fake.LK_NBLCK, fake.LK_UNLCK}


def test_lock_is_released_when_the_holder_is_killed(drive_module, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    with hold_lock(root) as holder:
        assert status(drive_module, root)["locked"] is True
        holder.kill()
        holder.wait(timeout=30)
        assert status(drive_module, root)["locked"] is False


def test_status_does_not_create_the_lock(drive_module, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    before = tree_snapshot(root)
    status(drive_module, root)
    assert tree_snapshot(root) == before


# ======================================================== git and protected files


@pytest.fixture
def m(drive_module):
    drive_module.load_grill()
    return drive_module


def test_git_and_non_git_projects(m, tmp_path):
    assert m.is_git(make_project(tmp_path, "a")) is True
    plain = make_project(tmp_path, "b", git=False, specs={"001-alpha": {}})
    assert m.is_git(plain) is False
    data = status(m, plain)
    assert data["git"] is False and data["dirty"] == [] and data["branch"] is None and data["next"]["branch"] is None


def test_dirty_paths_exclude_feature_json_our_folder_and_ignored(m, tmp_path):
    root = make_project(tmp_path)
    write_tree(root, {".gitignore": "build/\n"})
    commit_all(root)
    write_tree(root, {".specify/feature.json": "{}", ".specify/sdd-drive/.gitignore": OWN_GITIGNORE.decode(),
                      "build/out.bin": "x", "new dir/untracked.txt": "u", "README.md": "changed"})
    assert m.dirty_paths(root) == ["README.md", "new dir/untracked.txt"]


def test_dirty_secret_paths_are_hidden_in_status(m, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    commit_all(root)
    write_tree(root, {f"notes-{SECRET_VALUE}.txt": "x"})
    data = status(m, root)
    assert data["dirty"] == ["(not shown)"]


def test_worktree_fingerprint(m, tmp_path):
    root = make_project(tmp_path)
    clean = m.worktree_fingerprint(root)
    assert clean.startswith("sha256:") and len(clean) == 71
    write_tree(root, {"a.txt": "one\n"})
    first = m.worktree_fingerprint(root)
    assert first != clean and first == m.worktree_fingerprint(root)
    write_tree(root, {"a.txt": "two\n"})
    assert m.worktree_fingerprint(root) != first
    write_tree(root, {"a.txt": "one\r\n"})
    crlf = m.worktree_fingerprint(root)
    assert crlf == m.worktree_fingerprint(root)
    assert m.worktree_fingerprint(make_project(tmp_path, "plain", git=False)) is None


def test_remote_refs_snapshot_changes_on_push(m, tmp_path):
    root = make_project(tmp_path)
    bare_remote(tmp_path, root)
    before = m.remote_refs(root)
    assert before == {f"refs/remotes/origin/{branch_of(root)}": head_of(root)}
    write_tree(root, {"x.txt": "x"})
    commit_all(root)
    git_run(root, "push", "--quiet", "origin", "HEAD")
    assert m.remote_refs(root) != before


def branch_of(root):
    return git_run(root, "rev-parse", "--abbrev-ref", "HEAD").strip()


def test_branch_create_stay_switch_and_diverged(m, tmp_path):
    root = make_project(tmp_path)
    start = branch_of(root)
    m.prepare_branch(root, "001-alpha")
    assert branch_of(root) == "001-alpha"
    m.prepare_branch(root, "001-alpha")
    assert branch_of(root) == "001-alpha"
    write_tree(root, {"a.txt": "a"})
    commit_all(root)
    m.prepare_branch(root, "002-beta")  # created from the current HEAD: stacked on 001
    assert branch_of(root) == "002-beta"
    assert git_run(root, "merge-base", "--is-ancestor", "001-alpha", "002-beta") == ""
    git_run(root, "switch", "--quiet", "-c", "003-gamma", start)
    git_run(root, "switch", "--quiet", "001-alpha")
    # 003-gamma is at the start commit, HEAD (001-alpha) is not its ancestor: diverged.
    head_before = head_of(root)
    with pytest.raises(m.Failure) as error:
        m.prepare_branch(root, "003-gamma")
    assert error.value.reason == "branch-diverged"
    assert branch_of(root) == "001-alpha" and head_of(root) == head_before
    git_run(root, "switch", "--quiet", start)
    m.prepare_branch(root, "001-alpha")  # start is an ancestor of 001-alpha
    assert branch_of(root) == "001-alpha"
    assert start != "001-alpha"


@pytest.mark.parametrize("existing,expected", [
    (None, {"feature_directory": "specs/001-alpha"}),
    ('{"feature_directory": "specs/000-old", "other": 1}', {"feature_directory": "specs/001-alpha", "other": 1}),
    ("[1, 2]", {"feature_directory": "specs/001-alpha"}),
    ("not json", {"feature_directory": "specs/001-alpha"}),
])
def test_feature_json_keeps_other_keys(m, tmp_path, existing, expected):
    root = make_project(tmp_path)
    if existing is not None:
        write_tree(root, {".specify/feature.json": existing})
    m.set_feature_directory(root, "001-alpha")
    assert json.loads((root / ".specify/feature.json").read_text(encoding="utf-8")) == expected


@pytest.mark.parametrize("rel", [".specify/memory/constitution.md", "specs/001-alpha/spec.md",
                                 ".specify/templates/plan-template.md", ".specify/scripts/bash/common.sh",
                                 ".specify/integrations/x.json", ".specify/workflows/w/workflow.yml",
                                 ".specify/integration.json", ".specify/init-options.json",
                                 ".claude/skills/speckit-plan/SKILL.md", ".claude/skills/speckit-new/extra.md",
                                 ".agents/skills/speckit-plan/SKILL.md", ".agents/skills/speckit-new/extra.md"])
def test_protected_files_changes_are_listed(m, tmp_path, rel):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    before = m.protected_hashes(root)
    write_tree(root, {rel: "changed\n"})
    assert m.changed_keys(before, m.protected_hashes(root)) == [rel]


def test_unprotected_files_are_not_listed(m, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {"plan": True}})
    before = m.protected_hashes(root)
    write_tree(root, {"specs/001-alpha/plan.md": "x", ".claude/skills/other/SKILL.md": "x", "src/a.py": "x",
                      ".specify/scripts/__pycache__/a.pyc": "x", ".agents/skills/speckit-plan/x/__pycache__/b.pyc": "x"})
    assert m.changed_keys(before, m.protected_hashes(root)) == []


# ======================================================== spec state


def test_only_numbered_spec_folders_in_number_order(m, tmp_path):
    root = make_project(tmp_path, specs={"010-ten": {}, "002-two": {}, "20261121-101010-stamp": {}})
    write_tree(root, {"specs/notes/spec.md": "x", "specs/005-empty/readme.md": "x"})
    assert m.spec_dirs(root) == ["002-two", "010-ten", "20261121-101010-stamp"]


def test_plan_not_generated_cases(m, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {}})
    assert m.plan_generated(root, "001-alpha") is False
    template = (root / ".specify/templates/plan-template.md").read_text(encoding="utf-8")
    write_tree(root, {"specs/001-alpha/plan.md": template})
    assert m.plan_generated(root, "001-alpha") is False
    write_tree(root, {"specs/001-alpha/plan.md": template.replace("\n", "\r\n")})
    assert m.plan_generated(root, "001-alpha") is False
    write_tree(root, {"specs/001-alpha/plan.md": "# Implementation Plan: [FEATURE]\n\nfilled a bit\n"})
    assert m.plan_generated(root, "001-alpha") is False
    write_tree(root, {"specs/001-alpha/plan.md": plan_text("001-alpha")})
    assert m.plan_generated(root, "001-alpha") is True


def test_tasks_not_generated_cases(m, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {"plan": True}})
    assert m.tasks_generated(root, "001-alpha") is False
    template = (root / ".specify/templates/tasks-template.md").read_text(encoding="utf-8")
    write_tree(root, {"specs/001-alpha/tasks.md": template})
    assert m.tasks_generated(root, "001-alpha") is False
    write_tree(root, {"specs/001-alpha/tasks.md": "# Tasks: [FEATURE NAME]\n\n- [ ] T001 x\n"})
    assert m.tasks_generated(root, "001-alpha") is False
    write_tree(root, {"specs/001-alpha/tasks.md": "# Tasks: alpha\n\nNo task lines yet.\n"})
    assert m.tasks_generated(root, "001-alpha") is False
    write_tree(root, {"specs/001-alpha/tasks.md": tasks_text("001-alpha", 2)})
    assert m.tasks_generated(root, "001-alpha") is True


def test_task_line_format(m, tmp_path):
    text = "\n".join(["- [ ] T001 a", "- [x] T002 b", "  - [X] T0003 c", "- [ ] T01 too short", "* [ ] T004 star",
                      "- [ ]T005 no space", "- [x] T006"]) + "\n"
    assert m.task_entries(text) == [("T001", False), ("T002", True), ("T0003", True), ("T006", True)]


@pytest.mark.parametrize("specs,expected", [
    ({}, ("not-started", "plan", 0, 0)),
    ({"plan": True}, ("planned", "tasks", 0, 0)),
    ({"plan": True, "tasks": (3, 0)}, ("tasked", "implement", 3, 3)),
    ({"plan": True, "tasks": (3, 1)}, ("implementing", "implement", 3, 2)),
])
def test_states_before_all_tasks_are_checked(m, tmp_path, specs, expected):
    root = make_project(tmp_path, specs={"001-alpha": specs})
    row = status(m, root)["specs"][0]
    assert (row["state"], row["next_phase"], row["tasks_total"], row["tasks_open"]) == expected
    assert list(row) == ["spec", "state", "next_phase", "baseline", "tasks_total", "tasks_open", "failures"]


@pytest.mark.parametrize("line,expected", [
    ("**Testing**: `uv run --with pytest pytest` and more `x`", ("uv run --with pytest pytest", None)),
    ("**Testing**: pytest", (None, "missing")),
    ("**Testing**: ``", (None, "placeholder")),
    ("**Testing**: `  `", (None, "placeholder")),
    ("**Testing**: `N/A`", (None, "placeholder")),
    ("**Testing**: `None`", (None, "placeholder")),
    ("**Testing**: `tbd`", (None, "placeholder")),
    ("**Testing**: `pytest --password=hunter2`", (None, "secret")),
    ("No testing line", (None, "missing")),
])
def test_test_command_extraction(m, tmp_path, line, expected):
    root = make_project(tmp_path, specs={"001-alpha": {"plan": f"# Plan: alpha\n\n{line}\n"}})
    assert m.test_command(root, "001-alpha") == expected


def test_tasks_hash_format_and_newline_normalisation(m, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {"plan": True, "tasks": (2, 0)}})
    value = m.tasks_hash(root, "001-alpha")
    assert value.startswith("sha256:") and len(value) == 71
    path = root / "specs/001-alpha/tasks.md"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert m.tasks_hash(root, "001-alpha") == value


def test_state_is_recomputed_from_the_files_every_time(m, tmp_path):
    root = make_project(tmp_path, specs={"001-alpha": {"plan": True, "tasks": (2, 0)}})
    assert status(m, root)["specs"][0]["state"] == "tasked"
    add_spec(root, "001-alpha", plan=True, tasks=(2, 1))
    assert status(m, root)["specs"][0]["state"] == "implementing"
