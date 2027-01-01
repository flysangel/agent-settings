"""Unit tests for how claude/skills/sdd-drive/scripts/sdd_drive.py uses specs/<name>/plan-input.md (spec 014).

The contract is specs/014-tech-placement/contracts/ (cli.md, skill.md "work brief") and data-model.md. The fake projects,
the fake claude and the isolation of HOME and git come from test_sdd_drive.py.
"""

from __future__ import annotations

import difflib
import json
import time
from pathlib import Path

import pytest

from test_sdd_drive import (  # noqa: F401  (drive_env and drive_module are fixtures)
    PASS_CMD, SECRET_VALUE, T0, UUID2, attempt, blank_state, calls, commit_all, drive, drive_env, drive_module, hash_of, head_of,
    make_project, run_phase, scenarios, state_file, status, test_record, write_state,
)

SPEC = "001-alpha"
OTHER = "002-beta"
PHASES = ("plan", "tasks", "implement", "check")
INPUT = "# Plan input\n\n- [constraint] 只使用標準函式庫\n- [not-a-constraint] Prefer a single file\n"
ITEMS = [{"constraint": True, "text": "只使用標準函式庫"}, {"constraint": False, "text": "Prefer a single file"}]
SECTION = "## Input for the plan"
PROTECTED = f"- You MUST NOT create, modify or delete plan-input.md of any spec, including specs/{SPEC}/plan-input.md."


@pytest.fixture
def m(drive_module):  # noqa: F811
    drive_module.load_grill()
    return drive_module


def input_file(root: Path, spec: str = SPEC) -> Path:
    return root / "specs" / spec / "plan-input.md"


def write_input(root: Path, text: str = INPUT, spec: str = SPEC) -> None:
    input_file(root, spec).write_bytes(text.encode("utf-8"))


def handover_file(root: Path) -> Path:
    return root / ".specify" / "sdd-drive" / "plan-handover.json"


def project(tmp_path: Path, text: str | None = INPUT, git: bool = True, **options) -> Path:
    root = make_project(tmp_path, git=git, specs={SPEC: options, OTHER: {}})
    if text is not None:
        write_input(root, text)
        if git:
            commit_all(root)
    return root


def added_lines(before: str, after: str) -> list[str]:
    """The lines after has more than before; fails when anything of before was changed or removed."""
    old, new = before.split("\n"), after.split("\n")
    added: list[str] = []
    for kind, _, _, start, end in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        assert kind in ("equal", "insert"), (kind, new[start:end])
        if kind == "insert":
            added += new[start:end]
    return added


# ======================================================== T006 work brief


@pytest.mark.parametrize("git", [True, False])
@pytest.mark.parametrize("resume", [False, True])
def test_the_file_only_adds_lines_to_the_brief(m, tmp_path, git, resume):
    root = project(tmp_path, None, git=git, plan=True)
    before = {phase: m.brief_text(root, SPEC, phase, resume=resume) for phase in PHASES}
    assert all("plan-input" not in text and SECTION not in text for text in before.values())
    write_input(root)
    for phase in PHASES:
        added = added_lines(before[phase], m.brief_text(root, SPEC, phase, resume=resume))
        assert PROTECTED in added, phase
        assert (SECTION in added) is (phase == "plan")
        if phase != "plan":
            assert added == [PROTECTED]
    input_file(root).unlink()
    assert {phase: m.brief_text(root, SPEC, phase, resume=resume) for phase in PHASES} == before


def test_the_input_of_another_spec_does_not_change_the_brief(m, tmp_path):
    root = project(tmp_path, None)
    before = m.brief_text(root, SPEC, "plan")
    write_input(root, spec=OTHER)
    assert m.brief_text(root, SPEC, "plan") == before


@pytest.mark.parametrize("text", ["# Plan input\n", "", "a line without a label\n"])
def test_a_file_without_usable_items_adds_only_the_protection(m, tmp_path, text):
    root = project(tmp_path, None)
    before = m.brief_text(root, SPEC, "plan")
    write_input(root, text)
    assert added_lines(before, m.brief_text(root, SPEC, "plan")) == [PROTECTED]


