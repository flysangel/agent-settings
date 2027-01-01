"""The bot content under orca/project-supervisor/. No test runs uv, git or gh, or needs the network."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import pytest

from conftest import REPO_ROOT, git_run, snapshot, write_tree

CHECK_PY = REPO_ROOT / "orca" / "project-supervisor" / "skills" / "sdd-watch" / "scripts" / "check.py"

WAKE = 0
QUIET = 1


def ago(minutes: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def idle(**changes) -> dict:
    """What `sdd_drive.py status` prints between two steps (the fields check.py can use)."""
    return {
        "branch": "001-登入", "locked": False, "holder": None, "open_step": None,
        "last_attempt": {"id": 1, "spec": "001-登入", "phase": "plan", "ended_at": "2020-01-01T00:00:00Z"},
        "dirty": [], "next": {"action": "start", "spec": "001-登入", "phase": "tasks"}, **changes,
    }


def step(started_at: str) -> dict:
    return idle(open_step={"id": 2, "spec": "001-登入", "phase": "tasks", "started_at": started_at})


def locked_by_tests(started_at: str) -> dict:
    return idle(locked=True, holder={"agent": "claude", "spec": "001-登入", "started_at": started_at})


def pr(**changes) -> dict:
    return {"number": 7, "mergeable": "MERGEABLE", "reviewDecision": "",
            "statusCheckRollup": [{"conclusion": "SUCCESS"}], **changes}


class Watch:
    """check.py with a temporary state file and a fake subprocess.run."""

    def __init__(self, tmp_path, monkeypatch, capsys):
        spec = importlib.util.spec_from_file_location("sdd_watch_check", CHECK_PY)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.state_file = tmp_path / "bot" / "state.json"
        self.state_file.parent.mkdir()
        self.capsys = capsys
        self.project = self.make_project(tmp_path / "專案 a")
        self.other = self.make_project(tmp_path / "專案 b")
        self.status: object = idle()  # an object to print as JSON, a str to print as it is, or an exception
        self.prs: object = []
        self.gh_exit = 0
        self.head = "a" * 40
        self.calls: list[tuple[tuple, dict]] = []
        monkeypatch.setattr(self.module, "STATE_FILE", self.state_file)
        monkeypatch.setattr(subprocess, "run", self.fake_run)

    @staticmethod
    def make_project(path):
        write_tree(path, {"specs/001-登入/spec.md": "# 登入\n", ".git/HEAD": "ref: refs/heads/main\n"})
        return path

    def fake_run(self, cmd, **kwargs):
        self.calls.append((tuple(cmd), kwargs))
        answer, code = {"uv": (self.status, 0), "git": (self.head + "\n", 0), "gh": (self.prs, self.gh_exit)}[cmd[0]]
        if isinstance(answer, Exception):
            raise answer
        text = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
        return subprocess.CompletedProcess(cmd, code, stdout=text, stderr="")

    def check(self, project=None) -> int:
        code = self.module.main([str(project or self.project)])
        assert self.capsys.readouterr().out.startswith("wake" if code == WAKE else "quiet")
        return code

    def state(self) -> dict:
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def record(self, project=None) -> dict:
        return self.state()[str((project or self.project).resolve())]

    def age_last_wake(self, hours: float) -> None:
        state = self.state()
        for entry in state.values():
            entry["woken_at"] -= hours * 3600
        self.state_file.write_text(json.dumps(state), encoding="utf-8")


@pytest.fixture
def watch(tmp_path, monkeypatch, capsys):
    return Watch(tmp_path, monkeypatch, capsys)


# ---------------------------------------------------------------- when to wake


def test_a_change_wakes_on_the_second_look_and_is_repeated_after_six_hours(watch):
    assert [watch.check() for _ in range(3)] == [QUIET, WAKE, QUIET]
    watch.age_last_wake(5)
    assert watch.check() == QUIET
    watch.age_last_wake(2)
    assert [watch.check(), watch.check()] == [WAKE, QUIET]


@pytest.mark.parametrize("make", [step, locked_by_tests])
def test_a_running_step_does_not_wake(watch, make):
    for minutes in (0, 10, 29):
        watch.status = make(ago(minutes))
        assert watch.check() == QUIET
    assert watch.record() == {"seen": None}


@pytest.mark.parametrize("make", [step, locked_by_tests])
def test_a_stalled_step_wakes_exactly_once(watch, make):
    watch.status = make(ago(31))
    assert [watch.check() for _ in range(3)] == [WAKE, QUIET, QUIET]
    watch.age_last_wake(100)  # no reminder, unlike the other reasons to wake
    assert watch.check() == QUIET
    watch.status = make(ago(45))  # another step
    assert [watch.check(), watch.check()] == [WAKE, QUIET]


def test_a_lock_without_a_known_start_does_not_wake(watch):
    for status in (idle(locked=True), step("not a time"), step("2020-01-01T00:00:00")):
        watch.status = status
        assert [watch.check(), watch.check()] == [QUIET, QUIET]


@pytest.mark.parametrize("status", ["", "not json", "[]", OSError("no uv"), subprocess.TimeoutExpired("uv", 45)])
def test_an_unreadable_status_wakes_on_the_second_look(watch, status):
    watch.status = status
    assert [watch.check() for _ in range(3)] == [QUIET, WAKE, QUIET]


# ---------------------------------------------------------------- pull requests


def test_the_end_of_ci_is_a_change(watch):
    watch.prs = [pr(statusCheckRollup=[{"conclusion": "", "status": "IN_PROGRESS"}, {"state": "SUCCESS"}])]
    assert [watch.check() for _ in range(3)] == [QUIET, WAKE, QUIET]
    watch.prs = [pr()]
    assert [watch.check() for _ in range(3)] == [QUIET, WAKE, QUIET]


@pytest.mark.parametrize("prs, gh_exit", [
    (FileNotFoundError("gh"), 0), (subprocess.TimeoutExpired("gh", 45), 0), ("", 1), ("", 0), ("not json", 0),
    ("null", 0), ("[1]", 0), ("[{}]", 0), ([pr(statusCheckRollup=[None])], 0),
])
def test_unusable_gh_counts_as_unknown_pull_requests(watch, prs, gh_exit):
    watch.prs, watch.gh_exit = prs, gh_exit
    assert [watch.check() for _ in range(3)] == [QUIET, WAKE, QUIET]
    assert json.loads(watch.record()["woken"])[-1] is None


# ---------------------------------------------------------------- state.json


def test_two_projects_do_not_affect_each_other(watch):
    assert [watch.check(), watch.check()] == [QUIET, WAKE]
    first = watch.record()
    assert [watch.check(watch.other), watch.check(watch.other)] == [QUIET, WAKE]
    assert watch.record() == first
    assert set(watch.state()) == {str(watch.project.resolve()), str(watch.other.resolve())}
    assert [watch.check(), watch.check(watch.other)] == [QUIET, QUIET]


@pytest.mark.parametrize("content", [
    b'{"seen": "x", "woken": "x", "woken_at": 1}', b"{", b"", b"[]", b"null", b'"\xff\xfe"',
], ids=["old-format", "broken", "empty", "list", "null", "not-utf-8"])
def test_an_old_or_damaged_state_counts_as_no_record(watch, content):
    watch.state_file.write_bytes(content)
    assert [watch.check() for _ in range(3)] == [QUIET, WAKE, QUIET]
    assert set(watch.state()) == {str(watch.project.resolve())}


@pytest.mark.parametrize("entry", ["text", None, {"seen": 1}, {"woken": []}, {"woken_at": "1"}, {"woken_at": True}])
def test_an_entry_with_wrong_types_counts_as_no_record_and_keeps_the_others(watch, entry):
    good = {"seen": "x", "woken": "x", "woken_at": 1}
    watch.state_file.write_text(
        json.dumps({str(watch.project.resolve()): entry, str(watch.other.resolve()): good}), encoding="utf-8")
    assert [watch.check(), watch.check()] == [QUIET, WAKE]
    assert watch.record(watch.other) == good


def test_no_temporary_file_is_left(watch, monkeypatch):
    watch.check()
    before = snapshot(watch.state_file.parent)
    assert set(before) == {"state.json"}

    def refuse(*args):
        raise PermissionError("in use")

    monkeypatch.setattr(watch.module.os, "replace", refuse)
    with pytest.raises(PermissionError):
        watch.check()
    assert snapshot(watch.state_file.parent) == before


# ---------------------------------------------------------------- the project and the command line


def test_the_project_is_only_read(watch):
    before = snapshot(watch.project, with_mtime=True)
    for status in (idle(), step(ago(1)), step(ago(31)), "not json"):
        watch.status = status
        watch.check()
        watch.check()
    assert snapshot(watch.project, with_mtime=True) == before
    for cmd, kwargs in watch.calls:
        assert cmd[:2] == ("uv", "run") and cmd[2].endswith("sdd_drive.py") and cmd[3:] == ("status",) \
            or cmd == ("git", "rev-parse", "HEAD") or cmd[:3] == ("gh", "pr", "list")
        assert kwargs["cwd"] == watch.project.resolve()
        assert kwargs["env"]["GIT_OPTIONAL_LOCKS"] == "0"
        assert (kwargs["encoding"], kwargs["errors"]) == ("utf-8", "replace")


def test_the_output_is_ascii(watch):
    watch.status = step(ago(31))
    assert watch.module.main([str(watch.project)]) == WAKE
    out = watch.capsys.readouterr().out
    assert out.startswith("wake") and "stalled:001-" in out and out.isascii()


@pytest.mark.parametrize("args", [[], [""]])
def test_without_a_project_it_prints_the_usage_and_does_not_wake(watch, args):
    assert watch.module.main(args) == QUIET
    captured = watch.capsys.readouterr()
    assert captured.out == "" and captured.err.startswith("usage:")
    assert watch.calls == [] and not watch.state_file.exists()


def test_plain_python_can_run_it():
    done = subprocess.run([sys.executable, str(CHECK_PY)], capture_output=True, timeout=60)
    assert done.returncode == QUIET
    assert done.stderr.startswith(b"usage:")


def test_the_state_file_is_ignored_by_git():
    lines = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "orca/project-supervisor/skills/sdd-watch/state.json" in lines


# ---------------------------------------------------------------- the content of the repo

BOT = REPO_ROOT / "orca" / "project-supervisor"
SKILL = BOT / "skills" / "sdd-watch"
CONTENT = git_run(REPO_ROOT, "ls-files", "-z", "--", "orca").split("\0")[:-1]

PRIVATE = {
    "e-mail": re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"),
    "machine path": re.compile(r"/(home|Users|root|mnt|media)/\w|\b[A-Za-z]:[\\/]\w"),
    "conversation ID": re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-|\b[0-9a-f]{24,}\b|\bsession_\w{8,}", re.IGNORECASE),
    "date": re.compile(r"\b20\d\d[-/.年]\s?\d{1,2}\b"),
}


def test_the_bot_has_exactly_the_managed_files():
    names = ["README.md", "project-supervisor/SOUL.md"]
    names += [f"project-supervisor/skills/sdd-watch/{name}" for name in ("README.md", "SKILL.md", "scripts/check.py")]
    assert sorted(CONTENT) == [f"orca/{name}" for name in names]


@pytest.mark.parametrize("rel", CONTENT)
def test_the_content_has_nothing_private(rel, sdd_grill):
    text = (REPO_ROOT / rel).read_text(encoding="utf-8")
    for number, line in enumerate(text.splitlines(), 1):
        assert not sdd_grill.looks_like_secret(line), f"{rel}:{number} looks like a secret"
        for kind, pattern in PRIVATE.items():
            assert not pattern.search(line), f"{rel}:{number} has a {kind}"


@pytest.mark.parametrize("kind, text", [
    ("e-mail", "寫信到 someone@example.invalid"),
    ("machine path", "在 /home/someone/wk"),
    ("machine path", r"在 C:\Users\someone"),
    ("conversation ID", "對話 3b36002d-38eb-4eac-adac-d63ff7e10b89"),
    ("date", "管理者 2020-01-01 同意"),
])
def test_the_private_patterns_find_what_they_are_for(kind, text):
    assert PRIVATE[kind].search(text)


def test_the_rules_are_the_baseline_with_the_agreed_changes():
    soul = (BOT / "SOUL.md").read_text(encoding="utf-8")
    contract = REPO_ROOT / "specs" / "021-orca-bot-deploy" / "contracts" / "soul-baseline.md"
    baseline = contract.read_text(encoding="utf-8").split("<!-- baseline:start -->")[1].split("<!-- baseline:end -->")[0]
    assert soul.startswith("# Project Supervisor\n")
    assert "project 監督者" not in soul
    assert "skills/sdd-watch/SKILL.md" in soul
    # Everything else is word for word the baseline: title, purpose, heading, take-over line and first item.
    changed = {line for line in baseline.splitlines() if line.strip()} - set(soul.splitlines())
    assert len(changed) == 6  # the separator and the second title count as two
    headings = [line for line in soul.splitlines() if line.startswith("#")]
    assert [line for line in headings if line.startswith("# ")] == ["# Project Supervisor"]
    assert not any("never" in line.lower() for line in headings)
    assert "未經允許" not in soul


def test_the_skill_is_english_and_has_a_chinese_readme():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert text.isascii()
    _, head, body = text.split("---\n", 2)
    fields = dict(line.split(": ", 1) for line in head.splitlines())
    assert fields["name"] == "sdd-watch"
    assert fields["description"].strip()
    assert "30 minutes" in body and "SOUL.md" in body
    readme = (SKILL / "README.md").read_text(encoding="utf-8")
    assert re.search(r"[\u4e00-\u9fff]{4}", readme)


def test_check_py_declares_no_dependencies():
    assert "# dependencies = []\n" in CHECK_PY.read_text(encoding="utf-8")
