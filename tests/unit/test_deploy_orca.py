"""Unit tests for the bot part of tools/deploy.py (spec 021). The bot is always a fake one in a temporary home."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

import pytest

from conftest import DEPLOY_PY, DEFAULT_ORCA_SOURCE, DEFAULT_SOURCE, snapshot, write_tree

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
    "skills/sdd-watch/records/demo-0123abcd.jsonl": '{"old": "record"}\n',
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
    "skills/sdd-watch/records/demo-0123abcd.jsonl",
])
def test_a_source_with_files_of_the_bot_stops_everything(env, bot, rel):
    env.install_agy()
    write_tree(env.orca_source, {rel: "not ours\n"})
    before = snapshot(env.home, with_mtime=True)

    for args in ((), ("--replace",)):
        assert env.run(*args)[0] == 1
    assert snapshot(env.home, with_mtime=True) == before


# ------------------------------------------------------- US2: changes of the bot

FOREIGN = "not installed by this tool"
MODIFIED = "modified since install"
DELETED = "deleted since install"
HIDDEN = "<hidden: looks like a secret>"
SOUL_LINES = DEFAULT_ORCA_SOURCE["SOUL.md"].splitlines()


def conflict(rel: str, reason: str) -> str:
    return f"conflict  {PREFIX}{rel} ({reason})"


def summary(count: int) -> str:
    noun = "conflict" if count == 1 else "conflicts"
    return f"{count} {noun}. Nothing was written. Re-run with --replace to overwrite (originals are backed up)."


def stopped(env, *args: str) -> list[str]:
    """Run, expect a conflict that wrote nothing anywhere, and return the output."""
    before = snapshot(env.home, with_mtime=True)
    code, out = env.run(*args)
    assert code == 2, out
    assert snapshot(env.home, with_mtime=True) == before
    return out.splitlines()


def header(rel: str) -> list[str]:
    return [f"--- project: orca/project-supervisor/{rel}", f"+++ bot: {PREFIX}{rel}"]


def discarded(bot) -> dict[str, bytes]:
    """The files that were set aside, without the time in their path."""
    folder = bot / ".agent-settings" / "discarded"
    return {rel.split("/", 1)[1]: data for rel, data in snapshot(folder).items() if data is not None}


def test_existing_rules_stop_every_part_and_show_the_difference(env, bot):
    env.install_agy()
    write_tree(bot, {"SOUL.md": "\n".join([SOUL_LINES[0], "", "bot 的規則", SOUL_LINES[3]]) + "\n"})

    assert stopped(env) == [
        conflict("SOUL.md", FOREIGN),
        *header("SOUL.md"),
        "@@ -1,4 +1,4 @@",
        f" {SOUL_LINES[0]}",
        " ",
        f"-{SOUL_LINES[2]}",
        "+bot 的規則",
        f" {SOUL_LINES[3]}",
        summary(1),
    ]
    assert not env.target.exists() and not env.agy_target.exists()


def test_changed_and_deleted_files_stop_every_part(env, bot):
    env.install_agy()
    install(env)
    write_tree(env.source, {"CLAUDE.md": "# v2\n"})
    write_tree(bot, {"SOUL.md": DEFAULT_ORCA_SOURCE["SOUL.md"] + "bot 新增的規則\n"})
    (bot / SKILL).unlink()

    lines = stopped(env)

    assert lines[:2] == [conflict("SOUL.md", MODIFIED), conflict(SKILL, DELETED)]
    assert lines[2:4] == header("SOUL.md")
    assert lines[-2:] == ["+bot 新增的規則", summary(2)]
    assert [line for line in lines if line.startswith("---")] == header("SOUL.md")[:1]  # none for the deleted file


def test_replace_keeps_the_changes_and_brings_deleted_files_back(env, bot):
    install(env)
    write_tree(bot, {"SOUL.md": "# bot 的修改\n"})
    (bot / SKILL).unlink()

    out = install(env, "--replace")

    assert deployed(bot) == BOT_FILES
    assert discarded(bot) == {"SOUL.md": "# bot 的修改\n".encode("utf-8")}
    assert env.lines(out, "created") == [f"created   {PREFIX}{SKILL}"]
    assert install(env).splitlines()[-1] == UP_TO_DATE


def test_a_deleted_skill_folder_is_a_conflict_per_file(env, bot):
    install(env)
    shutil.rmtree(bot / "skills" / "sdd-watch")
    skill_files = sorted(rel for rel in BOT_FILES if rel.startswith("skills/"))
    assert stopped(env) == [*(conflict(rel, DELETED) for rel in skill_files), summary(len(skill_files))]


def test_a_deleted_file_of_the_other_parts_still_comes_back(env, bot):
    env.install_agy()
    install(env)
    (env.target / "CLAUDE.md").unlink()
    (env.agy_target / "plugins/agent-settings/plugin.json").unlink()
    assert install(env).splitlines()[-1] == "Installed: 2 created."


def test_a_deleted_file_the_project_dropped_is_no_conflict(env, bot):
    install(env)
    (bot / SKILL).unlink()
    (env.orca_source / SKILL).unlink()
    install(env)
    assert SKILL not in [entry["path"] for entry in record(bot)["entries"]]


def test_a_changed_file_the_project_dropped_has_no_difference(env, bot):
    install(env)
    write_tree(bot, {SKILL: "changed\n"})
    (env.orca_source / SKILL).unlink()
    assert stopped(env) == [conflict(SKILL, MODIFIED), summary(1)]


def test_a_conflict_in_another_part_leaves_the_bot_alone(env, bot):
    write_tree(env.target, {"CLAUDE.md": "mine\n"})
    assert stopped(env) == [f"conflict  CLAUDE.md ({FOREIGN})", summary(1)]  # and no difference
    assert deployed(bot) == {}


def test_a_change_taken_back_into_the_project_is_kept(env, bot):
    install(env)
    changed = {"SOUL.md": DEFAULT_ORCA_SOURCE["SOUL.md"] + "bot 新增的規則\n"}
    write_tree(bot, changed)
    stopped(env)
    write_tree(env.orca_source, changed)

    install(env)

    assert (bot / "SOUL.md").read_bytes() == changed["SOUL.md"].encode("utf-8")
    assert discarded(bot) == {}
    assert install(env).splitlines()[-1] == UP_TO_DATE
    write_tree(env.orca_source, {"SOUL.md": "# 下一版\n"})  # the record has the new content
    install(env)


def test_a_lost_install_record_loses_no_content(env, bot):
    write_tree(bot, {"SOUL.md": "original\n"})
    install(env, "--replace")
    write_tree(bot, {"SOUL.md": "changed later\n"})
    (bot / ".agent-settings" / "manifest.json").unlink()

    out = install(env, "--replace")

    backup = bot / ".agent-settings" / "backups" / "SOUL.md"
    assert backup.read_bytes() == b"original\n"
    assert discarded(bot) == {"SOUL.md": b"changed later\n"}
    assert env.lines(out, "backup") == []
    install(env, "remove")
    assert (bot / "SOUL.md").read_bytes() == b"original\n"


def test_a_lost_install_record_loses_no_content_of_claude(env):
    write_tree(env.target, {"CLAUDE.md": "original\n"})
    install(env, "--replace")
    write_tree(env.target, {"CLAUDE.md": "changed later\n"})
    (env.state / "manifest.json").unlink()
    install(env, "--replace")
    assert (env.state / "backups" / "CLAUDE.md").read_bytes() == b"original\n"
    assert discarded(env.target) == {"CLAUDE.md": b"changed later\n"}


def test_a_conflict_while_removing_has_no_difference(env, bot):
    install(env)
    write_tree(bot, {"SOUL.md": "changed\n"})
    assert stopped(env, "remove") == [conflict("SOUL.md", MODIFIED), summary(1)]


# ------------------------------------------------------- US2: interrupted while replacing

ORIGINAL = "# 維護者的內容\r\n".encode("utf-8")


@pytest.fixture(params=["bot", "claude"])
def replaced(request, env, bot):
    """One file this tool replaces, in two parts that share the code: its folder, its path, its content here."""
    if request.param == "bot":
        return bot, "SOUL.md", BOT_FILES["SOUL.md"]
    return env.target, "CLAUDE.md", DEFAULT_SOURCE["CLAUDE.md"].encode("utf-8")


def interrupt_replace(env, monkeypatch, folder, rel, moment: str) -> None:
    """Run with --replace and stop at the given moment of replacing one file, after the journal was written."""
    deploy = env.deploy
    copy, write = shutil.copy2, deploy.write_atomic

    def stop(*_args):
        raise OSError("interrupted")

    def copy_half(source, dest):
        copy(source, dest)
        dest.write_bytes(dest.read_bytes()[:5])
        stop()

    def write_others(path, data):
        if path == folder / rel:
            stop()
        write(path, data)

    with monkeypatch.context() as patch:
        if moment == "before":
            patch.setattr(deploy.shutil, "copy2", stop)
            patch.setattr(deploy, "set_aside", stop)
        elif moment == "halfway":
            patch.setattr(deploy.shutil, "copy2", copy_half)
        else:
            patch.setattr(deploy, "write_atomic", write_others)
        assert env.run("--replace")[0] == 1
    assert record(folder)["status"] == "applying"


@pytest.mark.parametrize("moment", ["before", "halfway"])
def test_existing_rules_survive_an_interruption_before_their_backup(env, monkeypatch, replaced, moment):
    folder, rel, wanted = replaced
    write_tree(folder, {rel: ORIGINAL})
    interrupt_replace(env, monkeypatch, folder, rel, moment)

    assert any(line.endswith(f"{rel} ({FOREIGN})") for line in stopped(env))
    install(env, "--replace")

    assert (folder / rel).read_bytes() == wanted
    assert (folder / ".agent-settings" / "backups" / rel).read_bytes() == ORIGINAL
    assert discarded(folder) == {}
    install(env, "remove")
    assert (folder / rel).read_bytes() == ORIGINAL


def test_existing_rules_survive_an_interruption_after_their_backup(env, monkeypatch, replaced):
    folder, rel, wanted = replaced
    write_tree(folder, {rel: ORIGINAL})
    interrupt_replace(env, monkeypatch, folder, rel, "after")

    install(env)  # the backup holds the same content, so nothing is left to decide

    assert (folder / rel).read_bytes() == wanted
    assert record(folder)["status"] == "complete"
    install(env, "remove")
    assert (folder / rel).read_bytes() == ORIGINAL


def test_a_change_survives_an_interruption_before_it_is_set_aside(env, monkeypatch, replaced):
    folder, rel, wanted = replaced
    write_tree(folder, {rel: ORIGINAL})
    install(env, "--replace")
    write_tree(folder, {rel: "# changed\n"})
    interrupt_replace(env, monkeypatch, folder, rel, "before")

    assert any(line.endswith(f"{rel} ({MODIFIED})") for line in stopped(env))
    stopped(env, "remove")
    install(env, "--replace")

    assert (folder / rel).read_bytes() == wanted
    assert discarded(folder) == {rel: b"# changed\n"}
    install(env, "remove")
    assert (folder / rel).read_bytes() == ORIGINAL


def test_a_change_survives_an_interruption_after_it_was_set_aside(env, monkeypatch, replaced):
    folder, rel, wanted = replaced
    install(env)
    write_tree(folder, {rel: "# changed\n"})
    interrupt_replace(env, monkeypatch, folder, rel, "after")

    install(env)

    assert (folder / rel).read_bytes() == wanted
    assert discarded(folder) == {rel: b"# changed\n"}


@pytest.mark.parametrize("moment", ["before", "halfway", "after"])
def test_removing_after_an_interruption_leaves_the_existing_rules(env, monkeypatch, replaced, moment):
    folder, rel, _ = replaced
    write_tree(folder, {rel: ORIGINAL})
    interrupt_replace(env, monkeypatch, folder, rel, moment)

    install(env, "remove")

    assert (folder / rel).read_bytes() == ORIGINAL
    assert not (folder / ".agent-settings").exists()


def test_the_original_put_back_by_hand_is_still_a_conflict(env, bot):
    """Content equal to the backup only means an interrupted run while the record says so."""
    write_tree(bot, {"SOUL.md": ORIGINAL})
    install(env, "--replace")
    write_tree(bot, {"SOUL.md": ORIGINAL})
    assert conflict("SOUL.md", MODIFIED) in stopped(env)


# ------------------------------------------------------- US2: created again without an original


def check_ours(env, folder, rel, command: str) -> None:
    """The file is this tool's own: an update replaces it without a conflict, and the removal deletes it."""
    assert record(folder)["status"] == "complete"
    assert [entry["backup"] for entry in record(folder)["entries"] if entry["path"] == rel] == [False]
    if command == "update":
        source = env.source if folder == env.target else env.orca_source
        write_tree(source, {rel: "# new rules\n"})
        install(env)
        assert (folder / rel).read_bytes() == b"# new rules\n"
    install(env, "remove")
    assert not (folder / rel).exists()
    assert not (folder / ".agent-settings").exists()