def section_of(m, root: Path, resume: bool = False) -> str:
    text = m.brief_text(root, SPEC, "plan", resume=resume)
    return " ".join(text[text.index(SECTION):text.index("## Git")].split())


@pytest.mark.parametrize("git", [True, False])
def test_the_section_holds_every_item_of_the_contract(m, tmp_path, git):
    root = project(tmp_path, git=git)
    section = section_of(m, root)
    for item in (f"First read specs/{SPEC}/plan-input.md", "MUST pass all of its items", "together with the spec path",
                 "as the input of `speckit-plan`", "[constraint] item MUST be followed",
                 "[not-a-constraint] item is for reference", "MUST write down the reason",
                 "Before you invoke `speckit-plan`, you MUST compare every item, one by one, with the constitution and "
                 "the spec", "MUST NOT use another approach instead", "Report status failed with failure kind "
                 '"requirements"', '"reason" MUST name the item and say why', "Delete the plan documents this phase",
                 f"In specs/{SPEC}/research.md you MUST write down, item by item, how each one is followed or was"):
        assert item in section, item
    assert ("delete those already committed with a new commit" in section) is git
    assert ("there is nothing to commit" in section) is not git
    # The child reads the file itself: the content is not copied into the brief.
    assert ITEMS[0]["text"] not in m.brief_text(root, SPEC, "plan")


def test_a_resumed_plan_checks_the_documents_already_written(m, tmp_path):
    root = project(tmp_path)
    assert "continues earlier work" not in section_of(m, root)
    resumed = section_of(m, root, resume=True)
    assert "read the file again" in resumed and "deal with every item" in resumed


# ======================================================== T006 protected files


@pytest.mark.parametrize("phase,change", [("plan", "change"), ("tasks", "add"), ("tasks", "change"), ("tasks", "delete"),
                                          ("implement", "change"), ("check", "change")])
def test_changing_any_plan_input_is_protected_changed(m, tmp_path, monkeypatch, phase, change):
    options = {"plan": {}, "tasks": {"plan": True}, "implement": {"plan": True, "tasks": (1, 0)},
               "check": {"plan": True, "tasks": (1, 1)}}[phase]
    root = project(tmp_path, None, **options)
    if change != "add":
        write_input(root, spec=OTHER)
        commit_all(root)
    if phase == "check":
        write_state(root, blank_state(attempts=[attempt(1, phase="implement")],
                                      tests=[test_record(SPEC, hash_of(m, root, SPEC), head=head_of(root))]))
    rel = f"specs/{OTHER}/plan-input.md"
    scenarios(monkeypatch, {"delete": [rel]} if change == "delete" else {"files": {rel: "- [constraint] Other\n"}})
    view = run_phase(m, root, SPEC, phase).watched["attempts"][0]
    assert (view["outcome"], view["detail"]["code"], view["detail"]["paths"]) == (
        "verify-failed", "protected-changed", [rel])


# ======================================================== T006 attempts[].plan_input


def test_plan_input_is_what_the_attempt_was_given(m, tmp_path, monkeypatch):
    root = project(tmp_path)
    scenarios(monkeypatch, {"test_command": PASS_CMD})
    result = run_phase(m, root, SPEC, "plan")
    view = result.watched["attempts"][0]
    assert (view["outcome"], view["plan_input"]) == ("succeeded", ITEMS)
    assert SECTION in calls(tmp_path)[0]["stdin"]
    stored = state_file(root).read_text(encoding="utf-8")
    assert "plan_input" not in stored and all(item["text"] not in stored for item in ITEMS)
    # A later edit does not change what is reported about the attempt.
    write_input(root, "- [constraint] Something else\n")
    assert drive(m, root, "watch").watched["attempts"][0]["plan_input"] == ITEMS
    assert status(m, root)["own_dir"] == "ours"


def test_plan_input_is_null_in_other_phases(m, tmp_path):
    root = project(tmp_path, plan=True)
    assert drive(m, root, "keep-plan", "--spec", SPEC).code == 0
    view = run_phase(m, root, SPEC, "tasks").watched["attempts"][0]
    assert (view["outcome"], view["plan_input"]) == ("succeeded", None)
    assert not handover_file(root).exists()


