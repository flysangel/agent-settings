"""Structure and content tests for claude/skills/sdd-grill/.

The contract is specs/005-sdd-grill/contracts/skill.md, specs/014-tech-placement/contracts/skill.md for
technical content, and specs/015-document-checks/contracts/skill.md for governance rules, the sync report and
the quality checklist.
The two agents that run the skill are covered by specs/020-sdd-skills-agy/contracts/skills.md.
The checks look for key phrases and the order of sections; they prove that the required instructions are
present, not that Claude follows them.
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SKILL_DIR = REPO_ROOT / "claude" / "skills" / "sdd-grill"
SKILL_MD = SKILL_DIR / "SKILL.md"
README_MD = SKILL_DIR / "README.md"
SCRIPT = SKILL_DIR / "scripts" / "sdd_grill.py"

CJK = re.compile(r"[⺀-鿿가-힯豈-﫿＀-￯]")
ABSOLUTE_PATH = re.compile(r"(?<![\w$}\"'.-])(/home/|/Users/|/root/|/tmp/|/usr/|/etc/|~/|[A-Za-z]:\\)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def text(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def inline_metadata(script: str) -> dict:
    lines = script.split("\n")
    assert lines[0] == "# /// script"
    end = lines.index("# ///", 1)
    return tomllib.loads("\n".join(row[2:] for row in lines[1:end]))


# ------------------------------------------------------------------ script


def test_script_has_uv_inline_metadata():
    metadata = inline_metadata(text(SCRIPT))

    assert metadata["requires-python"] == ">=3.11"
    assert metadata["dependencies"] == []


def test_script_imports_only_the_standard_library():
    tree = ast.parse(text(SCRIPT))
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.add((node.module or "").split(".")[0])

    assert modules, "the script imports nothing?"
    assert modules <= set(sys.stdlib_module_names) | {"__future__"}, modules - set(sys.stdlib_module_names)


def test_script_loads_no_other_skill():
    script = text(SCRIPT)

    assert "spec_from_file_location" not in script
    assert "importlib" not in script
    for other in ("sdd_init", "sdd_update", "skills/sdd-"):
        assert other not in script


def test_script_runs_only_git():
    script = text(SCRIPT)

    assert re.findall(r'subprocess\.run\(\s*\[\s*"(\w+)"', script) == ["git"]


def test_script_is_english_without_paths_or_emails():
    script = text(SCRIPT)

    assert not CJK.search(script)
    assert not ABSOLUTE_PATH.search(script)
    assert not EMAIL.search(script)


# ------------------------------------------------------------- SKILL.md

CHECK = 'uv run "${CLAUDE_SKILL_DIR}/scripts/sdd_grill.py" check --agent <agent>'
SAVE = 'uv run "${CLAUDE_SKILL_DIR}/scripts/sdd_grill.py" save'
SAVE_DRAFT = SAVE + " --draft"
PLAN_INPUT = 'uv run "${CLAUDE_SKILL_DIR}/scripts/sdd_grill.py" plan-input'
VERIFY = 'uv run "${CLAUDE_SKILL_DIR}/scripts/sdd_grill.py" verify'
FOCUS = 'uv run "${CLAUDE_SKILL_DIR}/scripts/sdd_grill.py" focus'
CLEAR = 'uv run "${CLAUDE_SKILL_DIR}/scripts/sdd_grill.py" clear'

# The second-level headings of SKILL.md, in order.
DIFFERENCES = "Agent differences"
START = "Start"
RESUME = "Resume"
RULES = "Rules for questioning"
ORDER = "Order of the discussion"
SAVING = "Saving progress"
SUMMARY = "Summary and confirmation"
GENERATE = "Generating the documents"
FAILURE = "When something fails"
FINISH = "Finishing"


def split_frontmatter(content: str) -> tuple[dict[str, str], str]:
    lines = content.split("\n")
    assert lines[0] == "---"
    end = lines.index("---", 1)
    fields = {}
    for row in lines[1:end]:
        key, _, value = row.partition(":")
        fields[key.strip()] = value.strip()
    return fields, "\n".join(lines[end + 1 :])


def body() -> str:
    return split_frontmatter(text(SKILL_MD))[1]


def sections() -> dict[str, str]:
    """Second-level heading -> its text (lowercased, with lines joined), in document order."""
    result: dict[str, list[str]] = {}
    current = None
    for line in body().split("\n"):
        if line.startswith("## "):
            current = line[3:].strip()
            assert current not in result, f"duplicate heading {current}"
            result[current] = []
        elif current is not None:
            result[current].append(line)
    return {name: " ".join(" ".join(lines).split()).lower() for name, lines in result.items()}


def section(name: str) -> str:
    found = sections()
    assert name in found, f"SKILL.md has no '## {name}' section; it has {list(found)}"
    return found[name]


def has_all(haystack: str, *needles: str) -> None:
    for needle in needles:
        assert needle.lower() in haystack, f"missing: {needle!r}"


def has_any(haystack: str, *needles: str) -> None:
    assert any(n.lower() in haystack for n in needles), f"none of {needles!r}"


def test_skill_frontmatter():
    fields, _ = split_frontmatter(text(SKILL_MD))

    assert sorted(fields) == ["argument-hint", "description", "name"]
    assert fields["name"] == "sdd-grill"
    assert fields["argument-hint"] == '"<requirement description>"'
    description = fields["description"].strip('"')
    assert description and not CJK.search(description)
    lowered = description.lower()
    has_all(lowered, "one decision at a time", "constitution", "spec", "spec kit")
    has_all(lowered, "use when", "not for")
    has_any(lowered, "new project", "new requirement")
    has_any(lowered, "unclear", "unsure", "undecided")
    has_any(lowered, "technology choice", "technology choices")
    has_any(lowered, "implementing an existing spec", "implement an existing spec")


def test_skill_body_is_english_without_paths_or_emails():
    content = body()

    assert not CJK.search(content)
    assert not ABSOLUTE_PATH.search(content)
    assert not EMAIL.search(content)


def test_skill_sections_are_in_order():
    names = list(sections())
    expected = [START, RESUME, RULES, ORDER, SAVING, SUMMARY, GENERATE, FAILURE, FINISH]
    present = [n for n in names if n in expected]

    assert present == [n for n in expected if n in present]
    for name in (START, RULES, ORDER, SAVING):
        assert name in present, name


def test_start_asks_for_a_requirement_first():
    start = section(START)

    has_all(start, "requirement")
    has_any(start, "no requirement", "without a requirement", "did not give a requirement")
    has_any(start, "do nothing else", "nothing else until")


def test_check_runs_before_any_question():
    content = body()

    assert CHECK in content
    first_check = content.index(CHECK)
    assert first_check < content.index("question tool")
    assert first_check < content.index("## " + RULES)
    assert CHECK.lower() in section(START)


def test_start_handles_exit_code_3():
    start = section(START)

    has_all(start, "exit code 3", '"missing"', '"incomplete"', "/sdd-init", ".specify/", "`missing`", "stop")
    has_any(start, "do not run `/sdd-init` yourself", "never run `/sdd-init` yourself", "do not run /sdd-init yourself")
    has_any(start, "speckit-*")
    has_any(start, "do not create or change", "never create or change", "do not create or modify")
    has_any(start, "`uv` is not installed", "`uv` is missing", "uv is not installed", "`uv` is not available")


def test_start_handles_conflict_and_unreadable_progress():
    start = section(START)

    has_all(start, '"conflict"', '"unreadable"', "clear")


def test_unreadable_progress_may_hold_a_secret_and_is_never_opened():
    """check reports a progress that looks like it holds a secret as unreadable; its content must stay out."""
    start = section(START)
    bullet = start[start.index('`"unreadable"`'):start.index('`"present"`')]

    has_all(bullet, "secret", "clear", "/sdd-grill")
    has_any(bullet, "do not open", "never open", "must not open")
    # Starting over deletes the file: the maintainer is told before they choose.
    has_any(bullet, "deletes the file", "deletes that file", "removes the file")
    has_any(bullet, "remove", "repair", "fix")


def test_rules_for_questioning():
    rules = section(RULES)

    # FR-004: find out what the project already says.
    has_all(rules, "constitution", "readme")
    has_any(rules, "do not ask", "don't ask", "instead of asking")
    # FR-002: questions come from the requirement and the project, no fixed list.
    has_any(rules, "fixed list", "fixed set", "question bank", "checklist of questions")
    # FR-003
    has_all(rules, "question tool", "one question", "recommend", "first option", "reason")
    has_all(rules, ASKING)
    # FR-005
    has_any(rules, "vague", "ambiguous")
    # FR-006
    has_any(rules, "contradict", "conflicts with an earlier")
    has_all(rules, "both sides")
    has_any(rules, "amend the principle", "change the principle", "revise the principle")
    # FR-008, as replaced by 014 (see the tests for technical content)
    has_all(rules, "`technical`")
    has_any(rules, "technology", "framework", "database")
    # FR-009
    has_any(rules, "secret", "password")
    has_any(rules, "never record", "do not record", "not record")
    # US3-2
    has_any(rules, "wants to stop", "asks to stop", "wants to end")
    has_all(rules, "summary")


def test_order_of_the_discussion():
    order = section(ORDER)

    principles = order.index("principles")
    feature_list = order.index("feature list")
    each = order.index("one feature at a time")
    assert principles < feature_list < each
    has_all(order, "depend", "scenario", "scope", "edge case")
    has_all(order, '"principles"', '"features"', '"feature"', '"summary"')
    # Item 16 and FR-020: the conversation follows the maintainer's settings; the documents follow the project.
    has_all(order, "talk with the maintainer", "existing documents", "traditional chinese", "must", "should")


def test_saving_progress():
    saving = section(SAVING)

    assert SAVE.lower() in saving
    has_all(saving, "stdin", "after every decision")
    has_any(saving, "fix", "correct")
    has_any(saving, "retry", "try again", "save again")
    has_all(saving, "secret", ".specify/sdd-grill/")
    has_any(saving, "only through `save`", "only through save", "only with `save`")


def test_summary_and_confirmation():
    summary = section(SUMMARY)

    has_all(summary, "decided", "deferred", "reason", "technical content", "order", "depend")
    has_all(summary, "one question", "confirm", "again")
    has_any(summary, "do not write or change", "must not write or change", "nothing is written to")
    has_all(summary, "constitution", "spec")


def test_generating_the_documents():
    generate = section(GENERATE)

    has_all(generate, '"confirmed"', "using a `speckit-*` skill", "speckit-constitution", "speckit-specify")
    has_all(generate, "`keep`", "spec_dir", "assumptions", "one at a time", "clarif")
    has_any(generate, "do not infer", "not to infer", "must not infer")
    has_any(generate, "remove", "delete")
    has_all(generate, "ask the maintainer")
    has_any(generate, "never write the constitution or a spec by hand", "do not write the constitution or a spec by hand")
    has_any(generate, "never choose", "do not choose")
    has_all(generate, "number", "feature.json", "focus")
    assert generate.index("speckit-constitution") < generate.index("speckit-specify")


def constitution_step(generate: str) -> str:
    return generate[generate.index("**the constitution**") : generate.index("**the specs**")]


def test_constitution_step_compares_in_both_directions():
    step = constitution_step(section(GENERATE))

    # Confirmed rules missing from the file: Spec Kit applies them, never the reader by hand.
    has_any(step, "must appear in it", "must all appear", "every confirmed principle")
    has_all(step, "missing", "when something fails")
    has_any(step, "by hand")
    assert step.count("speckit-constitution") >= 2
    # Rules without a basis: removed, or kept with consent and recorded so later comparisons agree.
    has_any(step, "remove any rule", "remove rules")
    has_all(step, "in the progress", "`keep`")


def test_going_back_to_discussing_only_before_any_document():
    generate = section(GENERATE)
    change = generate[generate.index("wants to change a decision after the summary was confirmed") :]

    has_all(change, '"discussing"', "nothing generated yet", "the constitution or a spec has been generated")
    has_all(change, "do not go back to", "baseline", "start over")
    assert change.index("nothing generated yet") < change.index("do not go back to")


def test_failure_keeps_the_progress_and_writes_nothing_more():
    failure = section(FAILURE)

    has_all(failure, "generated", "not generated", "progress", "stop", "verify", "focus", "clear")
    has_any(failure, "do not write the missing", "never write the missing", "do not fill in")
    has_any(failure, "do not delete", "never delete")


def test_failure_gives_a_way_out_of_failures_that_stay():
    failure = section(FAILURE)

    has_all(failure, "existing-spec-changed", "constitution-changed", "spec-missing", "lost its `spec.md`")
    has_all(failure, "restore", "start over", "/sdd-grill")
    has_any(failure, "go away by themselves", "go away on their own")
    assert failure.index("go away by themselves") < failure.index("existing-spec-changed")


def test_finishing():
    finish = section(FINISH)

    commands = [command.lower() for command in (PLAN_INPUT, VERIFY, FOCUS, CLEAR)]
    has_all(finish, *commands)
    positions = [finish.index(command) for command in commands]
    assert positions == sorted(positions)
    has_all(finish, "feature_directory", "feature.json", "/sdd-drive", "/speckit-plan", "depend", "order")
    has_all(finish, "stop", "plan", "tasks", "implement", "push")
    has_any(finish, "do not push", "never push")
    has_any(finish, "do not start", "never start")


def test_finishing_without_any_new_spec():
    finish = section(FINISH)
    without = finish[finish.index("when `feature_directory` is `null`") :]

    has_all(without, "no spec was generated", "left as it was", "created or amended", "/sdd-grill")
    has_any(without, "do not suggest `/sdd-drive`", "not suggest `/sdd-drive`")
    assert finish.index("when `feature_directory` is a folder") < finish.index("when `feature_directory` is `null`")


def test_order_allows_a_batch_without_features():
    order = section(ORDER)

    has_all(order, "`features` stays empty", "skip stage 3", "nothing to generate")


def test_summary_comes_before_generating_and_check_before_questions():
    content = body()

    assert content.index("## " + SUMMARY) < content.index("## " + GENERATE)
    assert content.index(CHECK) < content.index("## " + RULES)
    finishing = content.index("## " + FINISH)
    assert content.index(VERIFY, finishing) < content.index(FOCUS, finishing) < content.index(CLEAR, finishing)


def test_skill_never_edits_feature_json_itself():
    generate = section(GENERATE)

    has_any(
        generate,
        "never edit `.specify/feature.json` yourself",
        "do not edit `.specify/feature.json` yourself",
        "do not change `.specify/feature.json` yourself",
    )


def test_resume():
    resume = section(RESUME)

    has_all(resume, '"present"', "decided", "`changed`", "one question", "start over", CLEAR)
    has_all(resume, "constitution", "specs", "head")
    has_all(resume, "`stage`", "`current_feature`")
    has_any(resume, "do not ask about it again", "do not ask again", "never ask again", "do not ask about them again")
    has_all(resume, '"confirmed"', "not generated")
    has_any(resume, "do not reopen", "without reopening", "not reopen")


def confirmed_branch(resume: str) -> str:
    start = resume.index('if the `phase` is `"confirmed"`')
    return resume[start:]


def test_resume_confirmed_can_start_over_and_keeps_the_documents():
    confirmed = confirmed_branch(section(RESUME))

    has_all(confirmed, "verify", "continue", "start over", "stop", CLEAR, "unexpected")
    has_any(confirmed, "do not delete or undo", "never delete", "do not delete")
    has_all(confirmed, "step 5 of \"start\"")
    has_any(confirmed, "numbered after them", "after the existing ones")


def test_resume_confirmed_checks_a_written_constitution_again():
    confirmed = confirmed_branch(section(RESUME))

    has_all(confirmed, "did not report `constitution-not-written`", "rule by rule", "step 2 of \"generating the documents\"")
    assert confirmed.index("rule by rule") < confirmed.index("not generated yet; if none are missing")


def test_resume_confirmed_applies_missing_rules_and_asks_about_hand_edits():
    confirmed = confirmed_branch(section(RESUME))
    cont = confirmed[confirmed.index("**continue**") : confirmed.index("**start over**")]

    has_all(cont, "both directions", "missing", "speckit-constitution")
    has_any(cont, "never add them by hand", "not by hand", "do not add them by hand")
    has_all(cont, "`changed` includes `constitution`", "maintainer's own edit", "one question per rule")
    has_any(cont, "do not remove it on your own", "never remove it on your own", "do not remove them on your own")
    has_all(cont, "`changed` does not include `constitution`")


def test_resume_confirmed_does_not_continue_over_lasting_failures():
    confirmed = confirmed_branch(section(RESUME))

    has_all(confirmed, "existing-spec-changed", "constitution-changed", "lost its `spec.md`")
    has_all(confirmed, "do not continue generating", "restore")


def test_resume_comes_after_start_and_before_the_rules():
    content = body()

    assert content.index("## " + START) < content.index("## " + RESUME) < content.index("## " + RULES)


def test_all_sections_are_present():
    names = list(sections())

    for name in (START, RESUME, RULES, ORDER, SAVING, SUMMARY, GENERATE, FAILURE, FINISH):
        assert name in names, name


def test_existing_project_instructions():
    rules, order, generate = section(RULES), section(ORDER), section(GENERATE)

    # Item 11 and US4-2: existing decisions are not asked again; conflicts with the constitution go to the maintainer.
    has_all(rules, "existing", "constitution", "specs")
    has_any(rules, "count as decided", "are already decided")
    has_any(rules, "amend the principle", "revise the principle")
    # Item 15: only conflicts and additions; keep or amend.
    has_all(order, "already has a constitution", "conflict")
    has_any(order, '"keep"', "`keep`")
    has_any(order, '"amend"', "`amend`")
    has_any(order, "only deal with", "only handle")
    has_all(order, "existing spec", "specs/")
    # Items 23 and 24: the constitution only changes when amended; existing specs are never overwritten.
    has_all(generate, "existing spec")
    has_any(generate, "never overwrite", "never overwritten", "do not overwrite", "not overwritten")
    has_any(generate, "after the existing ones", "after existing specs")


# ------------------------------------- technical content (014 contracts/skill.md)


def technical_rule() -> str:
    rules = section(RULES)
    return rules[rules.index("**record technical content") : rules.index("**never record secrets")]


def test_technical_content_is_classified():
    has_all(technical_rule(), "must be followed", "preference", "without an answer", "is not a constraint")


def test_only_the_scope_of_a_constraint_is_asked():
    rule = technical_rule()

    has_all(rule, "already said where a constraint applies, do not ask", "ask one question", "never ask about it")
    has_all(rule, "the whole project, or only this feature", "do not discuss or recommend")


def test_project_constraints_become_principles():
    rule = technical_rule()

    has_all(rule, "`constitution.principles`", "`principle`", '`"amend"`', "handle it as a contradiction")
    has_all(rule, "already covers it", "do not record it")


def test_open_technical_questions_are_not_deferred():
    has_all(section(RULES), "`deferred` is only for matters that are not technical", "batch without features")
    has_all(section(ORDER), "move them from `technical` to `deferred`", "not be saved in any file")


def test_summary_lists_technical_content_with_its_destination():
    has_all(section(SUMMARY), "whether it is a constraint", "which principle", "the plan of which features")


def test_specs_are_generated_without_technical_content():
    generate = section(GENERATE)

    has_all(generate, "do not pass any item of `technical`", "nor list it as left for the plan")
    has_all(generate, "remove any technical content from the spec")
    has_all(generate, "never write or edit a `plan-input.md` yourself")


def test_plan_input_conflict_overwrites_nothing():
    has_all(section(FINISH), "`conflicts`", "report those paths", "when something fails")
    has_all(section(FAILURE), "plan-input.md", "do not overwrite or delete it", "move it out")


def test_plan_input_failure_of_verify_is_explained_and_resumable():
    has_all(section(FINISH), "| `plan-input` |")
    confirmed = confirmed_branch(section(RESUME))
    interrupted = confirmed[: confirmed.index("any other failure")]
    has_all(interrupted, "`plan-input`")


def test_finishing_lists_what_each_spec_hands_to_its_plan():
    has_all(section(FINISH), "`plan_input`", "uses each `plan-input.md` automatically", "`plan-input.md` as input")


def test_finishing_lists_two_next_steps_and_starts_neither():
    finish = section(FINISH)
    split = finish.index("when `feature_directory` is `null`")
    report, without = finish[finish.index("when `feature_directory` is a folder") : split], finish[split:]

    has_all(report, "maintainer decides", "types `/sdd-drive` themselves", 'orca\'s "project supervisor"')
    has_all(report, "needs orca and that bot", "without them, choose the first")
    has_all(report, "start neither", "do not run `/sdd-drive`", "do not start or contact the bot")
    has_all(without, 'do not suggest `/sdd-drive`, the "project supervisor"')


def test_progress_fields_are_schema_2():
    saving = section(SAVING)

    has_all(saving, "| `schema` | `2` |")
    for field in ("item", "constraint", "scope", "principle", "features"):
        has_all(saving, f"| `technical[].{field}` |")
    assert "for_plan" not in text(SKILL_MD)


def test_resume_shows_technical_content_and_keeps_its_scope():
    has_all(section(RESUME), "`technical` items", "scope of technical items", "`scope` is `null`")


def test_secrets_rule_covers_technical_content():
    rules = section(RULES)

    has_all(rules[rules.index("**never record secrets") :], "`technical` included")


# ------------------ governance rules and sync report (015 contracts/skill.md)


def governance_rule() -> str:
    summary = section(SUMMARY)
    return summary[summary.index("**check the governance rules") : summary.index("then present the summary")]


def test_missing_governance_rules_are_checked_before_the_summary():
    rule = governance_rule()

    has_all(rule, '`"create"` or `"amend"`', "amendment procedure", "versioning policy", "compliance review")
    has_all(rule, "by meaning", "existing constitution", '`"keep"`', "skip this check")


def test_suggested_governance_rules_are_drafted_from_spec_kit():
    has_all(
        governance_rule(),
        "`speckit-constitution/skill.md` in your spec kit skill folder",
        ".specify/templates/constitution-template.md",
        "only the missing ones",
        "do not ask about them separately",
    )


def test_order_does_not_ask_about_missing_governance_rules():
    has_all(section(ORDER), "do not ask about governance rules that are merely missing")


def test_summary_marks_suggested_governance_rules():
    summary = section(SUMMARY)

    has_all(summary, "**suggested governance rules**", "marked as suggestions", "confirming the summary accepts them")


def test_suggested_governance_rules_are_saved_only_once_decided():
    rule = governance_rule()

    has_all(rule, "do not save a suggestion before it is confirmed", "`constitution.governance` at once")
    has_all(rule, "rejects", "do not offer it again in this conversation")
    generate = section(GENERATE)
    confirm = generate[: generate.index("**the constitution**")]
    has_all(confirm, "in the same save", "still suggested", "`constitution.governance`")


def test_confirmed_suggestions_have_a_basis():
    has_all(constitution_step(section(GENERATE)), "confirmed as suggestions", "have a basis")


def test_sync_report_is_shown_then_removed():
    step = constitution_step(section(GENERATE))

    has_all(step, "after every `speckit-constitution` run", "sync impact report", "in full", "only that comment")
    has_all(step, "version line", "before any commit")
    assert step.index("show it to the maintainer in full") < step.index("only that comment") < step.index("rule by rule")
    assert "the sync report comment) is not a rule" not in step


def test_sync_report_failure_of_verify_is_repaired():
    finish = section(FINISH)

    has_all(finish, "| `sync-report` |", "other than `sync-report`", "run `verify` again")
    has_all(section(FAILURE), "other than `sync-report`")
    confirmed = confirmed_branch(section(RESUME))
    has_all(confirmed, "`sync-report`", "run `verify` again")
    assert confirmed.index("`sync-report`") < confirmed.index("any other failure")


def test_final_report_lists_the_sync_report():
    finish = section(FINISH)
    split = finish.index("when `feature_directory` is `null`")

    has_all(finish[:split], "main points of the sync report")
    has_all(finish[split:], "main points of the sync report")


# ----------------------------------- quality checklist (015 contracts/skill.md)


def quality_rule() -> str:
    generate = section(GENERATE)
    return generate[generate.index("- if you changed the spec, its quality checklist") : generate.index("4. **then go to")]


def test_changed_spec_gets_its_quality_checklist_rechecked():
    rule = quality_rule()

    has_all(rule, "`checklists/requirements.md`", "every item", "final version", "before moving to the next feature")
    has_all(rule, "re-validate spec quality checklist", "`speckit-clarify/skill.md` in your spec kit skill folder")
    has_all(rule, "only toggle the markers whose state changed", "change nothing else")
    generate = section(GENERATE)
    assert generate.index("compare it with the summary. spec kit fills in") < generate.index(rule)
    assert generate.index("remove any technical content from the spec") < generate.index(rule)


def test_quality_recheck_has_limits():
    rule = quality_rule()

    has_all(rule, "do not change the spec again", "if you did not change the spec, do not re-check")
    has_all(rule, "never invoke `speckit-specify` or `speckit-clarify` just for this", "do not create it")


def test_allowed_manual_edits_include_the_quality_markers():
    generate = section(GENERATE)

    has_all(generate[generate.index("the only edits you make yourself") :], "toggling the markers")


def test_resume_confirmed_repeats_the_check_of_the_last_recorded_spec():
    confirmed = confirmed_branch(section(RESUME))
    cont = confirmed[confirmed.index("**continue**") : confirmed.index("**start over**")]

    has_all(cont, "last recorded spec", "for that spec only", "repeat the comparison", "quality checklist once")
    has_all(cont, "even if you change nothing")
    assert cont.index("last recorded spec") < cont.index("not generated yet; if none are missing")


def test_final_report_lists_open_quality_items():
    finish = section(FINISH)
    report = finish[finish.index("when `feature_directory` is a folder") : finish.index("when `feature_directory` is `null`")]

    has_all(report, "items that still fail", "`open`", "`quality`", "`/sdd-drive` will stop before implementing")
    has_all(report, "when `quality` is `null`", "no readable quality checklist", "never affects `ok`")


# ------------------------------- two agents (020 contracts/skills.md)

ASKING = (
    "Ask one question at a time, with your recommendation. When the question tool does not exist, is denied, fails or "
    "returns an empty answer, ask the same question in plain text, in the same form, and wait. An empty answer is not "
    "an answer: never treat it as consent, confirmation or acceptance of the recommendation."
)
AGENT_ONLY = (
    "AskUserQuestion", "ask_question", "SendMessage", "send_message", "invoke_subagent", "run_command",
    ".claude/skills/", ".agents/skills/", "Skill tool ", "Agent tool", "Bash tool",
)
MODEL_NAMES = re.compile(r"\b(opus|sonnet|haiku|flash_lite|flash|gemini[\w.-]*)\b|`pro`", re.IGNORECASE)


def difference_rows() -> dict[str, tuple[str, str]]:
    block = body().split("## " + DIFFERENCES + "\n", 1)[1].split("\n## ", 1)[0]
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in block.split("\n") if line.startswith("|")]
    assert rows[0] == ["Item", "Claude", "agy"]
    return {row[0]: (row[1], row[2]) for row in rows[2:]}


def outside_differences() -> str:
    before, after = body().split("## " + DIFFERENCES + "\n", 1)
    return before + after[after.index("\n## ") :]


def test_agent_differences_come_first():
    assert list(sections())[0] == DIFFERENCES
    has_all(section(DIFFERENCES), "column of the agent that is running this skill")


def test_agent_differences_table():
    rows = difference_rows()

    assert list(rows) == [
        "`--agent` value", "Asking a question", "Using a `speckit-*` skill", "Your Spec Kit skill folder",
        "Saving progress",
    ]
    assert rows["`--agent` value"] == ("`claude`", "`agy`")
    claude, agy = rows["Asking a question"]
    assert claude == "`AskUserQuestion`"
    has_all(agy.lower(), "`ask_question`", "one question per call", "starting with `(recommended)`", "option text")
    claude, agy = rows["Using a `speckit-*` skill"]
    assert "Skill tool" in claude
    has_all(agy.lower(), ".agents/skills/<name>/skill.md", "in full", "user input")
    assert rows["Your Spec Kit skill folder"] == ("`.claude/skills/`", "`.agents/skills/`")
    claude, agy = rows["Saving progress"]
    has_all(claude.lower(), "`save`", "here-document")
    has_all(agy.lower(), ".specify/sdd-grill/draft.json", "file writing tool", "`save --draft`")


def test_agent_specific_names_stay_in_the_table():
    rest = outside_differences()

    for name in AGENT_ONLY:
        assert name not in rest, name
    assert not MODEL_NAMES.search(rest)


def test_every_check_passes_the_agent():
    content = text(SKILL_MD)

    assert not re.findall(r'sdd_grill\.py" check(?! --agent <agent>)', content)
    assert "| `check --agent <agent>` |" in content


def test_asking_paragraph_is_word_for_word():
    assert ASKING in " ".join(body().split())


def test_agent_missing_stops_without_repairing():
    start = section(START)
    bullet = start[start.index('`"agent-missing"`') : start.index('`"speckit-incomplete"`')]

    has_all(bullet, "`missing`", "ask the maintainer to run `/sdd-update`", "do not run `/sdd-update` yourself")
    has_all(bullet, "do not copy", "read its skills instead")
    has_all(start, "in all these cases stop there")


def test_saving_with_a_draft_file():
    saving = section(SAVING)

    has_all(saving, SAVE_DRAFT, ".specify/sdd-grill/draft.json", "here-document", "write it again")


# ------------------------------------------------------- folder and README


def test_folder_holds_exactly_three_files():
    files = sorted(
        p.relative_to(SKILL_DIR).as_posix()
        for p in SKILL_DIR.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    )

    assert files == ["README.md", "SKILL.md", "scripts/sdd_grill.py"]


def test_files_use_lf_line_endings():
    for path in (SKILL_MD, README_MD, SCRIPT):
        data = path.read_bytes()
        assert b"\r" not in data, path.name
        assert data.endswith(b"\n"), path.name


def test_readme_is_traditional_chinese_without_paths_or_emails():
    readme = text(README_MD)

    assert len(CJK.findall(readme)) > 200
    assert not ABSOLUTE_PATH.search(readme)
    assert not EMAIL.search(readme)


def test_readme_covers_usage_and_prerequisites():
    readme = text(README_MD)

    for needle in ("/sdd-grill", "Spec Kit", "/sdd-init", "uv", "git"):
        assert needle in readme, needle
    assert "主動" in readme  # Claude may use it on its own
    assert "非必要" in readme or "不是必要" in readme  # git is optional


def test_readme_covers_the_flow():
    readme = text(README_MD)

    principles, features, each = readme.index("原則"), readme.index("功能清單"), readme.index("逐一")
    assert principles < features < each
    for needle in ("確認", "speckit-constitution", "speckit-specify", "/sdd-drive"):
        assert needle in readme, needle


def test_readme_covers_both_agents_and_the_next_steps():
    readme = text(README_MD)

    for needle in ("agy", "換另一家", "接續", "draft.json", "save --draft", "/sdd-drive", "Project Supervisor"):
        assert needle in readme, needle


def test_readme_covers_governance_rules_and_the_sync_report():
    readme = text(README_MD)

    for needle in ("修訂程序", "版本規則", "遵循檢查", "建議值", "同步報告", "Sync Impact Report"):
        assert needle in readme, needle


def test_readme_covers_the_quality_checklist():
    readme = text(README_MD)

    for needle in ("重新檢查品質", "checklists/requirements.md", "仍不通過的項目"):
        assert needle in readme, needle


def test_readme_covers_the_progress():
    readme = text(README_MD)

    for needle in (".specify/sdd-grill/", ".gitignore", "清除", "保留", "機密", "HEAD", "未 commit"):
        assert needle in readme, needle


def test_readme_covers_feature_json_and_what_it_never_does():
    readme = text(README_MD)

    for needle in (".specify/feature.json", "編號最小", "不做的事", "覆蓋", "plan"):
        assert needle in readme, needle
