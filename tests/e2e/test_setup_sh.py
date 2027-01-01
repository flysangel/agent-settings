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
    use_old_names,
)

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="setup.sh is the Linux bootstrap")

SETUP = REPO_ROOT / "tools" / "setup.sh"
BASH = shutil.which("bash") or "/bin/bash"
SKIPPED = "skipped   agy (no agy command on PATH; install agy, then run this again)"
SKIPPED_ORCA = 'skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)'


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
    assert result.stdout.splitlines() == [SKIPPED, SKIPPED_ORCA, "Already up to date."]

    commit_change(repo, "CLAUDE.md", "# Changed\n")
    result = run(env)
    assert result.returncode == 0, result.stderr
    assert "updated   CLAUDE.md" in result.stdout
    assert (home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8") == "# Changed\n"

    result = run(env, "remove")
    assert result.returncode == 0, result.stderr
    assert not (home / ".claude").exists()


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
    assert "updated   CLAUDE.md" in lines
    assert "updated   ~/.gemini/config/plugins/agent-settings/rules/AGENTS.md" in lines
    assert lines[-1] == "Installed: 2 updated."
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == b"# Changed\n"
    assert preferences.read_bytes() == b"# Changed\n"


def test_agy_conflict_stops_both_parts_and_remove_restores_the_original(tmp_path):
    home = tmp_path / "home"
    config = home / ".gemini" / "config"
    plugin = config / "plugins" / "agent-settings" / "plugin.json"
    plugin.parent.mkdir(parents=True)
    plugin.write_bytes(b"mine\n")
    (config / "hooks.json").write_bytes(b"{}\n")
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo, agy=True)

    result = run(env)
    assert result.returncode == 2, result.stderr
    assert "conflict  ~/.gemini/config/plugins/agent-settings/plugin.json (not installed by this tool)" in result.stdout.splitlines()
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
    assert (config / "hooks.json").read_bytes() == b"{}\n"
    assert plugin.read_bytes() == b"mine\n"


def test_bot_conflict_replace_update_and_remove(tmp_path):
    home = tmp_path / "home"
    bot = make_bot(home)
    repo = make_source_repo(tmp_path)
    env = base_env(home, repo)

    def bot_files():
        return {path.relative_to(bot).as_posix(): path.read_bytes() for path in bot.rglob("*") if path.is_file()}

    original = bot_files()
    assert set(original) == {"bot.json", *BOT_FILES}

    result = run(env)
    assert result.returncode == 2, result.stderr
    assert "conflict  ~/.orca/bots/project-supervisor/SOUL.md (not installed by this tool)" in result.stdout.splitlines()
    assert not (home / ".claude").exists()
    assert bot_files() == original
    assert not (bot / ".agent-settings").exists()

    result = run(env, "--replace")
    assert result.returncode == 0, result.stderr
    source = bot_source(repo)
    assert source
    for rel, content in source.items():
        assert (bot / rel).read_bytes() == content
    assert (bot / ".agent-settings" / "backups" / "SOUL.md").read_bytes() == original["SOUL.md"]
    for rel, content in original.items():
        if rel != "SOUL.md":
            assert (bot / rel).read_bytes() == content

    result = run(env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[-1] == "Already up to date."

    result = run(env, "remove")
    assert result.returncode == 0, result.stderr
    assert bot_files() == original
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
    assert result.stdout.splitlines() == [SKIPPED, SKIPPED_ORCA, "Already up to date."]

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
