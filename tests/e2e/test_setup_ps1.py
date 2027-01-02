"""End-to-end tests for tools/setup.ps1 (Windows)."""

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

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="setup.ps1 is the Windows bootstrap")

SETUP = REPO_ROOT / "tools" / "setup.ps1"
POWERSHELL = shutil.which("powershell") or shutil.which("pwsh") or "powershell"
SKIPPED = "skipped   agy (no agy command on PATH; install agy, then run this again)"
SKIPPED_ORCA = 'skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)'


def run(env, *args):
    command = [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SETUP), *args]
    return subprocess.run(command, env=env, capture_output=True, text=True, errors="replace")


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
    claude = home / ".claude"
    result = run(env)
    assert result.returncode == 0, result.stderr

    def names():
        return {path.relative_to(claude).as_posix() for path in claude.rglob("*") if path.is_file()}

    before = names()
    (claude / "CLAUDE.md").write_bytes(b"edited\n")

    result = run(env)

    assert result.returncode == 0, result.stderr
    assert "updated   ~/.claude/CLAUDE.md (modified since install)" in result.stdout.splitlines()
    assert (claude / "CLAUDE.md").read_bytes() == (repo / "claude" / "CLAUDE.md").read_bytes()
    assert names() == before


def test_agy_is_installed_and_updated_with_claude(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo, agy=True)
    plugins = repo / "agy" / "plugins"
    config = home / ".gemini" / "config"
    preferences = home / ".claude" / "CLAUDE.md"
    rules = config / "plugins" / "agent-settings" / "rules" / "AGENTS.md"

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert SKIPPED not in result.stdout.splitlines()
    for rel in HOME_FILES:
        assert (home / ".claude" / rel).read_bytes() == (repo / "claude" / rel).read_bytes()
    sources = [
        path
        for path in plugins.rglob("*")
        if path.is_file() and {".gitkeep", "__pycache__"}.isdisjoint(path.relative_to(plugins).parts)
    ]
    assert sources
    for path in sources:
        assert (config / "plugins" / path.relative_to(plugins)).read_bytes() == path.read_bytes()
    assert rules.read_bytes() == (repo / "claude" / "CLAUDE.md").read_bytes()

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
    assert preferences.read_bytes() == b"# Changed\n"
    assert rules.read_bytes() == b"# Changed\n"


def test_an_agy_conflict_stops_only_agy(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo, agy=True)
    config = home / ".gemini" / "config"
    plugin = config / "plugins" / "agent-settings" / "plugin.json"
    plugin.parent.mkdir(parents=True)
    plugin.write_bytes(b"mine\n")
    (config / "hooks.json").write_bytes(b"{}\n")

    def files():
        return {path.relative_to(config).as_posix(): path.read_bytes() for path in config.rglob("*") if path.is_file()}

    before = files()

    result = run(env)
    assert result.returncode == 2, result.stderr
    conflict = "conflict  ~/.gemini/config/plugins/agent-settings/plugin.json (not installed by this tool)"
    assert conflict in result.stdout.splitlines()
    assert files() == before
    assert not (config / ".agent-settings").exists()
    for rel in HOME_FILES:
        assert (home / ".claude" / rel).read_bytes() == (repo / "claude" / rel).read_bytes()

    plugin.unlink()
    result = run(env)
    assert result.returncode == 0, result.stderr
    assert plugin.read_bytes() == (repo / "agy" / "plugins" / "agent-settings" / "plugin.json").read_bytes()
    rules = config / "plugins" / "agent-settings" / "rules" / "AGENTS.md"
    assert rules.read_bytes() == (repo / "claude" / "CLAUDE.md").read_bytes()
    assert (config / ".agent-settings" / "manifest.json").is_file()


def test_a_bot_conflict_stops_only_the_bot(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    bot = make_bot(home)
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)

    def files():
        return {path.relative_to(bot).as_posix(): path.read_bytes() for path in bot.rglob("*") if path.is_file()}

    before = files()
    source = bot_source(repo)

    result = run(env)
    assert result.returncode == 2, result.stderr
    conflict = "conflict  ~/.orca/bots/project-supervisor/SOUL.md (not installed by this tool)"
    assert conflict in result.stdout.splitlines()
    assert files() == before
    for rel in HOME_FILES:
        assert (home / ".claude" / rel).read_bytes() == (repo / "claude" / rel).read_bytes()

    (bot / "SOUL.md").unlink()
    result = run(env)
    assert result.returncode == 0, result.stderr
    after = files()
    for rel, content in source.items():
        assert after[rel] == content
    for rel in {*BOT_FILES, "bot.json"} - {"SOUL.md"}:
        assert after[rel] == before[rel]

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
