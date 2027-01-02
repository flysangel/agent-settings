"""Structure of the repository: one folder for each user of the settings (spec 016)."""

from __future__ import annotations

import re
from pathlib import Path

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


def source_files(env, source: Path) -> dict[str, bytes]:
    """The files of a source folder that an install is expected to copy."""
    return {
        path.relative_to(source).as_posix(): path.read_bytes()
        for path in source.rglob("*")
        if path.is_file() and env.deploy.IGNORED_NAMES.isdisjoint(path.relative_to(source).parts)
    }


def installed_files(target: Path) -> dict[str, bytes]:
    """The files in a target, without the install record."""
    return {
        rel: data
        for rel, data in snapshot(target).items()
        if data is not None and not rel.startswith(".agent-settings/")
    }


def test_installing_this_repo_without_agy_writes_exactly_the_claude_folder(env):
    # No source is given, so the default one is exercised; the target is in a temporary home.
    assert env.deploy.main([], target=env.target) == 0

    # Exact equality: nothing of agy/ or orca/ gets into the Claude folder, and without a bot nothing else is made.
    assert installed_files(env.target) == source_files(env, REPO_ROOT / "claude")
    assert not (env.home / ".gemini").exists()
    assert not (env.home / ".orca").exists()


def test_installing_this_repo_with_the_bot_writes_exactly_the_bot_folder(env):
    bot = env.make_bot()
    before = installed_files(bot)
    assert env.deploy.main([], target=env.target) == 0

    expected = source_files(env, REPO_ROOT / "orca" / "project-supervisor")
    assert {"SOUL.md", "skills/sdd-watch/SKILL.md"} <= set(expected)
    # Exact equality: orca/README.md is not installed, and Orca's own file is unchanged.
    assert installed_files(bot) == {**before, **expected}
    assert installed_files(env.target) == source_files(env, REPO_ROOT / "claude")


def skills_for_agy(env) -> dict[str, bytes]:
    """The skills of this repo as agy gets them, keyed by their path in agy's target."""
    expected = {}
    for rel, data in source_files(env, REPO_ROOT / "claude" / "skills").items():
        parts = rel.split("/")
        if len(parts) == 2 and parts[1] == "SKILL.md":
            folder = (env.agy_target / "plugins" / "agent-settings" / "skills" / parts[0]).as_posix()
            data, removed = re.subn(rb"^disable-model-invocation: true\r?\n", b"", data, count=1, flags=re.MULTILINE)
            assert removed <= 1
            data = data.replace(b"${CLAUDE_SKILL_DIR}", folder.encode("utf-8"))
            assert b"${CLAUDE_" not in data
        expected[f"plugins/agent-settings/skills/{rel}"] = data
    return expected


def test_installing_this_repo_with_agy_writes_the_plugin_the_shared_preferences_and_the_skills(env):
    env.install_agy()
    assert env.deploy.main([], target=env.target) == 0

    plugins = source_files(env, REPO_ROOT / "agy" / "plugins")
    expected = {f"plugins/{rel}": data for rel, data in plugins.items()}
    expected["plugins/agent-settings/rules/AGENTS.md"] = (REPO_ROOT / "claude" / "CLAUDE.md").read_bytes()
    skills = skills_for_agy(env)
    assert "plugins/agent-settings/skills/sdd-drive/SKILL.md" in skills
    expected.update(skills)
    # Exact equality: neither agy/README.md nor anything of orca/ gets into agy's folder.
    assert installed_files(env.agy_target) == expected
    # The Claude part is not rewritten.
    assert installed_files(env.target) == source_files(env, REPO_ROOT / "claude")


def test_the_agy_source_and_the_shared_content_have_no_common_target(env):
    # agy_source merges the two silently, so one would replace the other unnoticed.
    own = {f"plugins/{rel}" for rel in env.deploy.scan_source(REPO_ROOT / "agy" / "plugins")}
    shared = env.deploy.scan_source(REPO_ROOT / "claude")
    mapped = {f"plugins/agent-settings/{rel}" for rel in shared if rel.startswith("skills/")}
    mapped.add("plugins/agent-settings/rules/AGENTS.md")
    assert own & mapped == set()


def test_no_skill_rewritten_for_agy_keeps_a_claude_variable(env):
    source = REPO_ROOT / "claude"
    files = env.deploy.agy_source(source, env.deploy.scan_source(source), env.agy_target)
    # Only a SKILL.md directly in a skill folder: plugins/agent-settings/skills/<name>/SKILL.md.
    skills = {rel: data for rel, data in files.items() if rel.split("/")[4:] == ["SKILL.md"]}
    assert skills
    assert [rel for rel, data in skills.items() if b"${CLAUDE_" in data] == []


# The bot's memory and state, and Orca's own files: the bot writes them, so this repo must not ship them.
BOT_OWN_PATHS = (
    "MEMORY.md",
    "memory/",
    "AGENTS.md",
    "CLAUDE.md",
    "bot.json",
    ".agents/",
    ".claude/",
    ".agent-settings/",
    "skills/sdd-watch/state.json",
    "skills/sdd-watch/records/",
)


def test_the_bot_source_has_no_file_of_the_bot_or_of_orca():
    # Tracked files only: ignored runtime files such as state.json may exist locally.
    files = tracked("orca/project-supervisor")
    assert files
    names = [name.rstrip("/").lower() for name in BOT_OWN_PATHS]
    found = []
    for path in files:
        rel = path.removeprefix("orca/project-supervisor/").lower()
        # Each name counts both as a file and as a folder.
        if any(rel == name or rel.startswith(f"{name}/") for name in names):
            found.append(path)
    assert found == []
