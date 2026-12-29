"""Unit tests for how home/skills/sdd-drive/scripts/sdd_drive.py uses specs/<name>/plan-input.md (spec 014).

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
    PASS_CMD, SECRET_VALUE, attempt, blank_state, calls, commit_all, drive, drive_env, drive_module, hash_of, head_of,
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
    view = run_phase(m, root, SPEC, "tasks").watched["attempts"][0]
    assert (view["outcome"], view["plan_input"]) == ("succeeded", None)
    assert not handover_file(root).exists()


@pytest.mark.parametrize("text", [None, "# Plan input\n", "no label\n", "- [constraint] Use " + SECRET_VALUE + "\n"])
def test_plan_input_is_empty_without_usable_items(m, tmp_path, text):
    root = project(tmp_path, text)
    result = run_phase(m, root, SPEC, "plan")
    assert result.watched["attempts"][0]["plan_input"] == []
    assert SECRET_VALUE not in result.text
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
