"""Unit tests for how claude/skills/sdd-drive/scripts/sdd_drive.py uses specs/<name>/plan-input.md (spec 014).

The rules are those of specs/014-tech-placement/contracts/ (cli.md, skill.md "work brief") and data-model.md; the
commands are those of specs/019-sdd-drive-slim/contracts/cli.md. The fake projects and the isolation of HOME and git
come from test_sdd_drive.py.
"""

from __future__ import annotations

import difflib
import json
from pathlib import Path

import pytest

from test_sdd_drive import (  # noqa: F401  (drive_env and drive_module are fixtures)
    AGENTS, FAILED, SECRET_VALUE, T1, attempt, blank_state, commit_all, drive, drive_env, drive_module, finish_step,
    good_work, hash_of, head_of, hold_lock, make_project, read_state, run_phase, start_step, state_file, status,
    test_record, write_state,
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


# ======================================================== work brief


def brief(m, root: Path, phase: str, agent: str = "claude", git: bool = True, continues: bool = False) -> str:
    record = attempt(1, spec=SPEC, phase=phase, outcome=None, agent=agent)
    return m.brief_text(root, record, git, continues=continues)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("git", [True, False])
@pytest.mark.parametrize("continues", [False, True])
def test_the_file_only_adds_lines_to_the_brief(m, tmp_path, git, continues, agent):
    root = project(tmp_path, None, git=git, plan=True)

    def briefs() -> dict:
        return {phase: brief(m, root, phase, agent, git, continues) for phase in PHASES}

    before = briefs()
    assert all(PROTECTED in text.split("\n") and SECTION not in text for text in before.values())
    write_input(root)
    after = briefs()
    for phase in PHASES:
        added = added_lines(before[phase], after[phase])
        assert (SECTION in added) is (phase == "plan")
        if phase != "plan":
            assert added == []
    input_file(root).unlink()
    assert briefs() == before


def test_the_input_of_another_spec_does_not_change_the_brief(m, tmp_path):
    root = project(tmp_path, None)
    before = brief(m, root, "plan")
    write_input(root, spec=OTHER)
    assert brief(m, root, "plan") == before


@pytest.mark.parametrize("text", ["# Plan input\n", "", "a line without a label\n"])
def test_a_file_without_usable_items_adds_nothing(m, tmp_path, text):
    root = project(tmp_path, None)
    before = brief(m, root, "plan")
    write_input(root, text)
    assert brief(m, root, "plan") == before


def section_of(m, root: Path, agent: str = "claude", git: bool = True, continues: bool = False) -> str:
    text = brief(m, root, "plan", agent, git, continues)
    return " ".join(text[text.index(SECTION):text.index("## Git")].split())


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("git", [True, False])
def test_the_section_holds_every_item_of_the_contract(m, tmp_path, git, agent):
    root = project(tmp_path, git=git)
    section = section_of(m, root, agent, git)
    for item in (f"First read specs/{SPEC}/plan-input.md", "MUST pass all of its items", "together with the spec path",
                 "as the input of `speckit-plan`", "[constraint] item MUST be followed",
                 "[not-a-constraint] item is for reference", "MUST write down the reason",
                 "Before you invoke `speckit-plan`, you MUST compare every item, one by one, with the constitution and "
                 "the spec", "MUST NOT use another approach instead", "Report status failed with kind requirements",
                 "reason MUST name the item and say why", "Delete the plan documents this phase",
                 f"In specs/{SPEC}/research.md you MUST write down, item by item, how each one is followed or was"):
        assert item in section, item
    assert ("delete those already committed with a new commit" in section) is git
    assert ("there is nothing to commit" in section) is not git
    # The executor reads the file itself: the content is not copied into the brief.
    assert ITEMS[0]["text"] not in brief(m, root, "plan", agent, git)


def test_a_continued_plan_checks_the_documents_already_written(m, tmp_path):
    root = project(tmp_path)
    assert "continues earlier work" not in section_of(m, root)
    continued = section_of(m, root, continues=True)
    assert "read the file again" in continued and "deal with every item" in continued


# ======================================================== protected files


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("phase,change", [("plan", "change"), ("tasks", "add"), ("tasks", "change"),
                                          ("tasks", "delete"),
                                          ("implement", "change"), ("check", "change")])
def test_changing_any_plan_input_is_protected_changed(m, tmp_path, phase, change, agent):
    options = {"plan": {}, "tasks": {"plan": True}, "implement": {"plan": True, "tasks": (1, 0)},
               "check": {"plan": True, "tasks": (1, 1)}}[phase]
    root = project(tmp_path, None, **options)
    if change != "add":
        write_input(root, spec=OTHER)
        commit_all(root)
    if phase == "check":
        write_state(root, blank_state(attempts=[attempt(1, phase="implement")],
                                      tests=[test_record(SPEC, hash_of(m, root, SPEC), head=head_of(root))]))

    def work(root: Path, spec: str, phase: str) -> None:
        good_work(root, spec, phase)
        if change == "delete":
            input_file(root, OTHER).unlink()
        else:
            write_input(root, "- [constraint] Other\n", OTHER)

    view = run_phase(m, root, SPEC, phase, agent, work=work)
    assert view["outcome"] == "verify-failed"
    assert {"code": "protected-changed", "paths": [f"specs/{OTHER}/plan-input.md"]} in view["problems"]


# ======================================================== plan_input of start and finish


@pytest.mark.parametrize("agent", AGENTS)
def test_plan_input_is_what_the_step_was_given(m, tmp_path, agent):
    root = project(tmp_path)
    started = start_step(m, root, SPEC, "plan", agent)
    assert (started.code, started.json["plan_input"]) == (0, ITEMS)
    assert SECTION in (root / started.json["brief"]).read_text(encoding="utf-8")
    good_work(root, SPEC, "plan")
    commit_all(root)
    view = finish_step(m, root).json
    assert (view["outcome"], view["plan_input"]) == ("succeeded", ITEMS)
    stored = state_file(root).read_text(encoding="utf-8")
    assert "plan_input" not in stored and all(item["text"] not in stored for item in ITEMS)
    assert status(m, root)["own_dir"] == "ours"


def test_an_edit_during_the_plan_does_not_change_what_is_reported(m, tmp_path):
    root = project(tmp_path)

    def work(root: Path, spec: str, phase: str) -> None:
        good_work(root, spec, phase)
        write_input(root, "- [constraint] Something else\n")

    view = run_phase(m, root, SPEC, "plan", work=work)
    assert (view["outcome"], view["plan_input"]) == ("verify-failed", ITEMS)
    assert view["problems"] == [{"code": "protected-changed", "paths": [f"specs/{SPEC}/plan-input.md"]}]
    assert not inputs_file(root).exists()


def test_plan_input_is_null_in_other_phases(m, tmp_path):
    root = project(tmp_path, plan=True)
    assert drive(m, root, "keep-plan", "--spec", SPEC).code == 0
    started = start_step(m, root, SPEC, "tasks")
    assert (started.code, started.json["plan_input"]) == (0, None)
    good_work(root, SPEC, "tasks")
    commit_all(root)
    view = finish_step(m, root).json
    assert (view["outcome"], view["plan_input"]) == ("succeeded", None)


@pytest.mark.parametrize("text", [None, "# Plan input\n"])
def test_plan_input_is_empty_without_items(m, tmp_path, text):
    root = project(tmp_path, text)
    started = start_step(m, root, SPEC, "plan")
    assert (started.code, started.json["plan_input"]) == (0, [])
    good_work(root, SPEC, "plan")
    commit_all(root)
    assert finish_step(m, root).json["plan_input"] == []


@pytest.mark.parametrize("agent", AGENTS)
def test_a_repeated_plan_gets_the_items_of_its_own_start(m, tmp_path, agent):
    root = project(tmp_path)
    assert start_step(m, root, SPEC, "plan", agent).json["plan_input"] == ITEMS
    good_work(root, SPEC, "plan")
    commit_all(root)
    assert finish_step(m, root, *FAILED, status="failed").json["plan_input"] == ITEMS
    write_input(root, "- [constraint] Something else\n")
    commit_all(root)
    new = [{"constraint": True, "text": "Something else"}]
    started = start_step(m, root, SPEC, "plan", agent).json
    assert (started["continues"], started["plan_input"]) == (True, new)
    text = (root / started["brief"]).read_text(encoding="utf-8")
    assert "## Continuing" in text and "continues earlier work" in text and SECTION in text and PROTECTED in text
    view = finish_step(m, root).json
    assert (view["outcome"], view["plan_input"]) == ("succeeded", new)


# ======================================================== plan-inputs.json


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


@pytest.mark.parametrize("agent", AGENTS)
def test_a_finished_plan_records_the_hashes_only(m, tmp_path, agent):
    root = project(tmp_path)
    view = run_phase(m, root, SPEC, "plan", agent)
    assert view["plan_input"] == ITEMS
    assert recorded(root) == {SPEC: {"applied": hashes(m, ITEMS), "kept": []}}
    text = inputs_file(root).read_text(encoding="utf-8")
    assert all(item["text"] not in text for item in ITEMS)
    data = status(m, root)
    assert (data["own_dir"], data["plan_inputs"], data["next"]["phase"]) == ("ours", [], "tasks")


def test_a_plan_without_items_writes_no_record(m, tmp_path):
    root = project(tmp_path, None)
    run_phase(m, root, SPEC, "plan")
    assert not inputs_file(root).exists()
    assert status(m, root)["next"]["phase"] == "tasks"


def test_a_plan_that_fails_the_verification_records_nothing(m, tmp_path):
    root = project(tmp_path)
    write_inputs(root, {SPEC: {"applied": hashes(m, ITEMS), "kept": []}})
    view = run_phase(m, root, SPEC, "plan", commit=False)
    assert view["outcome"] == "verify-failed"
    assert [p["code"] for p in view["problems"]] == ["uncommitted"]
    assert recorded(root) == {}  # what an earlier plan got was removed at start


NEW = {"constraint": True, "text": "New"}


def baseline_project(tmp_path: Path, text: str | None) -> Path:
    """SPEC was finished before sdd-drive was first used; OTHER has no plan yet."""
    root = make_project(tmp_path, specs={SPEC: {"plan": True, "tasks": (1, 1)}, OTHER: {}})
    if text is not None:
        write_input(root, text)
        commit_all(root)
    return root


def test_the_first_write_of_the_records_notes_the_items_of_the_baseline(m, tmp_path):
    root = baseline_project(tmp_path, INPUT)
    write_input(root, "- [constraint] Beta\n", OTHER)
    commit_all(root)
    assert status(m, root)["plan_inputs"] == []  # no records yet: the baseline counts as applied
    assert not state_file(root).exists() and not inputs_file(root).exists()
    assert drive(m, root, "test", "--spec", SPEC, "--agent", "claude").json["passed"]
    noted = {"applied": hashes(m, ITEMS), "kept": []}
    assert read_state(root)["baseline"] == [SPEC]
    assert recorded(root) == {SPEC: noted}
    run_phase(m, root, OTHER, "plan")
    beta = [{"constraint": True, "text": "Beta"}]
    assert recorded(root) == {SPEC: noted, OTHER: {"applied": hashes(m, beta), "kept": []}}


def test_a_start_as_the_first_write_notes_the_baseline_too(m, tmp_path):
    # The finished spec comes second: a baseline spec that comes first needs a test, which would be the first write.
    root = make_project(tmp_path, specs={SPEC: {}, OTHER: {"plan": True, "tasks": (1, 1)}})
    write_input(root, spec=OTHER)
    commit_all(root)
    assert start_step(m, root, SPEC, "plan").code == 0
    assert recorded(root) == {OTHER: {"applied": hashes(m, ITEMS), "kept": []}}


@pytest.mark.parametrize("before, after", [
    (None, "- [constraint] New\n"),
    (INPUT, INPUT.replace("只使用標準函式庫", "New")),
])
def test_a_baseline_spec_stops_when_its_items_change_after_the_first_write(m, tmp_path, before, after):
    root = baseline_project(tmp_path, before)
    assert drive(m, root, "test", "--spec", SPEC, "--agent", "claude").json["passed"]
    assert inputs_file(root).exists() is (before is not None)
    data = status(m, root)
    assert (data["plan_inputs"], data["next"]["action"], data["next"]["spec"]) == ([], "start", OTHER)
    write_input(root, after)
    commit_all(root)
    data = status(m, root)
    assert data["plan_inputs"] == [entry(unapplied=[NEW])]
    assert (data["next"]["action"], data["next"]["spec"]) == ("plan-input", SPEC)
    refused = start_step(m, root, OTHER, "plan").json
    assert (refused["reason"], refused["plan_inputs"]) == ("plan-input", data["plan_inputs"])
    assert drive(m, root, "keep-plan", "--spec", SPEC).json["kept"] == [NEW]
    assert status(m, root)["plan_inputs"] == []


def test_a_new_plan_does_not_hide_items_added_to_a_baseline_spec(m, tmp_path):
    root = baseline_project(tmp_path, None)
    write_input(root, "- [constraint] Beta\n", OTHER)
    commit_all(root)
    assert drive(m, root, "test", "--spec", SPEC, "--agent", "claude").json["passed"]
    run_phase(m, root, OTHER, "plan")  # writes the first plan-inputs.json
    assert list(recorded(root)) == [OTHER]
    write_input(root, "- [constraint] New\n")
    commit_all(root)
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


def test_a_new_plan_replaces_what_an_earlier_one_got(m, tmp_path):
    root = project(tmp_path)
    write_inputs(root, {SPEC: {"applied": hashes(m, ITEMS[:1]), "kept": hashes(m, ITEMS[1:])}})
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
    state = state_file(root).read_bytes()
    for argv in (("status",), ("test", "--spec", SPEC, "--agent", "claude"), ("keep-plan", "--spec", SPEC),
                 ("start", "--spec", SPEC, "--phase", "plan", "--agent", "claude", "--model", "opus", "--reason", "x"),
                 ("finish", "--id", "1", "--status", "completed", "--summary", "x")):
        result = drive(m, root, *argv)
        assert (result.code, result.json["reason"]) == (3, "state-unreadable"), argv
        assert result.json["detail"].startswith("plan-inputs.json")
        assert ".specify/sdd-drive/" in result.json["error"] and "state.json" not in result.json["error"]
    assert inputs_file(root).read_bytes() == raw and state_file(root).read_bytes() == state
    assert drive(m, root, "clear").code == 0
    assert not inputs_file(root).exists() and status(m, root)["next"]["action"] == "start"


def test_clear_keeps_readable_plan_inputs(m, tmp_path):
    root = project(tmp_path, plan=True)
    write_inputs(root, {SPEC: {"applied": [], "kept": hashes(m, ITEMS)}})
    temporary = inputs_file(root).with_name(".plan-inputs.json.abc.tmp")
    temporary.write_bytes(b"x")
    before = inputs_file(root).read_bytes()
    assert drive(m, root, "clear").code == 0
    assert inputs_file(root).read_bytes() == before and not temporary.exists()
    assert status(m, root)["plan_inputs"] == []


# ======================================================== stop and keep-plan


def test_items_added_after_the_plan_stop_the_next_step_until_kept(m, tmp_path):
    root = project(tmp_path, plan=True)
    write_inputs(root, {SPEC: {"applied": hashes(m, ITEMS), "kept": []}})
    assert status(m, root)["next"]["action"] == "start"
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
    refused = start_step(m, root, SPEC, "tasks")
    assert (refused.code, refused.json["reason"], refused.json["plan_inputs"]) == (1, "plan-input", data["plan_inputs"])

    kept = drive(m, root, "keep-plan", "--spec", SPEC)
    assert (kept.code, kept.json) == (0, {"spec": SPEC, "kept": [new]})
    assert recorded(root)[SPEC] == {"applied": hashes(m, ITEMS), "kept": hashes(m, [new])}
    after = status(m, root)
    assert (after["plan_inputs"], after["next"]["action"], after["next"]["phase"]) == ([], "start", "tasks")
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
    assert (data["plan_inputs"], data["next"]["action"], data["next"]["phase"]) == ([], "start", "plan")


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
def test_a_problem_stops_the_next_step_and_shows_no_content(m, tmp_path, text, problem, plan):
    root = project(tmp_path, text, plan=plan)
    result = drive(m, root, "status")
    assert result.json["plan_inputs"] == [entry(problem=problem)]
    assert result.json["next"]["action"] == "plan-input"
    assert SECRET_VALUE not in result.text and "no label" not in result.text
    refused = start_step(m, root, SPEC, "tasks" if plan else "plan")
    assert (refused.json["reason"], refused.json["plan_inputs"]) == ("plan-input", [entry(problem=problem)])
    assert SECRET_VALUE not in refused.text and "no label" not in refused.text
    kept = drive(m, root, "keep-plan", "--spec", SPEC)
    assert (kept.code, kept.json["reason"], kept.json["problem"]) == (1, "plan-input-invalid", problem)
    assert not inputs_file(root).exists() and not state_file(root).exists()


def test_test_refuses_while_items_are_not_applied(m, tmp_path):
    root = project(tmp_path, plan=True, tasks=(1, 1))
    write_state(root, blank_state())
    refused = drive(m, root, "test", "--spec", SPEC, "--agent", "claude").json
    assert (refused["reason"], refused["plan_inputs"]) == ("plan-input", [entry(unapplied=ITEMS)])


def test_keep_plan_refusals(m, tmp_path):
    root = project(tmp_path, plan=True)
    assert drive(m, root, "keep-plan").json["reason"] == "usage"
    assert drive(m, root, "keep-plan", "--spec", "009-none").json["reason"] == "usage"
    write_state(root, blank_state(attempts=[attempt(1, phase="tasks", outcome=None)]))
    assert drive(m, root, "keep-plan", "--spec", SPEC).json["reason"] == "step-open"
    assert status(m, root)["next"]["action"] == "step-open"
    write_state(root, blank_state())
    with hold_lock(root):
        assert drive(m, root, "keep-plan", "--spec", SPEC).json["reason"] == "locked"
        assert status(m, root)["locked"] is True
    assert not inputs_file(root).exists()
    (root / ".specify" / "sdd-drive" / "mine.txt").write_bytes(b"x")
    assert drive(m, root, "keep-plan", "--spec", SPEC).json["reason"] == "conflict"


# ======================================================== a plan that did not pass


def end_plan(m, root: Path, outcome: str) -> None:
    """A plan of SPEC that wrote plan.md and ended without success; everything is committed."""
    if outcome == "abandoned":
        good_work(root, SPEC, "plan")
        record = read_state(root) if state_file(root).exists() else blank_state()
        record["attempts"] = [attempt(1, outcome="abandoned")]
        write_state(root, record)
    elif outcome == "failed":
        assert start_step(m, root, SPEC, "plan").code == 0
        good_work(root, SPEC, "plan")
        assert finish_step(m, root, *FAILED, status="failed").json["outcome"] == "failed"
    else:
        assert run_phase(m, root, SPEC, "plan", commit=False)["outcome"] == "verify-failed"
    commit_all(root)


@pytest.mark.parametrize("baseline", [[], [SPEC]])
@pytest.mark.parametrize("outcome", ["failed", "verify-failed", "abandoned"])
def test_a_plan_that_did_not_pass_is_done_again_without_listing_its_items(m, tmp_path, outcome, baseline):
    root = project(tmp_path)
    write_state(root, blank_state(baseline=baseline))
    end_plan(m, root, outcome)
    assert (root / "specs" / SPEC / "plan.md").is_file() and not inputs_file(root).exists()
    data = status(m, root)
    assert (data["plan_inputs"], data["next"]["action"]) == ([], "start")
    assert (data["next"]["phase"], data["next"]["retry"]) == ("plan", outcome)
    run_phase(m, root, SPEC, "plan")
    assert status(m, root)["next"]["phase"] == "tasks"
    assert recorded(root)[SPEC]["applied"] == hashes(m, ITEMS)


@pytest.mark.parametrize("outcome", ["failed", "verify-failed", "abandoned"])
def test_without_the_file_a_plan_that_did_not_pass_is_done_again_too(m, tmp_path, outcome):
    root = project(tmp_path, None)
    end_plan(m, root, outcome)
    data = status(m, root)
    assert (data["next"]["action"], data["next"]["phase"], data["next"]["retry"]) == ("start", "plan", outcome)


@pytest.mark.parametrize("outcome", ["failed", "verify-failed", "abandoned"])
def test_an_old_plan_that_did_not_pass_is_not_reopened_once_there_are_tasks(m, tmp_path, outcome):
    root = project(tmp_path, plan=True, tasks=(2, 0))
    write_state(root, blank_state(attempts=[attempt(1, outcome=outcome)]))
    data = status(m, root)
    assert data["plan_inputs"] == [entry(unapplied=ITEMS)]
    assert data["next"]["action"] == "plan-input"


def test_an_abandoned_new_plan_does_not_count_as_the_earlier_one(m, tmp_path):
    root = project(tmp_path)
    write_inputs(root, {SPEC: {"applied": hashes(m, ITEMS), "kept": []}})
    assert start_step(m, root, SPEC, "plan").code == 0
    assert recorded(root) == {}
    good_work(root, SPEC, "plan")
    commit_all(root)
    state = read_state(root)
    state["attempts"][-1].update(outcome="abandoned", ended_at=T1)
    write_state(root, state)
    data = status(m, root)
    assert (data["plan_inputs"], data["next"]["phase"], data["next"]["retry"]) == ([], "plan", "abandoned")
    assert recorded(root) == {}


def test_leftovers_are_only_told_when_the_next_step_can_start(m, tmp_path):
    root = project(tmp_path, plan=True)
    (root / "half-done.txt").write_bytes(b"x")
    write_state(root, blank_state(
        attempts=[attempt(1, phase="tasks", outcome="abandoned", worktree=m.worktree_fingerprint(root))]))
    data = status(m, root)
    assert (data["next"]["action"], data["dirty"], data["leftovers"]) == ("plan-input", ["half-done.txt"], False)
    assert drive(m, root, "keep-plan", "--spec", SPEC).code == 0
    data = status(m, root)
    assert (data["next"]["action"], data["next"]["phase"], data["leftovers"]) == ("start", "tasks", True)
