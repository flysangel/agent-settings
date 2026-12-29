"""specs/<name>/plan-input.md: the format functions sdd-grill shares with sdd-rebuild and sdd-drive (014)."""

from __future__ import annotations

import hashlib
import os

import pytest

from conftest import write_tree

RULE = {"constraint": True, "text": "只使用標準函式庫"}
WISH = {"constraint": False, "text": "偏好單一執行檔"}


def fake_secret() -> str:
    # Put together at run time, so that the repository holds nothing that looks like a secret.
    return "pass" + "word" + ": " + "x" * 8


def parse(module, text: str):
    return module.parse_plan_input(text.encode("utf-8"))


def test_render_is_the_contract_text(sdd_grill):
    assert sdd_grill.render_plan_input([WISH, RULE]) == (
        '<!-- Created by sdd-grill or sdd-rebuild; you may edit it. One item per line: "- [constraint] ..." must be'
        " followed by\n"
        'the plan, "- [not-a-constraint] ..." is only for its reference. Never write secret values here. -->\n'
        "\n# Plan input\n\n"
        "- [constraint] 只使用標準函式庫\n"
        "- [not-a-constraint] 偏好單一執行檔\n"
    )


@pytest.mark.parametrize("text", ["plain", "# hash", "- [constraint] nested", "<!-- open", "a  b", "[x] --> y", "\ufeffbom"])
def test_what_is_rendered_parses_back(sdd_grill, text):
    items = [{"constraint": True, "text": text}, {"constraint": False, "text": text}]
    assert parse(sdd_grill, sdd_grill.render_plan_input(items)) == (items, None)


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
@pytest.mark.parametrize("bom", ["", "\ufeff"])
def test_line_endings_and_bom(sdd_grill, newline, bom):
    text = bom + sdd_grill.render_plan_input([RULE, WISH]).replace("\n", newline)
    assert parse(sdd_grill, text) == ([RULE, WISH], None)


def test_accepted_forms(sdd_grill):
    text = (
        "# Title\n<!-- one line -->\n* [Constraint]  first  \n  goes on\n    and on\n"
        "- [NOT-A-CONSTRAINT] second\n<!-- two\nlines: anything\n-->\n- [constraint] first goes on and on\n"
    )
    assert parse(sdd_grill, text) == (
        [{"constraint": True, "text": "first goes on and on"}, {"constraint": False, "text": "second"}], None)


def test_comments_and_continuation_lines_that_hide_nothing(sdd_grill):
    text = (
        "<!-- a --> <!-- b -->  \n<!-- two\nlines --> <!-- c -->\n<!-- - [constraint] commented out -->\n"
        "- [constraint] first\n  - goes on\n  [constraint] and on\n"
    )
    assert parse(sdd_grill, text) == ([{"constraint": True, "text": "first - goes on [constraint] and on"}], None)


@pytest.mark.parametrize("text", ["", "\n \n", "# Plan input\n", "<!-- nothing -->\n"])
def test_no_items_is_not_a_problem(sdd_grill, text):
    assert parse(sdd_grill, text) == ([], None)


@pytest.mark.parametrize("text, line", [
    ("- [constraint] ok\n- no label\n", 2),
    ("- [constraint]\n", 1),
    ("- [constraint]   \n", 1),
    ("- [other] text\n", 1),
    ("plain text\n", 1),
    ("- [constraint] ok\n\n  not right below\n", 3),
    ("- [constraint] ok\n one space\n", 2),
    ("# t\n<!-- never\nclosed\n", 2),
    ("- [constraint] ok\n  - [constraint] nested\n", 2),
    ("- [constraint] ok\n  goes on\n    * [Not-A-Constraint] nested\n", 3),
    ("- [constraint] ok\n  - [constraint]\n", 2),
    ("- [constraint] ok\n\t- [constraint] nested\n", 2),
    ("<!-- note --> - [constraint] hidden\n", 1),
    ("<!-- two\nlines --> - [not-a-constraint] hidden\n", 2),
    ("<!-- a --><!-- b --> - [constraint] hidden\n", 1),
    ("<!-- a --> <!-- b\n--> text\n", 2),
    ("<!-- a --> <!-- never\nclosed\n", 1),
])
def test_line_problem(sdd_grill, text, line):
    assert parse(sdd_grill, text) == ([], {"code": "line", "line": line})


