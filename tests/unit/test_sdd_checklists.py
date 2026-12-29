"""Checklist items, the sync report and the quality checklist: the functions sdd-grill shares (015)."""

from __future__ import annotations

import pytest

from conftest import write_tree

QUALITY = "specs/001-a/checklists/requirements.md"


def test_items_in_order(sdd_grill):
    text = "# T\n- [ ] one\n- [x] two\n- [X] three\n  - [ ] nested\n\t- [x] tab\n- [ ]\n"
    assert sdd_grill.checklist_items(text) == [
        (False, "one"), (True, "two"), (True, "three"), (False, "nested"), (True, "tab"), (False, "")]


@pytest.mark.parametrize("line", ["- one", "* [ ] star", "- [] none", "- [y] other", "-[ ] close", "text - [ ] inside", ""])
def test_lines_that_are_no_item(sdd_grill, line):
    assert sdd_grill.checklist_items(line + "\n") == []


@pytest.mark.parametrize("newline", ["\r\n", "\r"])
def test_items_with_other_line_endings(sdd_grill, newline):
    text = newline.join(["- [ ] one", "", "- [x] two", ""])
    assert sdd_grill.checklist_items(text) == [(False, "one"), (True, "two")]


@pytest.mark.parametrize("text", [
    "<!--\nSync Impact Report\n==================\n- x\n-->\n# C\n",
    "<!-- SYNC IMPACT REPORT -->\n# C\n",
    "# C\n\ntext\n\n<!-- sync impact report: none -->\n",
    "<!--\n同步影響報告\n版本變更：1.1.0 → 1.2.0\n-->\n# C\n",
    "<!-- 版本 1.1.0 -> 1.2.0 -->\n# C\n",
    "<!-- v1.1.0 → v1.2.0 -->\n# C\n",
    "\ufeff\n<!-- a note -->\r\n\r\n<!--\r\n範本 →1.0.0\r\n-->\r\n# C\r\n",
    "<!--\n版本變更：1.1.0 → 1.2.0\n-->\n# C\n\n- Python 3.11.0\n\n**版本**：1.2.0 | **批准日期**：2026-01-01\n",
    "<!--\r\n範本 -> v1.0.0\r\n-->\r\n# C\r\n\r\n**Version**: 1.0.0 | **Ratified**: 2026-01-01\r\n",
    "<!-- 工具 1.0.0 -> 3.11.0\n版本 1.1.0 → 1.2.0 -->\n# C\n\nVersion 1.2.0\n",
    "<!-- 版本 1.1.0 → 1.2.0\n# C\n\n**Version**: 1.2.0\n",
    "<!-- 版本 1.1.0 → 1.2.0 -->\n# C\n\n**版本**：1.2.0 | **批准日期**：2026-01-01\n\n以 Spec Kit 0.9.1 產生\n",
    "<!-- 版本 1.1.0 → 1.2.0 -->\r\n# C\r\n\r\n**Version:** v1.2.0\r\n\r\n工具: 0.9.1 (2026-01-02)\r\n",
    "<!-- 1.1.0 → 1.2.0 -->\n# C\n\n**バージョン**: 1.2.0 | **批准**: 2026-01-01 | **改訂**: 2026-02-01\n\nTool 0.9.1\n",
    "<!-- 1.1.0 → 1.2.0 -->\n# C\n\n| バージョン | 1.2.0 |\n\nTool 0.9.1\n",
])
def test_a_sync_report_is_found(sdd_grill, text):
    assert sdd_grill.has_sync_report(text) is True


@pytest.mark.parametrize("text", [
    "",
    "# C\n\n**Version**: 1.2.0\n",
    "<!-- Edited by hand; keep it short. -->\n# C\n",
    "<!-- a note --> 1.2.0\n# C\n",
    "<!-- see a -> b, version 1.2.0 -->\n# C\n",
    "# C\n\n<!-- 1.1.0 → 1.2.0 -->\n",
    "<!-- 執行環境 python -> 3.11.0 -->\n# C\n\n**Version**: 1.2.0 | **Ratified**: 2026-01-01\n",
    "<!-- Python 3.10.0 → 3.11.0 -->\r\n# C\r\n\r\n- Python 3.11.0\r\n\r\n**Version**: 1.2.0\r\n",
    "<!-- python -> 3.11.0 -->\n# C\n\n**版本**：1.2.0 | **批准日期**：2026-01-01\n\n以 Python 3.11.0 產生\n",
    "# C\n\nThe Sync Impact Report is removed before a commit; 1.1.0 → 1.2.0.\n",
])
def test_other_text_is_no_sync_report(sdd_grill, text):
    assert sdd_grill.has_sync_report(text) is False


def test_quality_lists_the_open_items(sdd_grill, tmp_path):
    write_tree(tmp_path, {QUALITY: "# Q\r\n- [x] 完整\r\n- [ ] 可測試\r\n  - [ ] 無歧義\r\n"})
    assert sdd_grill.quality_of(tmp_path, "specs/001-a") == {"total": 3, "open": ["可測試", "無歧義"]}


def test_quality_with_nothing_open(sdd_grill, tmp_path):
    write_tree(tmp_path, {QUALITY: "- [x] a\n"})
    assert sdd_grill.quality_of(tmp_path, "specs/001-a") == {"total": 1, "open": []}


def test_quality_of_a_missing_or_unreadable_file(sdd_grill, tmp_path):
    assert sdd_grill.quality_of(tmp_path, "specs/001-a") is None
    (tmp_path / QUALITY).parent.mkdir(parents=True)
    (tmp_path / QUALITY).write_bytes(b"- [ ] \xff\n")
    assert sdd_grill.quality_of(tmp_path, "specs/001-a") is None
    (tmp_path / "specs/002-b/checklists/requirements.md").mkdir(parents=True)
    assert sdd_grill.quality_of(tmp_path, "specs/002-b") is None


def test_quality_does_not_show_a_secret(sdd_grill, tmp_path):
    # Put together at run time, so that the repository holds nothing that looks like a secret.
    secret = "pass" + "word" + ": " + "x" * 8
    write_tree(tmp_path, {QUALITY: f"- [ ] {secret}\n- [ ] plain\n"})
    quality = sdd_grill.quality_of(tmp_path, "specs/001-a")
    assert quality == {"total": 2, "open": [sdd_grill.HIDDEN_ITEM, "plain"]}
    assert "x" * 8 not in str(quality)