@pytest.mark.parametrize("text", [None, "# Plan input\n"])
def test_plan_input_is_empty_without_items(m, tmp_path, text):
    root = project(tmp_path, text)
    result = run_phase(m, root, SPEC, "plan")
    assert result.watched["attempts"][0]["plan_input"] == []
    assert not handover_file(root).exists()


def test_a_resumed_plan_reports_the_items_of_its_own_start(m, tmp_path, monkeypatch):
    root = project(tmp_path)
    scenarios(monkeypatch, {"do": [], "no_result": True}, {"test_command": PASS_CMD})
    first = run_phase(m, root, SPEC, "plan").watched["attempts"][0]
    assert (first["outcome"], first["plan_input"]) == ("interrupted", ITEMS)
    write_input(root, "- [constraint] Something else\n")
    commit_all(root)
    second = run_phase(m, root, SPEC, "plan", "sonnet", "Continue.", "--resume").watched["attempts"]
    assert [(a["outcome"], a["plan_input"]) for a in second] == [
        ("succeeded", [{"constraint": True, "text": "Something else"}])]
    prompt = calls(tmp_path)[1]["stdin"]
    assert "## Resuming" in prompt and SECTION in prompt and PROTECTED in prompt


def test_an_automatic_resume_keeps_the_items_of_both_attempts(m, tmp_path, monkeypatch):
    root = project(tmp_path)
    info = {"status": "rejected", "rateLimitType": "five_hour", "resetsAt": int(time.time()) + 2}
    scenarios(monkeypatch,
              {"do": [], "events": [{"type": "rate_limit_event", "rate_limit_info": info}],
               "result": {"is_error": True, "api_error_status": 429, "result": "You hit your limit"}},
              {"test_command": PASS_CMD})
    data = run_phase(m, root, SPEC, "plan").watched
    for _ in range(5):
        if data["status"] == "finished":
            break
        data = drive(m, root, "watch").watched
    assert [(a["outcome"], a["auto"], a["plan_input"]) for a in data["attempts"]] == [
        ("usage-limit", False, ITEMS), ("succeeded", True, ITEMS)]


def test_records_written_before_spec_014_are_still_readable(m, tmp_path):
    root = project(tmp_path, plan=True)
    write_state(root, blank_state(attempts=[attempt(1)]))
    before = state_file(root).read_bytes()
    assert drive(m, root, "watch").watched["attempts"][0]["plan_input"] == []
    assert state_file(root).read_bytes() == before


def handover(*runs: dict) -> dict:
    return {"tool": "sdd-drive", "schema": 1, "runs": list(runs)}


@pytest.mark.parametrize("raw", [
    b"{broken",
    json.dumps(dict(handover(), schema=2)).encode(),
    json.dumps(handover({"attempt": 1, "items": [{"constraint": "yes", "text": "x"}]})).encode(),
    json.dumps(handover({"attempt": 1, "items": [{"constraint": True, "text": SECRET_VALUE}]})).encode(),
])
def test_an_unreadable_record_is_null_and_blocks_nothing(m, tmp_path, raw):
    root = project(tmp_path)
    write_state(root, blank_state(attempts=[attempt(1, outcome="failed")]))
    handover_file(root).write_bytes(raw)
    result = drive(m, root, "watch")
    assert result.watched["attempts"][0]["plan_input"] is None and SECRET_VALUE not in result.text
    assert run_phase(m, root, SPEC, "plan").watched["attempts"][0]["plan_input"] == ITEMS


def test_clear_removes_the_record_and_its_temporary_file(m, tmp_path):
    root = project(tmp_path)
    write_state(root, blank_state())
    temporary = handover_file(root).with_name(".plan-handover.json.abc.tmp")
    for path in (handover_file(root), temporary):
        path.write_bytes(json.dumps(handover({"attempt": 1, "items": ITEMS})).encode("utf-8"))
    assert status(m, root)["own_dir"] == "ours"
    assert drive(m, root, "clear").code == 0
    assert not handover_file(root).exists() and not temporary.exists()