def test_secret_comes_before_a_bad_line(sdd_grill):
    assert parse(sdd_grill, f"bad\n<!--\n{fake_secret()}\n-->\n") == ([], {"code": "secret", "line": 3})


def test_secret_split_over_two_lines_of_an_item(sdd_grill):
    name, value = fake_secret().split(" ")
    assert parse(sdd_grill, f"bad\n- [constraint] use {name}\n  {value}\n") == ([], {"code": "secret", "line": 2})


def test_encoding_problem(sdd_grill):
    assert sdd_grill.parse_plan_input(b"- [constraint] \xff\n") == ([], {"code": "encoding", "line": None})


def test_hash_covers_label_and_text(sdd_grill):
    assert sdd_grill.plan_item_hash(RULE) == (
        "sha256:" + hashlib.sha256("constraint\n只使用標準函式庫".encode("utf-8")).hexdigest())
    assert sdd_grill.plan_item_hash({**WISH, "text": RULE["text"]}) == (
        "sha256:" + hashlib.sha256("not-a-constraint\n只使用標準函式庫".encode("utf-8")).hexdigest())


def test_read_missing_directory_and_link(sdd_grill, tmp_path):
    assert sdd_grill.read_plan_input(tmp_path) == ([], None)
    (tmp_path / "a" / "plan-input.md").mkdir(parents=True)
    assert sdd_grill.read_plan_input(tmp_path / "a") == ([], {"code": "not-regular", "line": None})
    if os.name != "nt":
        (tmp_path / "b").mkdir()
        (tmp_path / "b" / "plan-input.md").symlink_to(tmp_path / "nowhere")
        assert sdd_grill.read_plan_input(tmp_path / "b") == ([], {"code": "not-regular", "line": None})


def test_failures(sdd_grill, tmp_path):
    good = sdd_grill.render_plan_input([RULE, WISH])
    secret = fake_secret()
    write_tree(tmp_path, {
        "specs/001-a/plan-input.md": good,
        "specs/002-b/plan-input.md": good,
        "specs/003-c/spec.md": "x",
        "specs/004-d/plan-input.md": f"- [constraint] {secret}\n",
        "specs/005-e/spec.md": "x",
        "specs/006-f/plan-input.md": good,
    })
    failures = sdd_grill.plan_input_failures(tmp_path, [
        ("specs/001-a", [WISH, RULE]), ("specs/002-b", [RULE]), ("specs/003-c", [RULE]),
        ("specs/004-d", [RULE]), ("specs/005-e", []), ("specs/006-f", []),
    ])
    assert [f["detail"].split("/")[1] for f in failures] == ["002-b", "003-c", "004-d", "006-f"]
    assert {f["check"] for f in failures} == {"plan-input"}
    assert "does not exist" in failures[1]["detail"] and "line 1" in failures[2]["detail"]
    assert secret not in str(failures) and RULE["text"] not in str(failures)


def test_write_then_repeat(sdd_grill, tmp_path):
    write_tree(tmp_path, {"specs/001-a/spec.md": "x", "specs/002-b/spec.md": "x"})
    pairs = [("specs/001-a", [WISH, RULE]), ("specs/002-b", [])]
    path = "specs/001-a/plan-input.md"
    assert sdd_grill.write_plan_inputs(tmp_path, pairs) == {"written": [path], "unchanged": [], "conflicts": []}
    assert (tmp_path / path).read_bytes() == sdd_grill.render_plan_input([RULE, WISH]).encode("utf-8")
    assert not (tmp_path / "specs/002-b/plan-input.md").exists()
    assert sdd_grill.write_plan_inputs(tmp_path, pairs) == {"written": [], "unchanged": [path], "conflicts": []}


@pytest.mark.parametrize("content", ["- [constraint] other\n", "no item\n", "", None])
def test_one_conflict_writes_nothing(sdd_grill, tmp_path, content):
    write_tree(tmp_path, {"specs/001-a/spec.md": "x", "specs/002-b/spec.md": "x"})
    target = tmp_path / "specs/002-b/plan-input.md"
    if content is None:
        target.mkdir()
    else:
        target.write_bytes(content.encode("utf-8"))
    result = sdd_grill.write_plan_inputs(tmp_path, [("specs/001-a", [RULE]), ("specs/002-b", [RULE])])
    assert result == {"written": [], "unchanged": [], "conflicts": ["specs/002-b/plan-input.md"]}
    assert not (tmp_path / "specs/001-a/plan-input.md").exists()
