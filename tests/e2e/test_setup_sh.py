"""End-to-end tests for tools/setup.sh (Linux)."""

from __future__ import annotations

import shutil
import subprocess
import sys

import pytest

from _common import HOME_FILES, REPO_ROOT, base_env, commit_change, make_source_repo, use_old_names

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="setup.sh is the Linux bootstrap")

SETUP = REPO_ROOT / "tools" / "setup.sh"
BASH = shutil.which("bash") or "/bin/bash"


def run(env, *args):
    return subprocess.run([BASH, str(SETUP), *args], env=env, capture_output=True, text=True)


def test_install_update_and_remove(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)

    result = run(env)
    assert result.returncode == 0, result.stderr
    for rel in HOME_FILES:
        assert (home / ".claude" / rel).read_bytes() == (repo / "claude" / rel).read_bytes()
    assert (home / ".agent-settings" / ".git").is_dir()
    assert (home / ".claude" / ".agent-settings").is_dir()
    assert not (home / ".claude-settings").exists()
    assert not (home / ".claude" / ".claude-settings").exists()

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "Already up to date."

    commit_change(repo, "CLAUDE.md", "# Changed\n")
    result = run(env)
    assert result.returncode == 0, result.stderr
    assert "updated   CLAUDE.md" in result.stdout
    assert (home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8") == "# Changed\n"

    result = run(env, "remove")
    assert result.returncode == 0, result.stderr
    assert not (home / ".claude").exists()


def test_conflict_exit_code_and_replace_are_passed_through(tmp_path):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
    env = base_env(home, make_source_repo(tmp_path))

    result = run(env)
    assert result.returncode == 2
    assert "conflict  CLAUDE.md (not installed by this tool)" in result.stdout
    assert (home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8") == "mine\n"

    result = run(env, "--replace")
    assert result.returncode == 0, result.stderr
    assert (home / ".claude" / ".agent-settings" / "backups" / "CLAUDE.md").read_text(encoding="utf-8") == "mine\n"


def test_old_install_is_updated_and_migrated(tmp_path):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)
    result = run(env, "--replace")
    assert result.returncode == 0, result.stderr
    use_old_names(home)
    commit_change(repo, "CLAUDE.md", "# Changed\n")

    result = run(env)

    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert "migrated  ~/.claude-settings -> ~/.agent-settings" in lines
    assert "migrated  ~/.claude/.claude-settings -> ~/.claude/.agent-settings" in lines
    assert "updated   CLAUDE.md" in lines
    assert "conflict" not in result.stdout
    assert not (home / ".claude-settings").exists()
    assert not (home / ".claude" / ".claude-settings").exists()
    assert (home / ".agent-settings" / ".git").is_dir()

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "Already up to date."

    result = run(env, "remove")
    assert result.returncode == 0, result.stderr
    assert (home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8") == "mine\n"


CLONES = (".agent-settings", "conflict  ~/.claude-settings and ~/.agent-settings both exist")
RECORDS = (".claude/.agent-settings", "conflict  ~/.claude/.claude-settings and ~/.claude/.agent-settings both exist")


@pytest.mark.parametrize("pairs", [[CLONES], [RECORDS], [CLONES, RECORDS]], ids=["clone", "record", "both"])
def test_old_and_new_names_together_stop_before_git(tmp_path, pairs):
    home = tmp_path / "home"
    home.mkdir()
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)
    result = run(env)
    assert result.returncode == 0, result.stderr
    use_old_names(home)
    for new_folder, _ in pairs:
        (home / new_folder).mkdir()
    commit_change(repo, "CLAUDE.md", "# Changed\n")

    def old_head():
        command = ["git", "-C", str(home / ".claude-settings"), "rev-parse", "HEAD"]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout

    head = old_head()
    expected = [line for _, line in pairs] + ["Nothing was written. Keep only one of each pair, then run this again."]

    for args in ((), ("--replace",), ("remove",)):
        result = run(env, *args)
        assert result.returncode == 2, result.stderr
        assert result.stdout.splitlines() == expected

    assert old_head() == head
    assert (home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8") == HOME_FILES["CLAUDE.md"]


def test_missing_commands_are_all_listed_and_nothing_is_written(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    empty_bin = tmp_path / "bin"
    empty_bin.mkdir()
    env = base_env(home, make_source_repo(tmp_path))
    env["PATH"] = str(empty_bin)

    result = run(env)

    assert result.returncode == 3
    assert "missing   git" in result.stdout
    assert "missing   uv" in result.stdout
    assert not (home / ".claude").exists()
    assert not (home / ".agent-settings").exists()


def test_unreachable_repo_fails_without_writing(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    env = base_env(home, tmp_path / "does-not-exist")

    result = run(env)

    assert result.returncode == 1
    assert not (home / ".claude").exists()
