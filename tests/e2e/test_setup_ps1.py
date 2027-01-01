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
    use_old_names,
)

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="setup.ps1 is the Windows bootstrap")

SETUP = REPO_ROOT / "tools" / "setup.ps1"
POWERSHELL = shutil.which("powershell") or shutil.which("pwsh") or "powershell"
SKIPPED = "skipped   agy (no agy command on PATH; install agy, then run this again)"
SKIPPED_ORCA = 'skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)'


def run(env, *args):
    command = [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SETUP), *args]
    return subprocess.run(command, env=env, capture_output=True, text=True, errors="replace")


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
    assert result.stdout.splitlines() == [SKIPPED, SKIPPED_ORCA, "Already up to date."]

    commit_change(repo, "CLAUDE.md", "# Changed\n")
    result = run(env)
    assert result.returncode == 0, result.stderr
    assert "updated   CLAUDE.md" in result.stdout
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == b"# Changed\n"

    result = run(env, "remove")
    assert result.returncode == 0, result.stderr
    assert not (home / ".claude").exists()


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
    assert "updated   CLAUDE.md" in lines
    assert "updated   ~/.gemini/config/plugins/agent-settings/rules/AGENTS.md" in lines
    assert lines[-1] == "Installed: 2 updated."
    assert preferences.read_bytes() == b"# Changed\n"
    assert rules.read_bytes() == b"# Changed\n"


def test_agy_conflict_stops_both_parts_and_remove_restores_the_original(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo, agy=True)
    config = home / ".gemini" / "config"
    plugin = config / "plugins" / "agent-settings" / "plugin.json"
    hooks = config / "hooks.json"
    plugin.parent.mkdir(parents=True)
    plugin.write_bytes(b"mine\n")
    hooks.write_bytes(b"{}\n")

    result = run(env)
    assert result.returncode == 2, result.stderr
    conflict = "conflict  ~/.gemini/config/plugins/agent-settings/plugin.json (not installed by this tool)"
    assert conflict in result.stdout.splitlines()
    assert plugin.read_bytes() == b"mine\n"
    assert not (home / ".claude").exists()
    assert not (config / ".agent-settings").exists()

    result = run(env, "--replace")
    assert result.returncode == 0, result.stderr
    backup = config / ".agent-settings" / "backups" / "plugins" / "agent-settings" / "plugin.json"
    assert backup.read_bytes() == b"mine\n"
    assert plugin.read_bytes() == (repo / "agy" / "plugins" / "agent-settings" / "plugin.json").read_bytes()
    assert (home / ".claude" / "CLAUDE.md").exists()

    result = run(env, "remove")
    assert result.returncode == 0, result.stderr
    assert "restored  ~/.gemini/config/plugins/agent-settings/plugin.json" in result.stdout.splitlines()
    assert not (home / ".claude").exists()
    left = sorted(path.relative_to(config).as_posix() for path in config.rglob("*") if path.is_file())
    assert left == ["hooks.json", "plugins/agent-settings/plugin.json"]
    assert plugin.read_bytes() == b"mine\n"
    assert hooks.read_bytes() == b"{}\n"


def test_bot_conflict_replace_update_and_remove(tmp_path):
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
    assert not (home / ".claude").exists()
    assert files() == before
    assert not (bot / ".agent-settings").exists()

    result = run(env, "--replace")
    assert result.returncode == 0, result.stderr
    after = files()
    for rel, content in source.items():
        assert after[rel] == content
    assert after[".agent-settings/backups/SOUL.md"] == before["SOUL.md"]
    for rel in {*BOT_FILES, "bot.json"} - {"SOUL.md"}:
        assert after[rel] == before[rel]

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[-1] == "Already up to date."

    result = run(env, "remove")
    assert result.returncode == 0, result.stderr
    assert files() == before
    assert not (home / ".claude").exists()


def test_conflict_exit_code_and_replace_are_passed_through(tmp_path):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "CLAUDE.md").write_bytes(b"mine\n")
    env = base_env(home, make_source_repo(tmp_path))

    result = run(env)
    assert result.returncode == 2
    assert "conflict  CLAUDE.md (not installed by this tool)" in result.stdout
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == b"mine\n"

    result = run(env, "--replace")
    assert result.returncode == 0, result.stderr
    assert (home / ".claude" / ".agent-settings" / "backups" / "CLAUDE.md").read_bytes() == b"mine\n"


def test_old_install_is_updated_and_migrated(tmp_path):
    """Also proves that Windows can move the clone deploy.py is running from."""
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "CLAUDE.md").write_bytes(b"mine\n")
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)
    result = run(env, "--replace")
    assert result.returncode == 0, result.stderr
    use_old_names(home)
    commit_change(repo, "CLAUDE.md", "# Changed\n")

    result = run(env)

    assert result.returncode == 0, result.stderr
    assert "migrated  ~/.claude-settings -> ~/.agent-settings" in result.stdout
    assert "migrated  ~/.claude/.claude-settings -> ~/.claude/.agent-settings" in result.stdout
    assert "updated   CLAUDE.md" in result.stdout
    assert "conflict" not in result.stdout
    assert not (home / ".claude-settings").exists()
    assert not (home / ".claude" / ".claude-settings").exists()
    assert (home / ".agent-settings" / ".git").is_dir()

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [SKIPPED, SKIPPED_ORCA, "Already up to date."]

    result = run(env, "remove")
    assert result.returncode == 0, result.stderr
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == b"mine\n"


@pytest.mark.parametrize("pairs", [("clone",), ("record",), ("clone", "record")], ids="+".join)
def test_old_and_new_names_together_stop_before_git(tmp_path, pairs):
    home = tmp_path / "home"
    home.mkdir()
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)
    result = run(env)
    assert result.returncode == 0, result.stderr
    use_old_names(home)

    expected = []
    if "clone" in pairs:
        (home / ".agent-settings").mkdir()
        expected.append("conflict  ~/.claude-settings and ~/.agent-settings both exist")
    if "record" in pairs:
        (home / ".claude" / ".agent-settings").mkdir()
        expected.append("conflict  ~/.claude/.claude-settings and ~/.claude/.agent-settings both exist")
    expected.append("Nothing was written. Keep only one of each pair, then run this again.")
    # A new commit upstream: the old clone's HEAD would move if git ran.
    commit_change(repo, "CLAUDE.md", "# Changed\n")

    def head():
        command = ["git", "-C", str(home / ".claude-settings"), "rev-parse", "HEAD"]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout

    before = head()
    for args in ((), ("--replace",), ("remove",)):
        result = run(env, *args)
        assert result.returncode == 2, result.stderr
        assert result.stdout.splitlines() == expected

    assert head() == before
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == HOME_FILES["CLAUDE.md"].encode("utf-8")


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