# ======================================================== T007 plan-inputs.json


def inputs_file(root: Path) -> Path:
    return root / ".specify" / "sdd-drive" / "plan-inputs.json"


def hashes(m, items: list[dict]) -> list[str]:
    return [m.G().plan_item_hash(item) for item in items]


def recorded(root: Path) -> dict:
    return json.loads(inputs_file(root).read_text(encoding="utf-8"))["specs"]


def write_inputs(root: Path, specs) -> None:
    write_state(root, blank_state())
    inputs_file(root).write_bytes(json.dumps({"tool": "sdd-drive", "schema": 1, "specs": specs}).encode("utf-8"))


def entry(spec: str = SPEC, unapplied=(), problem=None) -> dict:
    return {"spec": spec, "problem": problem, "unapplied": list(unapplied)}


def test_a_finished_plan_records_the_hashes_only(m, tmp_path, monkeypatch):
    root = project(tmp_path)
    scenarios(monkeypatch, {"test_command": PASS_CMD})
    run_phase(m, root, SPEC, "plan")
    assert recorded(root) == {SPEC: {"applied": hashes(m, ITEMS), "kept": []}}
    text = inputs_file(root).read_text(encoding="utf-8")
    assert all(item["text"] not in text for item in ITEMS)
    data = status(m, root)
    assert (data["own_dir"], data["plan_inputs"], data["next"]["phase"]) == ("ours", [], "tasks")
    assert data["last_attempt"]["plan_input"] == ITEMS


def test_a_plan_without_items_writes_no_record(m, tmp_path, monkeypatch):
    root = project(tmp_path, None)
    scenarios(monkeypatch, {"test_command": PASS_CMD})
    run_phase(m, root, SPEC, "plan")
    assert not inputs_file(root).exists() and not handover_file(root).exists()
    assert status(m, root)["next"]["phase"] == "tasks"


def test_a_plan_that_fails_a_later_check_still_records_what_it_got(m, tmp_path, monkeypatch):
    root = project(tmp_path)
    scenarios(monkeypatch, {"test_command": PASS_CMD, "commit": False})
    view = run_phase(m, root, SPEC, "plan").watched["attempts"][0]
    assert view["detail"]["code"] == "uncommitted"
    assert recorded(root)[SPEC]["applied"] == hashes(m, ITEMS)


NEW = {"constraint": True, "text": "New"}


def baseline_project(tmp_path: Path, text: str | None) -> Path:
    """SPEC was finished before sdd-drive was first used; OTHER has no plan yet."""
    root = make_project(tmp_path, specs={SPEC: {"plan": True, "tasks": (1, 1)}, OTHER: {}})
    if text is not None:
        write_input(root, text)
        commit_all(root)
    return root


def test_the_first_write_of_the_records_notes_the_items_of_the_baseline(m, tmp_path, monkeypatch):
    root = baseline_project(tmp_path, INPUT)
    write_input(root, "- [constraint] Beta\n", OTHER)
    commit_all(root)
    assert status(m, root)["plan_inputs"] == []  # no records yet: the baseline counts as applied
    assert not state_file(root).exists() and not inputs_file(root).exists()
    assert drive(m, root, "test", "--spec", SPEC).json["passed"]
    noted = {"applied": hashes(m, ITEMS), "kept": []}
    assert json.loads(state_file(root).read_text(encoding="utf-8"))["baseline"] == [SPEC]
    assert recorded(root) == {SPEC: noted}
    scenarios(monkeypatch, {"test_command": PASS_CMD})
    run_phase(m, root, OTHER, "plan")
    beta = [{"constraint": True, "text": "Beta"}]
    assert recorded(root) == {SPEC: noted, OTHER: {"applied": hashes(m, beta), "kept": []}}