@pytest.mark.parametrize("command", ["update", "remove"])
@pytest.mark.parametrize("again", [None, "before", "after"], ids=["finished", "before-writing", "after-writing"])
def test_a_file_created_after_its_original_was_deleted_is_ours(env, monkeypatch, replaced, again, command):
    folder, rel, wanted = replaced
    write_tree(folder, {rel: ORIGINAL})
    interrupt_replace(env, monkeypatch, folder, rel, "before")
    (folder / rel).unlink()
    if again:
        write = env.deploy.write_atomic

        def interrupted(path, data):
            if path != folder / rel:
                write(path, data)
                return
            if again == "after":
                write(path, data)
            raise OSError("interrupted")

        with monkeypatch.context() as patch:
            patch.setattr(env.deploy, "write_atomic", interrupted)
            assert env.run()[0] == 1
        assert record(folder)["status"] == "applying"
        assert [entry["backup"] for entry in record(folder)["entries"] if entry["path"] == rel] == [False]

    install(env)

    assert (folder / rel).read_bytes() == wanted
    check_ours(env, folder, rel, command)


@pytest.mark.parametrize("command", ["update", "remove"])
def test_a_deleted_file_without_its_backup_is_ours_when_created_again(env, replaced, command):
    folder, rel, _ = replaced
    write_tree(folder, {rel: ORIGINAL})
    install(env, "--replace")
    (folder / rel).unlink()
    (folder / ".agent-settings" / "backups" / rel).unlink()

    install(env, "--replace")

    check_ours(env, folder, rel, command)


