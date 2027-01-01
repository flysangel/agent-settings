"""Unit tests for the bot part of tools/deploy.py (spec 021). The bot is always a fake one in a temporary home."""

from __future__ import annotations

import json
import shutil

import pytest

from conftest import DEFAULT_ORCA_SOURCE, DEFAULT_SOURCE, snapshot, write_tree

PREFIX = "~/.orca/bots/project-supervisor/"
SKILL = "skills/sdd-watch/SKILL.md"
UP_TO_DATE = "Already up to date."
BOT_FILES = {rel: content.encode("utf-8") for rel, content in DEFAULT_ORCA_SOURCE.items()}

# What the bot and Orca keep in the folder. Nothing this tool does may change any of it.
OWN_FILES = {
    "MEMORY.md": "# 記憶\n",
    "memory/2020/log.md": "日誌\r\n",
    "AGENTS.md": "written by Orca\n",
    "CLAUDE.md": "@AGENTS.md\n",
    ".agents/skills": "link\n",
    ".claude/skills": "link\n",
    "skills/sdd-watch/state.json": '{"old": "state"}\n',
    "skills/mine/SKILL.md": "the bot's own skill\n",
}


def files(bot) -> dict[str, bytes]:
    """The files of the bot, without folders and the install record."""
    return {
        rel: data
        for rel, data in snapshot(bot).items()
        if data is not None and not rel.startswith(".agent-settings/")
    }


def deployed(bot) -> dict[str, bytes]:
    return {rel: data for rel, data in files(bot).items() if rel in BOT_FILES}


def own(bot) -> dict[str, bytes]:
    return {rel: data for rel, data in files(bot).items() if rel not in BOT_FILES}


def record(bot) -> dict:
    return json.loads((bot / ".agent-settings" / "manifest.json").read_text(encoding="utf-8"))


def install(env, *args: str) -> str:
    code, out = env.run(*args)
    assert code == 0, out
    return out


@pytest.fixture
def bot(env):
    """A bot with its own memory and files, but no rules yet."""
    folder = env.make_bot()
    write_tree(folder, OWN_FILES)
    return folder


# ------------------------------------------------------- US1: install, update, remove


def test_the_bot_gets_the_files_of_the_project(env, bot):
    before = own(bot)

    out = install(env)

    assert deployed(bot) == BOT_FILES
    assert own(bot) == before
    assert env.lines(out, "created")[-len(BOT_FILES):] == [f"created   {PREFIX}{rel}" for rel in sorted(BOT_FILES)]
    assert out.splitlines()[-1] == f"Installed: {len(DEFAULT_SOURCE) + len(BOT_FILES)} created."
    assert str(env.home) not in out and "\\" not in out
    assert record(bot)["status"] == "complete"
    assert sorted(e["path"] for e in record(bot)["entries"]) == sorted(BOT_FILES)


def test_the_parts_are_written_in_order(env, bot):
    env.install_agy()
    shown = [line.split()[1] for line in env.lines(install(env), "created")]
    kinds = ["bot" if p.startswith("~/.orca") else "agy" if p.startswith("~/.gemini") else "claude" for p in shown]
    assert list(dict.fromkeys(kinds)) == ["claude", "agy", "bot"]
    assert kinds == sorted(kinds, key=["claude", "agy", "bot"].index)


def test_replace_backs_up_the_existing_rules(env, bot):
    mine = {"SOUL.md": "# 我的規則\r\n", SKILL: "my skill\n"}
    write_tree(bot, mine)
    before = own(bot)

    out = install(env, "--replace")

    assert deployed(bot) == BOT_FILES
    assert own(bot) == before
    backups = bot / ".agent-settings" / "backups"
    assert {rel: (backups / rel).read_bytes() for rel in mine} == {r: c.encode("utf-8") for r, c in mine.items()}
    assert f"backup    {PREFIX}SOUL.md -> {PREFIX}.agent-settings/backups/SOUL.md" in out.splitlines()


def test_changed_rules_reach_the_bot(env, bot):
    install(env)
    before = own(bot)
    write_tree(env.orca_source, {"SOUL.md": "# 新的規則\n", "skills/sdd-watch/new.md": "new\n"})
    (env.orca_source / "skills/sdd-watch/README.md").unlink()

    out = install(env)

    assert (bot / "SOUL.md").read_bytes() == "# 新的規則\n".encode("utf-8")
    assert (bot / "skills/sdd-watch/new.md").read_bytes() == b"new\n"
    assert not (bot / "skills/sdd-watch/README.md").exists()
    assert out.splitlines()[-1] == "Installed: 1 created, 1 updated, 1 deleted."
    (bot / "skills/sdd-watch/new.md").unlink()
    assert own(bot) == before