@pytest.mark.parametrize("before, after", [
    (None, "- [constraint] New\n"),
    (INPUT, INPUT.replace("只使用標準函式庫", "New")),
])
def test_a_baseline_spec_stops_when_its_items_change_after_the_first_write(m, tmp_path, before, after):
    root = baseline_project(tmp_path, before)
    assert drive(m, root, "test", "--spec", SPEC).json["passed"]
    assert inputs_file(root).exists() is (before is not None)
    data = status(m, root)
    assert (data["plan_inputs"], data["next"]["action"], data["next"]["spec"]) == ([], "run", OTHER)
    write_input(root, after)
    commit_all(root)
    data = status(m, root)
    assert data["plan_inputs"] == [entry(unapplied=[NEW])]
    assert (data["next"]["action"], data["next"]["spec"]) == ("plan-input", SPEC)
    assert run_phase(m, root, OTHER, "plan").json["reason"] == "not-next"
    assert drive(m, root, "keep-plan", "--spec", SPEC).json["kept"] == [NEW]
    assert status(m, root)["plan_inputs"] == []


def test_a_new_plan_does_not_hide_items_added_to_a_baseline_spec(m, tmp_path, monkeypatch):
    root = baseline_project(tmp_path, None)
    write_input(root, "- [constraint] Beta\n", OTHER)
    commit_all(root)
    assert drive(m, root, "test", "--spec", SPEC).json["passed"]
    # The items arrive while the plan of the other spec runs, which then writes the first plan-inputs.json.
    scenarios(monkeypatch, {"test_command": PASS_CMD, "files": {f"specs/{SPEC}/plan-input.md": "- [constraint] New\n"}})
    run_phase(m, root, OTHER, "plan")
    assert list(recorded(root)) == [OTHER]
    assert status(m, root)["plan_inputs"] == [entry(unapplied=[NEW])]


def test_keep_plan_before_the_first_write_notes_the_baseline_too(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {"plan": True, "tasks": (1, 1)}, OTHER: {"plan": True}})
    for spec in (SPEC, OTHER):
        write_input(root, spec=spec)
    commit_all(root)
    assert drive(m, root, "keep-plan", "--spec", OTHER).json["kept"] == ITEMS
    assert recorded(root) == {SPEC: {"applied": hashes(m, ITEMS), "kept": []},
                              OTHER: {"applied": [], "kept": hashes(m, ITEMS)}}
    assert status(m, root)["plan_inputs"] == []


def test_a_new_plan_replaces_what_an_earlier_one_got(m, tmp_path, monkeypatch):
    root = project(tmp_path)
    write_inputs(root, {SPEC: {"applied": hashes(m, ITEMS[:1]), "kept": hashes(m, ITEMS[1:])}})
    scenarios(monkeypatch, {"test_command": PASS_CMD})
    run_phase(m, root, SPEC, "plan")
    assert recorded(root)[SPEC] == {"applied": hashes(m, ITEMS), "kept": []}


GOOD = "sha256:" + "a" * 64


@pytest.mark.parametrize("raw", [
    b"{broken", b"\xff", b"[]",
    json.dumps({"tool": "sdd-drive", "schema": 2, "specs": {}}).encode(),
    json.dumps({"tool": "sdd-drive", "schema": 1, "specs": {}, "more": 1}).encode(),
    json.dumps({"tool": "sdd-drive", "schema": 1, "specs": {"../x": {"applied": [], "kept": []}}}).encode(),
    json.dumps({"tool": "sdd-drive", "schema": 1, "specs": {SPEC: {"applied": ["x"], "kept": []}}}).encode(),
    json.dumps({"tool": "sdd-drive", "schema": 1, "specs": {SPEC: {"applied": [GOOD, GOOD], "kept": []}}}).encode(),
    json.dumps({"tool": "sdd-drive", "schema": 1, "specs": {SPEC: {"applied": [GOOD], "kept": [GOOD]}}}).encode(),
])
def test_unreadable_plan_inputs_stop_every_command_until_clear(m, tmp_path, raw):
    root = project(tmp_path)
    write_state(root, blank_state())
    inputs_file(root).write_bytes(raw)
    for argv in (("status",), ("test", "--spec", SPEC), ("keep-plan", "--spec", SPEC),
                 ("run", "--spec", SPEC, "--phase", "plan", "--model", "opus", "--reason", "x")):
        result = drive(m, root, *argv)
        assert (result.code, result.json["reason"]) == (3, "state-unreadable"), argv
        assert result.json["detail"].startswith("plan-inputs.json")
        assert ".specify/sdd-drive/" in result.json["error"] and "state.json" not in result.json["error"]
    assert inputs_file(root).read_bytes() == raw and calls(tmp_path) == []
    assert drive(m, root, "clear").code == 0
    assert not inputs_file(root).exists() and status(m, root)["next"]["action"] == "run"