def test_a_file_created_again_keeps_the_backup_of_its_original(env, replaced):
    folder, rel, wanted = replaced
    write_tree(folder, {rel: ORIGINAL})
    install(env, "--replace")
    (folder / rel).unlink()

    install(env, "--replace")

    assert (folder / rel).read_bytes() == wanted
    assert [entry["backup"] for entry in record(folder)["entries"] if entry["path"] == rel] == [True]
    install(env, "remove")
    assert (folder / rel).read_bytes() == ORIGINAL


# ------------------------------------------------------- US2: originals of files the project dropped


@pytest.fixture(params=["bot", "claude"])
def dropped(request, env, bot):
    """A file that replaced an original and that the project no longer has: its folder and its path here."""
    folder, source, rel = {
        "bot": (bot, env.orca_source, SKILL),
        "claude": (env.target, env.source, "skills/sdd-init/SKILL.md"),
    }[request.param]
    write_tree(folder, {rel: ORIGINAL})
    install(env, "--replace")
    (source / rel).unlink()
    return folder, rel


def check_original(env, folder, rel) -> None:
    """The original is back and forgotten, and neither another update nor the removal touches it."""
    assert (folder / rel).read_bytes() == ORIGINAL
    assert record(folder)["status"] == "complete"
    assert rel not in [entry["path"] for entry in record(folder)["entries"]]
    assert install(env).splitlines()[-1] == UP_TO_DATE
    install(env, "remove")
    assert (folder / rel).read_bytes() == ORIGINAL
    assert not (folder / ".agent-settings").exists()


