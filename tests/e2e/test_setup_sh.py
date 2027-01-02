"""End-to-end tests for tools/setup.sh (Linux)."""

from __future__ import annotations

import shutil
import subprocess
import sys

import pytest

from _common import (
    BOT_FILES,
    HOME_FILES,
    REPO_ROOT,
    base_env,
    bot_source,
    commit_change,
    make_bot,
    make_source_repo,
)

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="setup.sh is the Linux bootstrap")

SETUP = REPO_ROOT / "tools" / "setup.sh"
BASH = shutil.which("bash") or "/bin/bash"
SKIPPED = "skipped   agy (no agy command on PATH; install agy, then run this again)"
SKIPPED_ORCA = 'skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)'


def run(env, *args):
    return subprocess.run([BASH, str(SETUP), *args], env=env, capture_output=True, text=True)


def files_under(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def test_install_and_update(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)

    result = run(env)
    assert result.returncode == 0, result.stderr
    for rel in HOME_FILES:
        assert (home / ".claude" / rel).read_bytes() == (repo / "claude" / rel).read_bytes()
    assert (home / ".agent-settings" / ".git").is_dir()
    assert (home / ".claude" / ".agent-settings" / "manifest.json").is_file()

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [SKIPPED, SKIPPED_ORCA, "Already up to date."]

    commit_change(repo, "CLAUDE.md", "# Changed\n")
    result = run(env)
    assert result.returncode == 0, result.stderr
    assert "updated   ~/.claude/CLAUDE.md" in result.stdout.splitlines()
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == b"# Changed\n"


def test_a_modified_file_is_overwritten_and_listed(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)
    result = run(env)
    assert result.returncode == 0, result.stderr
    installed = set(files_under(home / ".claude"))
    (home / ".claude" / "CLAUDE.md").write_bytes(b"edited\n")

    result = run(env)

    assert result.returncode == 0, result.stderr
    assert "updated   ~/.claude/CLAUDE.md (modified since install)" in result.stdout.splitlines()
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == (repo / "claude" / "CLAUDE.md").read_bytes()
    assert set(files_under(home / ".claude")) == installed


def test_agy_is_installed_and_updated_with_claude(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo, agy=True)
    plugins = home / ".gemini" / "config" / "plugins"
    preferences = plugins / "agent-settings" / "rules" / "AGENTS.md"

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert SKIPPED not in result.stdout.splitlines()
    for rel in HOME_FILES:
        assert (home / ".claude" / rel).read_bytes() == (repo / "claude" / rel).read_bytes()
    sources = [path for path in (repo / "agy" / "plugins").rglob("*") if path.is_file()]
    assert sources
    for source in sources:
        assert (plugins / source.relative_to(repo / "agy" / "plugins")).read_bytes() == source.read_bytes()
    assert preferences.read_bytes() == (repo / "claude" / "CLAUDE.md").read_bytes()

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [SKIPPED_ORCA, "Already up to date."]

    commit_change(repo, "CLAUDE.md", "# Changed\n")
    result = run(env)
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert "updated   ~/.claude/CLAUDE.md" in lines
    assert "updated   ~/.gemini/config/plugins/agent-settings/rules/AGENTS.md" in lines
    assert lines[-1] == "Installed: 2 updated."
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == b"# Changed\n"
    assert preferences.read_bytes() == b"# Changed\n"


def test_an_agy_conflict_stops_only_agy(tmp_path):
    home = tmp_path / "home"
    config = home / ".gemini" / "config"
    plugin = config / "plugins" / "agent-settings" / "plugin.json"
    plugin.parent.mkdir(parents=True)
    plugin.write_bytes(b"mine\n")
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo, agy=True)
    original = files_under(config)

    result = run(env)
    assert result.returncode == 2, result.stderr
    assert "conflict  ~/.gemini/config/plugins/agent-settings/plugin.json (not installed by this tool)" in result.stdout.splitlines()
    assert files_under(config) == original
    assert not (config / ".agent-settings").exists()
    for rel in HOME_FILES:
        assert (home / ".claude" / rel).read_bytes() == (repo / "claude" / rel).read_bytes()

    plugin.unlink()
    result = run(env)
    assert result.returncode == 0, result.stderr
    assert plugin.read_bytes() == (repo / "agy" / "plugins" / "agent-settings" / "plugin.json").read_bytes()
    assert (config / "plugins" / "agent-settings" / "rules" / "AGENTS.md").read_bytes() == (repo / "claude" / "CLAUDE.md").read_bytes()
    assert (config / ".agent-settings" / "manifest.json").is_file()


def test_a_bot_conflict_stops_only_the_bot(tmp_path):
    home = tmp_path / "home"
    bot = make_bot(home)
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)
    original = files_under(bot)
    assert set(original) == {"bot.json", *BOT_FILES}

    result = run(env)
    assert result.returncode == 2, result.stderr
    assert "conflict  ~/.orca/bots/project-supervisor/SOUL.md (not installed by this tool)" in result.stdout.splitlines()
    assert files_under(bot) == original
    assert not (bot / ".agent-settings").exists()
    for rel in HOME_FILES:
        assert (home / ".claude" / rel).read_bytes() == (repo / "claude" / rel).read_bytes()

    (bot / "SOUL.md").unlink()
    result = run(env)
    assert result.returncode == 0, result.stderr
    source = bot_source(repo)
    assert source
    for rel, content in source.items():
        assert (bot / rel).read_bytes() == content
    for rel, content in original.items():
        if rel != "SOUL.md":
            assert (bot / rel).read_bytes() == content

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[-1] == "Already up to date."


def test_a_conflict_in_claude_is_passed_through_as_exit_code_2(tmp_path):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "CLAUDE.md").write_bytes(b"mine\n")
    env = base_env(home, make_source_repo(tmp_path))

    result = run(env)

    assert result.returncode == 2, result.stderr
    assert "conflict  ~/.claude/CLAUDE.md (not installed by this tool)" in result.stdout.splitlines()
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == b"mine\n"


@pytest.mark.parametrize("argument", ["remove", "--replace"])
def test_arguments_are_refused(tmp_path, argument):
    home = tmp_path / "home"
    home.mkdir()
    env = base_env(home, make_source_repo(tmp_path))

    result = run(env, argument)

    assert result.returncode == 1
    assert "usage: deploy.py" in result.stderr
    assert not (home / ".claude").exists()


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