def test_clear_keeps_readable_plan_inputs(m, tmp_path):
    root = project(tmp_path, plan=True)
    write_inputs(root, {SPEC: {"applied": [], "kept": hashes(m, ITEMS)}})
    temporary = inputs_file(root).with_name(".plan-inputs.json.abc.tmp")
    temporary.write_bytes(b"x")
    before = inputs_file(root).read_bytes()
    assert drive(m, root, "clear").code == 0
    assert inputs_file(root).read_bytes() == before and not temporary.exists()
    assert status(m, root)["plan_inputs"] == []


# ======================================================== T008 stop and keep-plan


def test_items_added_after_the_plan_stop_the_run_until_kept(m, tmp_path, monkeypatch):
    root = project(tmp_path, plan=True)
    write_inputs(root, {SPEC: {"applied": hashes(m, ITEMS), "kept": []}})
    assert status(m, root)["next"]["action"] == "run"
    new = {"constraint": True, "text": "New"}
    write_input(root, INPUT + "- [constraint] New\n")
    commit_all(root)
    plan = (root / "specs" / SPEC / "plan.md").read_bytes()
    state = state_file(root).read_bytes()

    data = status(m, root)
    assert data["plan_inputs"] == [entry(unapplied=[new])]
    assert (data["next"]["action"], data["next"]["spec"]) == ("plan-input", SPEC)
    assert all(value is None for key, value in data["next"].items() if key not in ("action", "spec"))
    assert data["specs"][0]["failures"] == {}
    assert run_phase(m, root, SPEC, "tasks").json["reason"] == "not-next"

    kept = drive(m, root, "keep-plan", "--spec", SPEC)
    assert (kept.code, kept.json) == (0, {"spec": SPEC, "kept": [new]})
    assert recorded(root)[SPEC] == {"applied": hashes(m, ITEMS), "kept": hashes(m, [new])}
    after = status(m, root)
    assert (after["plan_inputs"], after["next"]["action"], after["next"]["phase"]) == ([], "run", "tasks")
    assert (root / "specs" / SPEC / "plan.md").read_bytes() == plan and state_file(root).read_bytes() == state

    record = inputs_file(root).read_bytes()
    assert drive(m, root, "keep-plan", "--spec", SPEC).json == {"spec": SPEC, "kept": []}
    assert inputs_file(root).read_bytes() == record

    write_input(root, INPUT + "- [constraint] New\n- [not-a-constraint] Newer\n")
    assert status(m, root)["plan_inputs"] == [entry(unapplied=[{"constraint": False, "text": "Newer"}])]


def test_only_changed_or_added_items_count(m, tmp_path):
    root = project(tmp_path, plan=True)
    write_inputs(root, {SPEC: {"applied": hashes(m, ITEMS), "kept": []}})
    lines = INPUT.split("\n")
    write_input(root, "\n".join([lines[3], lines[2]]) + "\n")  # other order
    assert status(m, root)["plan_inputs"] == []
    write_input(root, lines[2] + "\n")  # one removed
    assert status(m, root)["plan_inputs"] == []
    write_input(root, lines[3].replace("not-a-constraint", "constraint") + "\n")  # now a constraint
    assert status(m, root)["plan_inputs"] == [
        entry(unapplied=[{"constraint": True, "text": "Prefer a single file"}])]


def test_a_plan_made_without_sdd_drive_stops_once(m, tmp_path):
    root = project(tmp_path, plan=True)
    assert status(m, root)["plan_inputs"] == [entry(unapplied=ITEMS)]
    assert drive(m, root, "keep-plan", "--spec", SPEC).json["kept"] == ITEMS
    assert status(m, root)["next"]["phase"] == "tasks"