@pytest.mark.parametrize("with_folder", [False, True], ids=["file", "folder"])
def test_an_update_restores_the_original_of_a_deleted_file(env, dropped, with_folder):
    folder, rel = dropped
    if with_folder:
        shutil.rmtree((folder / rel).parent)
        # Without --replace the other files of this folder would be conflicts of the bot.
        out = install(env, "--replace")
    else:
        (folder / rel).unlink()
        out = install(env)

    assert [line for line in env.lines(out, "restored") if line.endswith(rel)]
    check_original(env, folder, rel)


@pytest.mark.parametrize("moment", ["before", "after"])
def test_an_original_survives_an_interruption_around_its_restoration(env, monkeypatch, dropped, moment):
    folder, rel = dropped
    restore = env.deploy.restore_backup

    def interrupted(layout, path):
        if moment == "after":
            restore(layout, path)
        raise OSError("interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(env.deploy, "restore_backup", interrupted)
        assert env.run()[0] == 1
    assert record(folder)["status"] == "applying"
    assert (folder / rel).exists() == (moment == "after")

    install(env)

    check_original(env, folder, rel)


@pytest.mark.parametrize("command", [(), ("remove",)], ids=["update", "remove"])
def test_a_restored_original_equal_to_the_installed_file_is_kept(env, monkeypatch, bot, command):
    write_tree(bot, {SKILL: ORIGINAL})
    install(env, "--replace")
    write_tree(env.orca_source, {SKILL: ORIGINAL})
    install(env)
    (env.orca_source / SKILL).unlink()
    restore = env.deploy.restore_backup

    def interrupted(layout, path):
        restore(layout, path)
        if path == SKILL:
            raise OSError("interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(env.deploy, "restore_backup", interrupted)
        assert env.run(*command)[0] == 1

    install(env, *command)

    assert (bot / SKILL).read_bytes() == ORIGINAL


def test_a_directory_in_the_place_of_an_original_stops_everything(env, dropped):
    folder, rel = dropped
    (folder / rel).unlink()
    (folder / rel).mkdir()
    before = snapshot(env.home, with_mtime=True)
    assert env.run()[0] == 1
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("deleted", [True, False], ids=["deleted", "in-place"])
def test_a_new_folder_in_the_place_of_an_original_stops_everything(env, dropped, deleted):
    folder, rel = dropped
    source = env.source if folder == env.target else env.orca_source
    write_tree(source, {f"{rel}/new.md": "new\n"})
    if deleted:
        (folder / rel).unlink()
    before = snapshot(env.home, with_mtime=True)
    assert env.run()[0] == 1
    assert snapshot(env.home, with_mtime=True) == before


def test_removing_keeps_a_backup_the_record_does_not_know(env, dropped):
    """Earlier versions dropped the file from the record and left its original in backups/."""
    folder, rel = dropped
    (folder / rel).unlink()
    path = folder / ".agent-settings" / "manifest.json"
    data = record(folder)
    data["entries"] = [entry for entry in data["entries"] if entry["path"] != rel]
    path.write_text(json.dumps(data), encoding="utf-8")

    out = install(env, "remove")

    assert (folder / ".agent-settings" / "backups" / rel).read_bytes() == ORIGINAL
    assert not path.exists()
    assert out.splitlines()[-1].startswith("Originals that were not restored were kept in ")


# ------------------------------------------------------- US2: what the difference shows

# None of these is a real credential.
TOKEN = "ghp_" + "FakeFake12" * 3
KEY = ["-----BEGIN FAKE PRIVATE KEY-----", "Proc-Type: 4", "", "RkFLRUZBS0U=", "-----END FAKE PRIVATE KEY-----"]


def test_lines_that_look_like_a_secret_are_hidden_on_both_sides(env, bot):
    write_tree(env.orca_source, {"SOUL.md": "a\npassword = old-FAKE\nb\n"})
    write_tree(bot, {"SOUL.md": f"a\nuse {TOKEN}\nb\n"})
    lines = stopped(env)
    assert lines[3:-1] == ["@@ -1,3 +1,3 @@", " a", f"-{HIDDEN}", f"+{HIDDEN}", " b"]


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
@pytest.mark.parametrize("closed", [True, False], ids=["closed", "unclosed"])
def test_every_line_of_a_private_key_is_hidden(env, bot, newline, closed):
    key = KEY if closed else KEY[:-1]
    after = ["visible"] if closed else []
    write_tree(bot, {"SOUL.md": newline.join(["before", *key, *after])})
    out = "\n".join(stopped(env))
    assert not any(line in out for line in KEY if line)
    assert out.count(HIDDEN) == len([line for line in key if line])
    assert "+before" in out and ("+visible" in out) == closed


def test_the_rest_of_a_key_is_hidden_when_only_its_first_line_was_removed(env, bot):
    write_tree(env.orca_source, {"SOUL.md": "\n".join(KEY) + "\n"})
    write_tree(bot, {"SOUL.md": "\n".join(KEY[1:4])})
    out = "\n".join(stopped(env))
    assert not any(line in out for line in KEY if line)


def test_a_file_that_is_not_utf_8_has_no_content_shown(env, bot):
    write_tree(bot, {"SOUL.md": b"\xff\xfea\x00"})
    assert stopped(env) == [conflict("SOUL.md", FOREIGN), *header("SOUL.md"), "(binary files differ)", summary(1)]


def test_invisible_differences_are_shown(env, bot):
    write_tree(env.orca_source, {"SOUL.md": "one\ntwo\n"})
    write_tree(bot, {"SOUL.md": "\ufeffone\r\n\x1b[2Jtwo"})
    assert stopped(env)[3:-1] == [
        "@@ -1,2 +1,2 @@", "-one", "-two", "+\\ufeffone\\r", "+\\x1b[2Jtwo", "\\ No newline at end of file",
    ]


def test_lines_that_look_like_diff_headers_are_kept(env, bot):
    write_tree(env.orca_source, {"SOUL.md": "-- a\n"})
    write_tree(bot, {"SOUL.md": "++ b\n"})
    assert stopped(env)[3:-1] == ["@@ -1 +1 @@", "--- a", "+++ b"]


@pytest.mark.parametrize("encoding", ["ascii", "cp1252"])
def test_a_console_without_chinese_does_not_fail(env, bot, encoding):
    write_tree(bot, {"SOUL.md": "# 規則\n"})
    before = snapshot(env.home)
    # The real script with the content of this repo; HOME and USERPROFILE are the temporary home.
    environment = {**os.environ, "PYTHONIOENCODING": encoding, "PYTHONUTF8": "0"}
    done = subprocess.run([sys.executable, str(DEPLOY_PY)], env=environment, capture_output=True, timeout=60)
    assert done.returncode == 2, done.stderr
    assert b"+# \\u898f\\u5247" in done.stdout
    assert snapshot(env.home) == before


def test_the_secret_patterns_are_those_of_sdd_grill(deploy, sdd_grill):
    def plain(patterns):
        return [(pattern.pattern, pattern.flags) for pattern in patterns]

    assert plain(deploy.SECRET_PATTERNS) == plain(sdd_grill.SECRET_PATTERNS)


# ------------------------------------------------------- US3: without Orca or the bot

AGY_SKIPPED = "skipped   agy (no agy command on PATH; install agy, then run this again)"
NO_ORCA = (
    'skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)'
)
NO_BOT = 'skipped   orca (no bot named "Project Supervisor"; create it in Orca, then run this again)'


def no_bots_folder(env) -> None:
    write_tree(env.home / ".orca", {"settings.json": "{}\n"})


def empty_bots_folder(env) -> None:
    env.bots.mkdir(parents=True)


def only_another_bot(env) -> None:
    write_tree(env.make_bot("another", "Another bot"), OWN_FILES)


WITHOUT_THE_BOT = pytest.mark.parametrize(
    "prepare", [no_bots_folder, empty_bots_folder, only_another_bot], ids=["no-bots", "empty-bots", "other-bot"]
)


def test_without_orca_the_bot_part_is_skipped(env):
    out = install(env)

    assert out.splitlines()[-3:] == [AGY_SKIPPED, NO_ORCA, f"Installed: {len(DEFAULT_SOURCE)} created."]
    assert env.lines(out, "skipped") == [AGY_SKIPPED, NO_ORCA]
    assert (env.target / "CLAUDE.md").read_bytes() == DEFAULT_SOURCE["CLAUDE.md"].encode("utf-8")
    assert not (env.home / ".orca").exists()

    again = install(env)

    assert again.splitlines() == [AGY_SKIPPED, NO_ORCA, UP_TO_DATE]
    assert env.lines(install(env, "remove"), "skipped") == []
    assert not (env.home / ".orca").exists()


@WITHOUT_THE_BOT
def test_without_the_bot_orca_is_left_alone(env, prepare):
    prepare(env)
    before = snapshot(env.home / ".orca", with_mtime=True)

    out = install(env)

    assert out.splitlines()[-3:] == [AGY_SKIPPED, NO_BOT, f"Installed: {len(DEFAULT_SOURCE)} created."]
    assert env.lines(out, "skipped") == [AGY_SKIPPED, NO_BOT]
    assert (env.target / "CLAUDE.md").read_bytes() == DEFAULT_SOURCE["CLAUDE.md"].encode("utf-8")
    assert install(env).splitlines() == [AGY_SKIPPED, NO_BOT, UP_TO_DATE]
    assert env.lines(install(env, "remove"), "skipped") == []
    assert snapshot(env.home / ".orca", with_mtime=True) == before


@pytest.mark.parametrize("prepare", [None, no_bots_folder, empty_bots_folder, only_another_bot],
                         ids=["no-orca", "no-bots", "empty-bots", "other-bot"])
def test_a_bot_made_later_is_filled_by_the_next_run(env, prepare):
    if prepare:
        prepare(env)
    install(env)
    claude = snapshot(env.target, with_mtime=True)
    later = env.make_bot()

    out = install(env)

    assert deployed(later) == BOT_FILES
    assert env.lines(out, "skipped") == [AGY_SKIPPED]
    assert out.splitlines()[-1] == f"Installed: {len(BOT_FILES)} created."
    assert snapshot(env.target, with_mtime=True) == claude
    assert install(env).splitlines() == [AGY_SKIPPED, UP_TO_DATE]
    assert env.lines(install(env, "remove"), "skipped") == []