@pytest.mark.parametrize("args", [(), ("--replace",)], ids=["update", "replace"])
def test_repeated_runs_change_nothing(env, bot, args):
    install(env)
    before = snapshot(env.home, with_mtime=True)
    for _ in range(2):
        assert install(env, *args).splitlines()[-1] == UP_TO_DATE
    assert snapshot(env.home, with_mtime=True) == before


def test_an_interrupted_run_is_completed(env, bot, monkeypatch):
    install(env)
    before = own(bot)
    new = {"SOUL.md": "# v2\n", SKILL: "v2\n"}
    write_tree(env.orca_source, new)
    write = env.deploy.write_atomic

    def fail_on_skill(path, data):
        if path == bot / SKILL:
            raise OSError("interrupted")
        write(path, data)

    with monkeypatch.context() as patch:
        patch.setattr(env.deploy, "write_atomic", fail_on_skill)
        assert env.run()[0] == 1
    assert record(bot)["status"] == "applying"
    assert (bot / "SOUL.md").read_bytes() == b"# v2\n"

    install(env)

    assert deployed(bot) == {**BOT_FILES, **{rel: text.encode("utf-8") for rel, text in new.items()}}
    assert own(bot) == before
    assert record(bot)["status"] == "complete"
    assert install(env).splitlines()[-1] == UP_TO_DATE


@pytest.mark.parametrize("renamed", [False, True], ids=["same-name", "renamed"])
def test_remove_deletes_only_our_files_and_restores_the_backup(env, bot, renamed):
    write_tree(bot, {"SOUL.md": "# 我的規則\n"})
    before = snapshot(bot)
    install(env, "--replace")
    if renamed:
        write_tree(bot, {"bot.json": '{"id": "x", "name": "Another name"}\n'})
        before["bot.json"] = (bot / "bot.json").read_bytes()

    out = install(env, "remove")

    assert snapshot(bot) == before
    assert f"restored  {PREFIX}SOUL.md" in out.splitlines()
    assert out.splitlines()[-1] == f"Removed {len(DEFAULT_SOURCE) + len(BOT_FILES)} files."
    assert env.run("remove")[1].splitlines() == ["Nothing to remove."]


def test_remove_covers_every_bot_with_an_install_record(env, bot):
    """Two bots can have a record when the first one was renamed, and then share a name when renamed back."""
    install(env)
    (bot / "bot.json").unlink()
    second = env.make_bot("project-supervisor-2")
    install(env)
    env.make_bot()

    out = install(env, "remove")

    assert deployed(bot) == deployed(second) == {}
    assert own(bot).keys() == {*OWN_FILES, "bot.json"}
    assert f"deleted   ~/.orca/bots/project-supervisor-2/SOUL.md" in out.splitlines()


def test_a_recreated_bot_is_restored_by_one_replace(env, bot):
    install(env)
    shutil.rmtree(bot)
    again = env.make_bot("another-folder")
    write_tree(again, {"SOUL.md": "# written by Orca\n"})
    assert env.run()[0] == 2

    install(env, "--replace")

    assert deployed(again) == BOT_FILES
    assert not bot.exists()


# ------------------------------------------------------- US1: finding the bot


@pytest.mark.parametrize("content", [
    b"{", b"", b"[]", b"null", b'"Project Supervisor"', b'{"id": "x"}', b'{"name": ["Project Supervisor"]}',
    b'{"name": "project supervisor"}', b'{"name": "Project Supervisor 2"}', b'{"name": "\xff"}',
])
def test_an_unusable_or_other_bot_json_does_not_count(env, bot, content):
    broken = env.bots / "broken"
    write_tree(broken, {"bot.json": content})
    (env.bots / "empty").mkdir()
    (env.bots / "a-file").write_bytes(b"")

    install(env)
    assert deployed(bot) == BOT_FILES

    (bot / "bot.json").unlink()
    install(env)
    assert snapshot(broken) == {"bot.json": content}


@pytest.mark.parametrize("args", [(), ("--replace",)], ids=["install", "replace"])
def test_two_bots_with_the_name_stop_everything(env, bot, args):
    env.install_agy()
    env.make_bot("project-supervisor-2")
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run(*args)

    assert code == 2
    assert out.splitlines() == [
        "conflict  ~/.orca/bots/project-supervisor and ~/.orca/bots/project-supervisor-2 "
        'are both named "Project Supervisor"',
        "Nothing was written. Keep only one bot with this name, then run this again.",
    ]
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("rel", [
    "MEMORY.md", "memory/note.md", "Memory/note.md", "AGENTS.md", "CLAUDE.md", "bot.json", ".agents/x", ".claude/x",
    ".agent-settings/manifest.json", "skills/sdd-watch/state.json",
])
def test_a_source_with_files_of_the_bot_stops_everything(env, bot, rel):
    env.install_agy()
    write_tree(env.orca_source, {rel: "not ours\n"})
    before = snapshot(env.home, with_mtime=True)

    for args in ((), ("--replace",)):
        assert env.run(*args)[0] == 1
    assert snapshot(env.home, with_mtime=True) == before