def test_removing_plan_and_tasks_leads_to_a_new_plan(m, tmp_path):
    root = project(tmp_path, plan=True, tasks=(2, 1))
    assert status(m, root)["next"]["action"] == "plan-input"
    for name in ("plan.md", "tasks.md"):
        (root / "specs" / SPEC / name).unlink()
    commit_all(root)
    data = status(m, root)
    assert (data["plan_inputs"], data["next"]["action"], data["next"]["phase"]) == ([], "run", "plan")


def test_a_finished_spec_and_a_later_spec_are_checked_too(m, tmp_path):
    root = make_project(tmp_path, specs={SPEC: {"plan": True, "tasks": (1, 1)}, OTHER: {"plan": True}, "003-gamma": {}})
    write_state(root, blank_state(
        attempts=[attempt(1, phase="check", convergence="converged", tasks_hash=hash_of(m, root, SPEC))]))
    for spec in (OTHER, SPEC, "003-gamma"):
        write_input(root, spec=spec)
    data = status(m, root)
    assert data["specs"][0]["state"] == "done"
    assert [e["spec"] for e in data["plan_inputs"]] == [SPEC, OTHER]
    assert data["next"]["spec"] == SPEC


@pytest.mark.parametrize("text, problem", [
    ("- [constraint] ok\nno label\n", {"code": "line", "line": 2}),
    ("- [constraint] Use " + SECRET_VALUE + "\n", {"code": "secret", "line": 1}),
])
@pytest.mark.parametrize("plan", [False, True])
def test_a_problem_stops_the_run_and_shows_no_content(m, tmp_path, text, problem, plan):
    root = project(tmp_path, text, plan=plan)
    result = drive(m, root, "status")
    assert result.json["plan_inputs"] == [entry(problem=problem)]
    assert result.json["next"]["action"] == "plan-input"
    assert SECRET_VALUE not in result.text and "no label" not in result.text
    assert run_phase(m, root, SPEC, "tasks" if plan else "plan").json["reason"] == "not-next"
    kept = drive(m, root, "keep-plan", "--spec", SPEC)
    assert (kept.code, kept.json["reason"], kept.json["problem"]) == (1, "plan-input-invalid", problem)
    assert not inputs_file(root).exists() and calls(tmp_path) == []


def test_test_refuses_while_items_are_not_applied(m, tmp_path):
    root = project(tmp_path, plan=True, tasks=(1, 1))
    write_state(root, blank_state())
    assert drive(m, root, "test", "--spec", SPEC).json["reason"] == "not-next"


def test_keep_plan_refusals(m, tmp_path):
    root = project(tmp_path, plan=True)
    assert drive(m, root, "keep-plan").json["reason"] == "usage"
    assert drive(m, root, "keep-plan", "--spec", "009-none").json["reason"] == "usage"
    write_state(root, blank_state(attempts=[attempt(1, phase="tasks", outcome=None)]))
    assert drive(m, root, "keep-plan", "--spec", SPEC).json["reason"] == "pending-finalize"
    write_state(root, blank_state())
    lock = m.Lock(root)
    assert lock.try_acquire()
    try:
        assert drive(m, root, "keep-plan", "--spec", SPEC).json["reason"] == "running"
        assert status(m, root)["next"]["action"] == "wait"
    finally:
        lock.release()
    write_state(root, blank_state(driver={"token": UUID2, "pid": 1, "phase": "running", "attempt": 1,
                                          "waiting_until": None, "started_at": T0}))
    assert status(m, root)["next"]["action"] == "finalize"
    assert not inputs_file(root).exists()
    write_state(root, blank_state())
    (root / ".specify" / "sdd-drive" / "mine.txt").write_bytes(b"x")
    assert drive(m, root, "keep-plan", "--spec", SPEC).json["reason"] == "conflict"


