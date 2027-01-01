"""Unit tests for how claude/skills/sdd-drive/scripts/sdd_drive.py treats specs/<name>/checklists/ (spec 015).

The contract is specs/015-document-checks/contracts/ (cli.md, skill.md "work brief") and data-model.md. The fake
projects, the fake claude and the isolation of HOME and git come from test_sdd_drive.py.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import tree_snapshot, write_tree
from test_sdd_drive import (  # noqa: F401  (drive_env and drive_module are fixtures)
    attempt, blank_state, branch_of, calls, commit_all, drive, drive_env, drive_module, head_of,
    hash_of, limit_scenario, make_project, run_phase, scenarios, state_file, status, test_record, write_state,
)

SPEC = "001-alpha"
OTHER = "002-beta"
UX = f"specs/{SPEC}/checklists/ux.md"
QUALITY = f"specs/{SPEC}/checklists/requirements.md"
IMPLEMENT = {"plan": True, "tasks": (2, 0)}


@pytest.fixture
def m(drive_module):  # noqa: F811
    drive_module.load_grill()
    return drive_module


def items(total: int, open_: int) -> str:
    return "# Checklist\n\n" + "".join(f"- [{' ' if i < open_ else 'x'}] CHK{i:03d} item\n" for i in range(total))


def project(tmp_path: Path, files: dict | None = None, git: bool = True, **options) -> Path:
    root = make_project(tmp_path, git=git, specs={SPEC: options or IMPLEMENT, OTHER: {}})
    write_tree(root, files or {})
    if git:
        commit_all(root)
    return root


def without_own(root: Path) -> dict:
    return {k: v for k, v in tree_snapshot(root).items() if not k.startswith(".specify/sdd-drive")}


# ======================================================== T006 status


def test_status_lists_every_unfinished_checklist_by_path(m, tmp_path):
    root = project(tmp_path, {
        UX: items(5, 2), QUALITY: items(4, 1), f"specs/{SPEC}/checklists/api.md": items(3, 0),
        f"specs/{SPEC}/checklists/deep/more.md": "  - [ ] nested\r\n- [X] done\r\n",
        f"specs/{SPEC}/checklists/notes.txt": items(1, 1), f"specs/{OTHER}/checklists/ux.md": items(1, 1)})
    data = status(m, root)
    assert (data["next"]["action"], data["next"]["phase"], data["next"]["failures"]) == ("run", "implement", {})
    assert data["next"]["checklists"] == [
        {"path": f"specs/{SPEC}/checklists/deep/more.md", "total": 2, "open": 1},
        {"path": QUALITY, "total": 4, "open": 1},
        {"path": UX, "total": 5, "open": 2}]


@pytest.mark.parametrize("files", [{}, {UX: items(3, 0)}, {UX: "# no items\n"}])
def test_status_is_empty_when_nothing_is_open(m, tmp_path, files):
    assert status(m, project(tmp_path, files))["next"]["checklists"] == []


@pytest.mark.parametrize("options,phase", [({"plan": False}, "plan"), ({"plan": True}, "tasks"),
                                           ({"plan": True, "tasks": (1, 1)}, "test")])
def test_status_is_null_in_other_phases(m, tmp_path, options, phase):
    nxt = status(m, project(tmp_path, {UX: items(1, 1)}, **options))["next"]
    assert (nxt["phase"], nxt["checklists"]) == (phase, None)


def test_status_when_resuming_and_when_an_attempt_must_be_finalized(m, tmp_path):
    root = project(tmp_path, {UX: items(1, 1)})
    write_state(root, blank_state(attempts=[attempt(1, phase="implement", outcome="interrupted")]))
    nxt = status(m, root)["next"]
    assert (nxt["action"], nxt["checklists"]) == ("resume", [{"path": UX, "total": 1, "open": 1}])
    write_state(root, blank_state(attempts=[attempt(1, phase="implement", outcome=None)]))
    nxt = status(m, root)["next"]
    assert (nxt["action"], nxt["checklists"]) == ("finalize", None)


def test_an_unreadable_checklist_counts_as_unfinished(m, tmp_path):
    root = project(tmp_path)
    path = root / UX
    path.parent.mkdir()
    path.write_bytes(b"- [x] \xff\xfe\n")
    assert status(m, root)["next"]["checklists"] == [{"path": UX, "total": None, "open": None}]


def test_a_path_that_looks_like_a_secret_is_not_shown(m, tmp_path):
    name = "sk-" + "a" * 24
    root = project(tmp_path, {f"specs/{SPEC}/checklists/{name}.md": items(1, 1)})
    result = drive(m, root, "status")
    assert name not in result.text
    assert result.json["next"]["checklists"] == [{"path": m.SECRET_PATH, "total": 1, "open": 1}]


# ======================================================== T006 run


@pytest.mark.parametrize("git", [True, False])
def test_run_refuses_and_changes_nothing(m, tmp_path, git):
    root = project(tmp_path, {UX: items(3, 2)}, git=git)
    before = without_own(root)
    where = (branch_of(root), head_of(root)) if git else None
    result = run_phase(m, root, SPEC, "implement")
    assert (result.code, result.json["reason"], result.json["spec"]) == (1, "checklists-open", SPEC)
    assert result.json["checklists"] == [{"path": UX, "total": 3, "open": 2}]
    assert without_own(root) == before and not state_file(root).exists() and calls(tmp_path) == []
    if git:
        assert (branch_of(root), head_of(root)) == where
    data = status(m, root)
    assert data["next"]["failures"] == {} and data["last_attempt"] is None


def test_refusing_does_not_add_a_failure(m, tmp_path):
    root = project(tmp_path, {UX: items(1, 1)})
    write_state(root, blank_state(attempts=[attempt(1, phase="implement", outcome="failed", report={
        "status": "failed", "summary": "s", "failure": {"kind": "other", "step": "a", "reason": "b"}})]))
    before = state_file(root).read_bytes()
    assert run_phase(m, root, SPEC, "implement").json["reason"] == "checklists-open"
    assert state_file(root).read_bytes() == before
    assert status(m, root)["next"]["failures"] == {"implement": 1}


def test_run_with_the_flag_starts_and_the_next_run_stops_again(m, tmp_path, monkeypatch):
    root = project(tmp_path, {UX: items(1, 1)})
    scenarios(monkeypatch, {"do": [], "no_result": True})
    first = run_phase(m, root, SPEC, "implement", "sonnet", "Work.", "--ignore-checklists")
    assert first.watched["attempts"][0]["outcome"] == "interrupted" and len(calls(tmp_path)) == 1
    again = run_phase(m, root, SPEC, "implement", "sonnet", "Work.", "--resume")
    assert (again.code, again.json["reason"]) == (1, "checklists-open") and len(calls(tmp_path)) == 1
    scenarios(monkeypatch, {})
    resumed = run_phase(m, root, SPEC, "implement", "sonnet", "Work.", "--resume", "--ignore-checklists")
    assert resumed.watched["attempts"][-1]["outcome"] == "succeeded", resumed.describe()


def test_run_starts_once_everything_is_checked(m, tmp_path):
    root = project(tmp_path, {UX: items(2, 1)})
    assert run_phase(m, root, SPEC, "implement").json["reason"] == "checklists-open"
    write_tree(root, {UX: items(2, 0)})
    commit_all(root)
    assert run_phase(m, root, SPEC, "implement").watched["attempts"][0]["outcome"] == "succeeded"


def test_the_flag_does_nothing_in_another_phase(m, tmp_path):
    root = project(tmp_path, {UX: items(1, 1)}, plan=True)
    result = run_phase(m, root, SPEC, "tasks", "sonnet", "Work.", "--ignore-checklists")
    assert result.watched["attempts"][0]["outcome"] == "succeeded"


def test_the_flag_belongs_to_run_only_and_once(m, tmp_path):
    root = project(tmp_path)
    assert drive(m, root, "status", "--ignore-checklists").json["reason"] == "usage"
    twice = run_phase(m, root, SPEC, "implement", "sonnet", "r", "--ignore-checklists", "--ignore-checklists")
    assert twice.json["reason"] == "usage" and "--ignore-checklists" in twice.json["error"]


def test_the_checks_before_the_checklists_come_first(m, tmp_path):
    root = project(tmp_path, {UX: items(1, 1)})
    assert run_phase(m, root, SPEC, "implement", "sonnet", "r", "--resume").json["reason"] == "not-next"
    write_tree(root, {"mine.txt": "x"})
    assert run_phase(m, root, SPEC, "implement").json["reason"] == "dirty"
    write_state(root, blank_state(attempts=[attempt(1, phase="implement", outcome=None)]))
    assert run_phase(m, root, SPEC, "implement").json["reason"] == "pending-finalize"


def test_the_checklists_come_before_the_branch(m, tmp_path, monkeypatch):
    root = project(tmp_path, {UX: items(1, 1)})
    monkeypatch.setattr(m, "prepare_branch", lambda *args: pytest.fail("the branch was prepared"))
    assert run_phase(m, root, SPEC, "implement").json["reason"] == "checklists-open"


# ======================================================== T007 protected files


@pytest.mark.parametrize("phase,change", [("plan", "change"), ("tasks", "add"), ("implement", "change"),
                                          ("implement", "delete"), ("check", "change")])
@pytest.mark.parametrize("spec,name", [(SPEC, "ux.md"), (OTHER, "deep/notes.txt")])
def test_changing_a_checklist_is_protected_changed(m, tmp_path, monkeypatch, phase, change, spec, name):
    options = {"plan": {"plan": False}, "tasks": {"plan": True}, "implement": {"plan": True, "tasks": (1, 0)},
               "check": {"plan": True, "tasks": (1, 1)}}[phase]
    rel = f"specs/{spec}/checklists/{name}"
    root = project(tmp_path, {} if change == "add" else {rel: items(2, 0)}, **options)
    if phase == "check":
        write_state(root, blank_state(attempts=[attempt(1, phase="implement")],
                                      tests=[test_record(SPEC, hash_of(m, root, SPEC), head=head_of(root))]))
    scenarios(monkeypatch, {"delete": [rel]} if change == "delete" else {"files": {rel: items(3, 0)}})
    view = run_phase(m, root, SPEC, phase).watched["attempts"][-1]
    assert (view["outcome"], view["detail"]["code"], view["detail"]["paths"]) == (
        "verify-failed", "protected-changed", [rel])


def test_a_file_that_cannot_be_read_does_not_stop_the_protection(m, tmp_path, monkeypatch):
    root = project(tmp_path, {UX: items(1, 1), QUALITY: items(1, 0)})
    real = m.file_sha

    def refuse(path):
        if path.name == "ux.md":
            raise PermissionError(13, "Permission denied")
        return real(path)

    monkeypatch.setattr(m, "file_sha", refuse)
    before = m.protected_hashes(root)
    assert before[UX] == "unreadable" and before[QUALITY].startswith("sha256:")
    assert m.changed_keys(before, m.protected_hashes(root)) == []


# ======================================================== T007 work brief


@pytest.mark.parametrize("git", [True, False])
@pytest.mark.parametrize("phase", ["plan", "tasks", "implement", "check"])
def test_brief_protects_the_checklists_and_explains_the_decision(m, tmp_path, git, phase):
    root = project(tmp_path, git=git)
    for resume in (False, True):
        text = " ".join(m.brief_text(root, SPEC, phase, resume=resume).split())
        assert "MUST NOT create, modify or delete anything in the checklists/ folder of any spec" in text
        assert "or check off its items" in text
        for words in ("sdd-drive checked the checklists of this spec before it started", f"specs/{SPEC}/checklists/",
                      "the maintainer has already decided to continue", "answered with yes",
                      "do not report it as a failure"):
            assert (words in text) is (phase == "implement"), words


# ======================================================== T007 automatic resume


def test_the_automatic_resume_does_not_stop_for_checklists(m, tmp_path, monkeypatch):
    root = project(tmp_path, {UX: items(2, 1)})
    scenarios(monkeypatch, limit_scenario(1), {})
    first = run_phase(m, root, SPEC, "implement", "sonnet", "Work.", "--ignore-checklists").watched
    final = first if first["status"] == "finished" else drive(m, root, "watch").watched
    assert [(a["outcome"], a["auto"]) for a in final["attempts"]] == [("usage-limit", False), ("succeeded", True)]
    assert (root / UX).read_bytes() == items(2, 1).encode("utf-8")
