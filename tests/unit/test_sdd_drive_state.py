"""Unit tests for the files claude/skills/sdd-drive/scripts/sdd_drive.py keeps in .specify/sdd-drive/ (spec 019).

The contract is specs/019-sdd-drive-slim/data-model.md: state.json and open-step.json. The fake projects and the isolation of HOME and git come from test_sdd_drive.py.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import git_run, tree_snapshot, write_tree
from test_sdd_drive import (  # noqa: F401  (drive_env and drive_module are fixtures)
    FAILED, FINISH, OWN_GITIGNORE, SECRET_TEXT, SECRET_VALUE, START, T0, T1, add_spec, attempt, bare_remote,
    blank_state, commit_all, drive, drive_env, drive_module, finish_step, hash_of, head_of, make_project,
    read_state, run_phase, start_step, state_file, status, tasks_text, test_record, write_state,
)

SPEC = "001-alpha"
HASH = "sha256:" + "a" * 64
UUID = "11111111-1111-4111-8111-111111111111"


@pytest.fixture
def m(drive_module):  # noqa: F811
    return drive_module


def own(root: Path, name: str) -> Path:
    return root / ".specify" / "sdd-drive" / name


# ======================================================== schema 2


def test_the_first_write_creates_the_folder_and_freezes_the_form(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {}})
    assert start_step(m, root, SPEC, "plan").code == 0
    assert own(root, ".gitignore").read_bytes() == OWN_GITIGNORE
    assert sorted(p.name for p in own(root, "").iterdir()) == [
        ".gitignore", "brief.md", "lock", "open-step.json", "state.json"]
    data = read_state(root)
    assert list(data) == ["tool", "schema", "attempts", "baseline", "baseline_reset", "tests"]
    assert (data["tool"], data["schema"]) == ("sdd-drive", 2)
    assert list(data["attempts"][0]) == list(attempt())
    assert git_run(root, "status", "--porcelain", "--ignored", ".specify/sdd-drive").startswith("!!")
    assert finish_step(m, root).code == 0
    assert sorted(p.name for p in own(root, "").iterdir()) == [".gitignore", "lock", "state.json"]


def first(**changes):
    return lambda state: state["attempts"][0].update(changes)


BAD_FIELDS = [
    ("(top level)", lambda s: s.update(driver=None)),
    ("tool", lambda s: s.update(tool="other")),
    ("schema", lambda s: s.update(schema=3)),
    ("schema", lambda s: s.update(schema=True)),
    ("attempts", lambda s: s.update(attempts={})),
    ("attempts[0]", first(session_id=UUID)),
    ("attempts[1].id", lambda s: s["attempts"][1].update(id=1)),
    ("attempts[0].id", first(id=0)),
    ("attempts[0].spec", first(spec="001-a/b")),
    ("attempts[0].spec", first(spec="001-a\\b")),
    ("attempts[0].phase", first(phase="test")),
    ("attempts[0].agent", first(agent="codex")),
    ("attempts[0].agent", first(agent=["claude"])),
    ("attempts[0].model", first(model="bad model")),
    ("attempts[0].reason", first(reason="")),
    ("attempts[0].reason", first(reason="x" * 301)),
    ("attempts[0].reason", first(reason="a\nb")),
    ("attempts[0].reason", first(reason="token=" + SECRET_VALUE)),
    ("attempts[0].started_at", first(started_at="2026-11-21 10:00")),
    ("attempts[0].ended_at", first(ended_at=None)),
    ("attempts[1].ended_at", lambda s: s["attempts"][1].update(outcome=None)),
    ("attempts[0].outcome", first(outcome="interrupted")),
    ("attempts[0].outcome", first(outcome=None, ended_at=None)),  # only the last attempt may be open
    ("attempts[0].report", first(report={"status": "maybe", "summary": "x"})),
    ("attempts[0].report", first(report={"status": "failed", "summary": "x"})),
    ("attempts[0].report.summary", first(report={"status": "completed", "summary": SECRET_VALUE})),
    ("attempts[0].problems", first(problems=None)),
    ("attempts[0].problems[0]", first(problems=[{"code": "pushed"}])),
    ("attempts[0].problems[0].code", first(problems=[{"code": "no-report", "paths": []}])),
    ("attempts[0].problems[0].paths", first(problems=[{"code": "pushed", "paths": "x"}])),
    ("attempts[0].problems[0].paths[1]", first(problems=[{"code": "uncommitted", "paths": ["a", SECRET_VALUE]}])),
    ("attempts[0].worktree", first(worktree="sha256:xyz")),
    ("attempts[0].worktree", first(worktree=HASH)),  # only an abandoned attempt has one
    ("attempts[0].task_ids", first(task_ids=["X1"])),
    ("attempts[0].convergence", first(convergence="yes")),
    ("attempts[0].tasks_hash", first(tasks_hash="abc")),
    ("attempts[0].appended", first(appended="T001")),
    ("baseline", lambda s: s.update(baseline=[SPEC, SPEC])),
    ("baseline_reset", lambda s: s.update(baseline_reset="yes")),
    ("tests", lambda s: s.update(tests=None)),
    ("tests[0]", lambda s: s["tests"][0].update(agent="claude")),
    ("tests[0].spec", lambda s: s["tests"][0].update(spec="nonumber")),
    ("tests[0].tasks_hash", lambda s: s["tests"][0].update(tasks_hash=None)),
    ("tests[0].head", lambda s: s["tests"][0].update(head="abc")),
    ("tests[0].command", lambda s: s["tests"][0].update(command="pytest --token=" + SECRET_VALUE)),
    ("tests[0].exit_code", lambda s: s["tests"][0].update(exit_code="0")),
    ("tests[0].at", lambda s: s["tests"][0].update(at=None)),
]


@pytest.mark.parametrize("path,change", BAD_FIELDS)
def test_an_invalid_field_is_named_without_its_value(m, tmp_path, path, change):
    root = make_project(tmp_path, git=False, specs={SPEC: {"plan": True}})
    state = blank_state(attempts=[attempt(1), attempt(2, phase="tasks")], tests=[test_record(SPEC, HASH)])
    change(state)
    write_state(root, state)
    before = state_file(root).read_bytes()
    result = drive(m, root, "status")
    assert (result.code, result.json["reason"]) == (3, "state-unreadable")
    assert result.json["detail"] == path
    assert SECRET_VALUE not in result.text
    assert state_file(root).read_bytes() == before


def test_an_unparsable_file_stops_every_command_and_is_kept(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {}})
    write_state(root, blank_state())
    state_file(root).write_bytes(b"{not json")
    for argv in (["status"], START, FINISH, ["test", "--spec", SPEC, "--agent", "claude"]):
        result = drive(m, root, *argv)
        assert (result.code, result.json["reason"]) == (3, "state-unreadable"), argv
        for words in ("no step is running", "the maintainer deletes .specify/sdd-drive/", "tested and checked once more"):
            assert words in result.json["error"]
    assert state_file(root).read_bytes() == b"{not json"


def test_records_of_schema_1_are_unreadable_and_kept(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {}})
    write_state(root, {"tool": "sdd-drive", "schema": 1, "attempts": [], "baseline": [], "baseline_reset": False,
                       "launch": None, "driver": None, "tests": []})
    before = tree_snapshot(root)
    for argv in (["status"], START, FINISH, ["abandon", "--id", "1"]):
        result = drive(m, root, *argv)
        assert (result.code, result.json["reason"]) == (3, "state-unreadable"), argv
    assert tree_snapshot(root) == before


def test_a_record_with_every_field_reads_back(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {"plan": True}})
    report = {"status": "failed", "summary": "s", "failure": {"kind": "other", "step": "a", "reason": "b"},
              "tasks": ["T001"]}
    write_state(root, blank_state(
        attempts=[attempt(1, agent="agy", model="gemini-3.1-pro[1m]", outcome="failed", report=report,
                          problems=[{"code": "pushed", "paths": []}, {"code": "protected-changed", "paths": ["a"]}]),
                  attempt(3, phase="check", outcome="gaps-found", convergence="tasks-appended",
                          task_ids=["T001", "T002"], appended=["T002"], tasks_hash=HASH),
                  attempt(4, outcome="abandoned", worktree=HASH), attempt(7, outcome=None)],
        tests=[test_record(SPEC, HASH, head="d" * 40)]))
    data = status(m, root)
    assert data["open_step"] == {"id": 7, "spec": SPEC, "phase": "plan", "agent": "claude", "model": "opus",
                                 "reason": "Design work.", "started_at": T0}
    assert data["last_attempt"] == {"id": 4, "spec": SPEC, "phase": "plan", "agent": "claude", "model": "opus",
                                    "outcome": "abandoned", "ended_at": T1}


def test_secrets_of_the_report_are_replaced_before_writing(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {}})
    start_step(m, root, SPEC, "plan")
    result = finish_step(m, root, "--kind", "tooling", "--step", "token=" + SECRET_VALUE, "--failure-reason",
                         SECRET_VALUE, status="failed", summary="used " + SECRET_VALUE)
    assert result.code == 0, result.describe()
    assert SECRET_VALUE not in state_file(root).read_text(encoding="utf-8") and SECRET_VALUE not in result.text
    report = read_state(root)["attempts"][0]["report"]
    assert report == {"status": "failed", "summary": SECRET_TEXT,
                      "failure": {"kind": "tooling", "step": SECRET_TEXT, "reason": SECRET_TEXT}}


def test_the_baseline_is_frozen_by_the_first_write(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {"plan": True, "tasks": (2, 2)},
                                         "002-beta": {"plan": True, "tasks": (2, 1)}})
    assert [row["baseline"] for row in status(m, root)["specs"]] == [True, False]
    assert drive(m, root, "test", "--spec", SPEC, "--agent", "claude").json["passed"]
    add_spec(root, "002-beta", plan=True, tasks=(2, 2))  # finished by hand later: it never joins
    commit_all(root)
    assert read_state(root)["baseline"] == [SPEC]
    assert [row["baseline"] for row in status(m, root)["specs"]] == [True, False]


def test_the_files_of_other_tools_are_untouched(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {}})
    write_tree(root, {".specify/sdd-drive-state.json": "{broken", ".specify/.gitignore": "sdd-drive-state.json\n"})
    commit_all(root)
    before = {p: (root / p).read_bytes() for p in (".specify/sdd-drive-state.json", ".specify/.gitignore")}
    assert run_phase(m, root, SPEC, "plan")["outcome"] == "succeeded"
    assert {p: (root / p).read_bytes() for p in before} == before


# ======================================================== open-step.json


def open_step(root: Path) -> dict:
    return json.loads(own(root, "open-step.json").read_text(encoding="utf-8"))


def checked(m, root: Path) -> None:
    write_state(root, blank_state(attempts=[attempt(1, phase="implement")],
                                  tests=[test_record(SPEC, hash_of(m, root, SPEC), head=head_of(root))]))


def test_the_start_is_recorded(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {"plan": True}})
    bare_remote(tmp_path, root)
    assert start_step(m, root, SPEC, "tasks").code == 0
    step = open_step(root)
    assert list(step) == ["tool", "schema", "attempt", "branch", "head", "refs", "protected", "tasks", "tree"]
    assert step["schema"] == 2
    assert (step["attempt"], step["branch"], step["head"]) == (1, SPEC, head_of(root))
    assert set(step["refs"].values()) == {head_of(root)}  # since git 2.48 origin/HEAD is there too
    assert (step["tasks"], step["tree"]) == (None, None)
    for rel in (".specify/memory/constitution.md", f"specs/{SPEC}/spec.md", ".specify/templates/plan-template.md",
                ".claude/skills/speckit-plan/SKILL.md", ".agents/skills/speckit-plan/SKILL.md"):
        assert step["protected"][rel].startswith("sha256:"), rel
    assert step["protected"][f"specs/{SPEC}/plan-input.md"] is None
    assert step["protected"][".specify/integration.json"] is None


def test_a_check_also_records_the_tasks_and_every_file(m, tmp_path):
    root = make_project(tmp_path, git=False, specs={SPEC: {"plan": True, "tasks": (2, 2)}})
    path = root / "specs" / SPEC / "tasks.md"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    write_state(root, blank_state(tests=[test_record(SPEC, hash_of(m, root, SPEC))]))
    assert start_step(m, root, SPEC, "check").code == 0
    step = open_step(root)
    text = tasks_text(SPEC, 2, 2)
    assert step["tasks"] == {"length": len(text), "hash": m.sha(text.encode("utf-8")), "ids": ["T001", "T002"]}
    assert (step["branch"], step["head"], step["refs"]) == (None, None, {})
    assert step["tree"][f"specs/{SPEC}/plan.md"].startswith("sha256:")
    assert not [name for name in step["tree"] if name.startswith(".specify/sdd-drive")]


def test_names_that_look_like_secrets_are_kept_as_hashes(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {"plan": True, "tasks": (1, 1)}})
    bare_remote(tmp_path, root)
    name = f"specs/{SPEC}/checklists/{SECRET_VALUE}.md"
    write_tree(root, {name: "- [x] CHK001 a\n", f"src/{SECRET_VALUE}.txt": "x"})
    commit_all(root)
    git_run(root, "update-ref", f"refs/remotes/origin/{SECRET_VALUE}", head_of(root))
    checked(m, root)
    assert start_step(m, root, SPEC, "check").code == 0
    text = own(root, "open-step.json").read_text(encoding="utf-8")
    assert SECRET_VALUE not in text and text.count('"(not shown) ') == 4  # protected, the tree twice, and the ref
    write_tree(root, {name: "- [x] CHK001 b\n", f"src/{SECRET_VALUE}.txt": "y"})
    result = finish_step(m, root, "--convergence", "converged")
    assert SECRET_VALUE not in result.text
    assert [p for p in result.json["problems"] if p["code"] in ("protected-changed", "check-touched-files")] == [
        {"code": "check-touched-files", "paths": ["(not shown)"]},
        {"code": "protected-changed", "paths": ["(not shown)"]}]
    assert SECRET_VALUE not in state_file(root).read_text(encoding="utf-8")


DAMAGE = [
    lambda s: s.update(tool="x"), lambda s: s.update(schema=1), lambda s: s.update(attempt=9), lambda s: s.pop("refs"),
    lambda s: s.update(branch=""), lambda s: s.update(head="abc"), lambda s: s.update(refs={"a": "b"}),
    lambda s: s.update(protected={}), lambda s: s["protected"].update(x="abc"), lambda s: s.update(plan_items=[{}]),
    lambda s: s.update(tasks=None), lambda s: s["tasks"].update(length="1"), lambda s: s["tasks"].update(ids=None),
    lambda s: s["tasks"].update(hash=None), lambda s: s.update(tree=None), lambda s: s.update(tree={"a": None}),
]


def test_a_start_that_is_missing_or_damaged_cannot_be_verified(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {"plan": True, "tasks": (1, 1)}})
    checked(m, root)
    start_step(m, root, SPEC, "check")
    good, state = own(root, "open-step.json").read_bytes(), state_file(root).read_bytes()
    bad = [b"{broken", b"\xff", b"[]"]
    for change in DAMAGE:
        step = json.loads(good)
        change(step)
        bad.append(json.dumps(step).encode("utf-8"))
    for raw in (*bad, None):
        if raw is None:
            own(root, "open-step.json").unlink()
        else:
            own(root, "open-step.json").write_bytes(raw)
        result = finish_step(m, root, "--convergence", "converged")
        assert (result.code, result.json["reason"]) == (1, "snapshot-unreadable"), raw
        assert state_file(root).read_bytes() == state
    own(root, "open-step.json").write_bytes(good)
    assert finish_step(m, root, "--convergence", "converged").json["outcome"] == "succeeded"


def test_files_of_a_start_that_was_never_recorded_mean_nothing(m, tmp_path, monkeypatch):
    root = make_project(tmp_path, specs={SPEC: {}})
    with monkeypatch.context() as patch:
        patch.setattr(m, "save_state", lambda *args: (_ for _ in ()).throw(OSError(28, "No space left on device")))
        assert start_step(m, root, SPEC, "plan").json["reason"] == "os-error"
    assert own(root, "open-step.json").exists() and not state_file(root).exists()
    data = status(m, root)
    assert (data["open_step"], data["next"]["action"]) == (None, "start")
    started = start_step(m, root, SPEC, "plan", "agy")
    assert (started.code, started.json["id"]) == (0, 1)
    assert finish_step(m, root, *FAILED, status="failed").json["outcome"] == "failed"