def test_an_interrupted_plan_is_resumed_even_with_a_filled_in_plan(m, tmp_path, monkeypatch):
    root = project(tmp_path)
    scenarios(monkeypatch, {"test_command": PASS_CMD, "no_result": True}, {"test_command": PASS_CMD})
    assert run_phase(m, root, SPEC, "plan").watched["attempts"][0]["outcome"] == "interrupted"
    assert (root / "specs" / SPEC / "plan.md").is_file()
    data = status(m, root)
    assert (data["plan_inputs"], data["next"]["action"], data["next"]["phase"]) == ([], "resume", "plan")
    run_phase(m, root, SPEC, "plan", "sonnet", "Continue.", "--resume")
    assert status(m, root)["next"]["phase"] == "tasks"


def test_an_interrupted_new_plan_does_not_count_as_the_earlier_one(m, tmp_path, monkeypatch):
    root = project(tmp_path)
    write_inputs(root, {SPEC: {"applied": hashes(m, ITEMS), "kept": []}})
    scenarios(monkeypatch, {"test_command": PASS_CMD, "no_result": True})
    run_phase(m, root, SPEC, "plan")
    assert status(m, root)["next"]["action"] == "resume"


def test_without_the_file_an_interrupted_filled_in_plan_goes_on_as_before(m, tmp_path):
    root = project(tmp_path, None, plan=True)
    write_state(root, blank_state(attempts=[attempt(1, outcome="interrupted")]))
    assert (status(m, root)["next"]["action"], status(m, root)["next"]["phase"]) == ("run", "tasks")


def test_an_old_interruption_does_not_reopen_a_plan_that_has_tasks(m, tmp_path):
    root = project(tmp_path, plan=True, tasks=(2, 0))
    write_state(root, blank_state(attempts=[attempt(1, outcome="interrupted")]))
    assert status(m, root)["next"]["action"] == "plan-input"


@pytest.mark.parametrize("baseline", [[], [SPEC]])
def test_a_failed_plan_that_leaves_a_filled_in_plan_does_not_go_on(m, tmp_path, monkeypatch, baseline):
    root = project(tmp_path)
    write_state(root, blank_state(baseline=baseline))
    report = {"status": "failed", "summary": "s", "failure": {"kind": "requirements", "step": "x", "reason": "y"}}
    scenarios(monkeypatch, {"test_command": PASS_CMD, "report": report})
    assert run_phase(m, root, SPEC, "plan").watched["attempts"][0]["outcome"] == "failed"
    assert (root / "specs" / SPEC / "plan.md").is_file()
    assert status(m, root)["plan_inputs"] == [entry(unapplied=ITEMS)]


def test_leftovers_are_recognised_while_the_run_is_stopped(m, tmp_path):
    root = project(tmp_path, plan=True)
    (root / "half-done.txt").write_bytes(b"x")
    write_state(root, blank_state(
        attempts=[attempt(1, phase="tasks", outcome="interrupted", worktree=m.worktree_fingerprint(root))]))
    data = status(m, root)
    assert (data["next"]["action"], data["dirty"], data["leftovers"]) == ("plan-input", ["half-done.txt"], True)


@pytest.mark.parametrize("git", [True, False])
def test_items_added_while_waiting_skip_the_automatic_resume(m, tmp_path, monkeypatch, git):
    root = project(tmp_path, git=git, plan=True)
    write_inputs(root, {SPEC: {"applied": hashes(m, ITEMS), "kept": []}})
    info = {"status": "rejected", "rateLimitType": "five_hour", "resetsAt": int(time.time()) + 2}
    scenarios(monkeypatch, {"do": [], "events": [{"type": "rate_limit_event", "rate_limit_info": info}],
                            "result": {"is_error": True, "api_error_status": 429, "result": "You hit your limit"}})
    assert run_phase(m, root, SPEC, "tasks").watched["status"] == "waiting"
    write_input(root, INPUT + "- [constraint] New\n")
    if git:
        commit_all(root)
    final = drive(m, root, "watch").watched
    assert final["attempts"][-1]["auto_resume"] == "skipped-changed" and len(calls(tmp_path)) == 1
    assert status(m, root)["next"]["action"] == "plan-input"
