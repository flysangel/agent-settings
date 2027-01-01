"""Unit tests for the files claude/skills/sdd-drive/scripts/sdd_drive.py keeps in .specify/sdd-drive/ (spec 019).

The contract is specs/019-sdd-drive-slim/data-model.md: state.json with schema 2, the conversion of schema 1, and
open-step.json. The fake projects and the isolation of HOME and git come from test_sdd_drive.py.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import git_run, tree_snapshot, write_tree
from test_sdd_drive import (  # noqa: F401  (drive_env and drive_module are fixtures)
    FAILED, FINISH, OWN_GITIGNORE, SECRET_TEXT, SECRET_VALUE, START, T0, T1, add_spec, attempt, bare_remote,
    blank_state, commit_all, drive, drive_env, drive_module, finish_step, hash_of, head_of, hold_lock, make_project,
    read_state, run_phase, start_step, state_file, status, tasks_text, test_record, write_state,
)

SPEC = "001-alpha"
HASH = "sha256:" + "a" * 64
UUID = "11111111-1111-4111-8111-111111111111"
LEGACY_FILES = ("cancel", "batches.json", "plan-handover.json")


@pytest.fixture
def m(drive_module):  # noqa: F811
    drive_module.load_grill()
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


def test_an_unparsable_file_stops_every_command_but_clear(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {}})
    write_state(root, blank_state())
    state_file(root).write_bytes(b"{not json")
    for argv in (["status"], START, FINISH, ["test", "--spec", SPEC, "--agent", "claude"], ["keep-plan", "--spec", SPEC]):
        result = drive(m, root, *argv)
        assert (result.code, result.json["reason"]) == (3, "state-unreadable"), argv
    assert state_file(root).read_bytes() == b"{not json"
    assert drive(m, root, "clear").code == 0
    assert status(m, root)["next"]["action"] == "start"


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
    assert drive(m, root, "clear").code == 0
    assert {p: (root / p).read_bytes() for p in before} == before


# ======================================================== schema 1


def old_attempt(id: int = 1, spec: str = SPEC, phase: str = "plan", outcome: str | None = "succeeded",
                **changes) -> dict:
    record = {
        "id": id, "spec": spec, "phase": phase, "session_id": UUID, "resume": False, "model": "opus",
        "model_used": ["claude-opus-test"], "reason": "Design work.", "started_at": T0,
        "ended_at": None if outcome is None else T1, "outcome": outcome, "detail": None, "report": None,
        "worktree": None, "task_ids": None, "convergence": None, "tasks_hash": None, "appended": None, "auto": False,
        "limit": None, "auto_resume": None, "permission_denials": [],
    }
    record.update(changes)
    return record


def old_state(baseline=(), **changes) -> dict:
    state = {"tool": "sdd-drive", "schema": 1, "attempts": [], "baseline": list(baseline), "baseline_reset": False,
             "launch": None, "driver": None, "tests": []}
    state.update(changes)
    return state


def detail(code: str, *paths: str) -> dict:
    return {"code": code, "paths": list(paths), "text": "why"}


@pytest.mark.parametrize("outcome", ["succeeded", "failed", "verify-failed", "gaps-found"])
def test_results_are_kept(m, tmp_path, outcome):
    root = make_project(tmp_path, specs={SPEC: {}})
    report = {"status": "failed", "summary": "s", "failure": {"kind": "other", "step": "a", "reason": "b"}}
    write_state(root, old_state(attempts=[old_attempt(4, outcome=outcome, report=report, worktree=HASH, tasks_hash=HASH,
                                                      detail=detail("protected-changed", "a", "b"))]))
    assert m.load_state(root)["attempts"] == [
        attempt(4, outcome=outcome, report=report, tasks_hash=HASH,
                problems=[{"code": "protected-changed", "paths": ["a", "b"]}])]


@pytest.mark.parametrize("outcome", ["usage-limit", "api-error", "interrupted", "launch-failed", None])
def test_interruptions_become_abandoned(m, tmp_path, outcome):
    root = make_project(tmp_path, specs={SPEC: {}})
    write_state(root, old_state(attempts=[
        old_attempt(1, outcome=outcome, worktree=HASH, detail=detail("no-result"),
                    limit={"waitable": False, "types": [], "resets_at": None, "overage_status": None})]))
    ended = T0 if outcome is None else T1
    assert m.load_state(root)["attempts"] == [attempt(1, outcome="abandoned", ended_at=ended, worktree=HASH)]
    data = status(m, root)
    assert (data["open_step"], data["specs"][0]["failures"]) == (None, {})
    assert (data["next"]["action"], data["next"]["phase"], data["next"]["retry"]) == ("start", "plan", "abandoned")


def test_old_leftovers_are_still_recognised(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {"plan": True, "tasks": (3, 1)}})
    write_tree(root, {"half.txt": "x"})
    write_state(root, old_state(attempts=[
        old_attempt(1, phase="implement", outcome="interrupted", worktree=m.worktree_fingerprint(root))]))
    assert status(m, root)["leftovers"] is True
    assert start_step(m, root, SPEC, "implement").code == 0


def this_repo(m, root: Path) -> dict:
    """Records in the form the earlier version left in this repository: baseline, finished specs, gaps and a run that
    never ended."""
    return old_state(
        baseline=["001-alpha"],
        attempts=[old_attempt(1, "002-beta", "implement", task_ids=["T001", "T002"]),
                  old_attempt(2, "002-beta", "check", "verify-failed", detail=detail("check-rewrote-tasks", "x")),
                  old_attempt(3, "002-beta", "check", "gaps-found", convergence="tasks-appended", appended=["T002"]),
                  old_attempt(4, "002-beta", "check", convergence="converged", tasks_hash=hash_of(m, root, "002-beta")),
                  old_attempt(5, "003-gamma", "plan", None)],
        driver={"token": UUID, "pid": 1, "phase": "running", "attempt": 5, "waiting_until": None, "started_at": T0},
        tests=[test_record("001-alpha", hash_of(m, root, "001-alpha"), head="0" * 40)])


def repo_like(tmp_path: Path) -> Path:
    finished = {"plan": True, "tasks": (2, 2)}
    return make_project(tmp_path, specs={"001-alpha": finished, "002-beta": finished, "003-gamma": {}})


def test_finished_specs_stay_finished_and_status_changes_nothing(m, tmp_path):
    root = repo_like(tmp_path)
    write_state(root, this_repo(m, root))
    for name in LEGACY_FILES:
        own(root, name).write_bytes(b"{}")
    before = tree_snapshot(root)
    data = status(m, root)
    assert [(r["state"], r["baseline"]) for r in data["specs"]] == [("done", True), ("done", False),
                                                                    ("not-started", False)]
    assert data["specs"][1]["failures"] == {"check": 2}
    assert (data["next"]["action"], data["next"]["spec"], data["next"]["phase"]) == ("start", "003-gamma", "plan")
    assert tree_snapshot(root) == before


def test_the_first_write_saves_the_new_form_and_removes_the_old_files(m, tmp_path):
    root = repo_like(tmp_path)
    write_state(root, this_repo(m, root))
    for name in LEGACY_FILES:
        own(root, name).write_bytes(b"{}")
    converted = m.load_state(root)
    started = start_step(m, root, "003-gamma", "plan")
    assert (started.code, started.json["id"], started.json["continues"]) == (0, 6, True)
    data = read_state(root)
    assert data["schema"] == 2 and data["attempts"][:5] == converted["attempts"]
    assert (data["baseline"], data["baseline_reset"]) == (["001-alpha"], False)
    assert data["tests"] == converted["tests"] and len(data["tests"]) == 1
    assert not [name for name in LEGACY_FILES if own(root, name).exists()]
    assert not own(root, "plan-inputs.json").exists()


def test_an_earlier_version_that_still_runs_is_shown_and_blocks(m, tmp_path):
    root = repo_like(tmp_path)
    write_state(root, this_repo(m, root))
    before = state_file(root).read_bytes()
    with hold_lock(root):
        data = status(m, root)
        assert data["locked"] is True and data["last_attempt"]["id"] == 4
        assert data["next"] == {key: {"action": "locked", "spec": "003-gamma", "phase": "plan"}.get(key)
                                for key in data["next"]}
        assert start_step(m, root, "003-gamma", "plan").json["reason"] == "locked"
    assert state_file(root).read_bytes() == before
    assert status(m, root)["next"]["action"] == "start"


@pytest.mark.parametrize("path,change", [
    ("attempts", lambda s: s.pop("attempts")),
    ("baseline", lambda s: s.pop("baseline")),
    ("attempts[0]", lambda s: s["attempts"].insert(0, 1)),
    ("attempts[0].detail", lambda s: s["attempts"][0].update(detail="x")),
    ("attempts[0].report", lambda s: s["attempts"][0].pop("report")),
    ("attempts[0].outcome", lambda s: s["attempts"][0].update(outcome="great")),
    ("attempts[0].reason", lambda s: s["attempts"][0].update(reason="token=" + SECRET_VALUE)),
    ("attempts[1].id", lambda s: s["attempts"].append(old_attempt(1))),
])
def test_damaged_old_records_are_unreadable_and_kept(m, tmp_path, path, change):
    root = make_project(tmp_path, specs={SPEC: {}})
    state = old_state(attempts=[old_attempt(1)])
    change(state)
    write_state(root, state)
    before = state_file(root).read_bytes()
    for argv in (["status"], START):
        result = drive(m, root, *argv)
        assert (result.code, result.json["reason"], result.json["detail"]) == (3, "state-unreadable", path)
        assert SECRET_VALUE not in result.text
    assert state_file(root).read_bytes() == before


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
    assert list(step) == ["tool", "schema", "attempt", "branch", "head", "refs", "protected", "plan_items", "tasks",
                          "tree"]
    assert (step["attempt"], step["branch"], step["head"]) == (1, SPEC, head_of(root))
    assert set(step["refs"].values()) == {head_of(root)}  # since git 2.48 origin/HEAD is there too
    assert (step["plan_items"], step["tasks"], step["tree"]) == ([], None, None)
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
    lambda s: s.update(tool="x"), lambda s: s.update(schema=2), lambda s: s.update(attempt=9), lambda s: s.pop("refs"),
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
