"""Structure of the repository: one folder for each user of the settings (spec 016)."""

from __future__ import annotations

import re

from conftest import REPO_ROOT, git_run, snapshot


def tracked(*paths: str) -> list[str]:
    return git_run(REPO_ROOT, "ls-files", "-z", "--", *paths).split("\0")[:-1]


def test_each_user_of_the_settings_has_a_folder():
    assert (REPO_ROOT / "claude" / "CLAUDE.md").is_file()
    assert (REPO_ROOT / "claude" / "skills").is_dir()
    assert (REPO_ROOT / "agy" / "README.md").is_file()
    assert (REPO_ROOT / "orca" / "README.md").is_file()
    # Tracked files only: changing branches can leave ignored __pycache__ folders behind in home/.
    assert tracked("home") == []


def test_installing_this_repo_writes_exactly_the_claude_folder(env):
    # No source is given, so the default one is exercised; the target is in a temporary home.
    assert env.deploy.main([], target=env.target) == 0

    source = REPO_ROOT / "claude"
    expected = {
        path.relative_to(source).as_posix(): path.read_bytes()
        for path in source.rglob("*")
        if path.is_file() and env.deploy.IGNORED_NAMES.isdisjoint(path.relative_to(source).parts)
    }
    installed = {
        rel: data
        for rel, data in snapshot(env.target).items()
        if data is not None and not rel.startswith(".agent-settings/")
    }
    # Exact equality: nothing of agy/ or orca/ is installed.
    assert installed == expected


OLD_NAME = re.compile(r"claude[-_]settings", re.IGNORECASE)
OLD_ORIGIN_LINE = 'OLD_DEFAULT_ORIGIN = "https://github.com/flysangel/claude-settings.git"'


def test_the_old_name_is_only_used_to_update_old_installs():
    """FR-001: only the README section about it and the code that finds old installs may use the old name."""
    found = []
    for rel in tracked("README.md", "tools", "claude", "agy", "orca"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        if rel == "README.md":
            text, sections = re.subn(r"^## [^\n]*claude-settings.*?(?=^## )", "", text, flags=re.MULTILINE | re.DOTALL)
            assert sections == 1
        elif rel.startswith("tools/"):
            # The old folder names (with a leading dot) and the old default origin are how old installs are found.
            text = text.replace(OLD_ORIGIN_LINE, "").replace(".claude-settings", "")
        found += [f"{rel}: {line}" for line in text.splitlines() if OLD_NAME.search(line)]
    assert found == []
