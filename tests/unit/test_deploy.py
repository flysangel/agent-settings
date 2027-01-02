"""Unit tests for tools/deploy.py (spec 026). Every place is a folder in a temporary home."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from conftest import DEFAULT_AGY_SOURCE, DEFAULT_ORCA_SOURCE, DEFAULT_SOURCE, snapshot, write_tree

PLUGIN = "plugins/agent-settings"
SKIPPED_AGY = "skipped   agy (no agy command on PATH; install agy, then run this again)"
NO_ORCA = 'skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)'
NO_BOT = 'skipped   orca (no bot named "Project Supervisor"; create it in Orca, then run this again)'
UP_TO_DATE = "Already up to date."

# What each place gets from the default sources. The skills have nothing to rewrite for agy.
CLAUDE_FILES = {rel: text.encode("utf-8") for rel, text in DEFAULT_SOURCE.items()}
AGY_FILES = {
    **{f"plugins/{rel}": text.encode("utf-8") for rel, text in DEFAULT_AGY_SOURCE.items()},
    f"{PLUGIN}/rules/AGENTS.md": CLAUDE_FILES["CLAUDE.md"],
    **{f"{PLUGIN}/{rel}": data for rel, data in CLAUDE_FILES.items() if rel.startswith("skills/")},
}
BOT_FILES = {rel: text.encode("utf-8") for rel, text in DEFAULT_ORCA_SOURCE.items()}
EXPECTED = {"claude": CLAUDE_FILES, "agy": AGY_FILES, "bot": BOT_FILES}
PREFIX = {"claude": "~/.claude", "agy": "~/.gemini/config", "bot": "~/.orca/bots/project-supervisor"}
PLACES = list(EXPECTED)
# One file of each place that comes straight from the repo.
SAMPLE = {"claude": "CLAUDE.md", "agy": f"{PLUGIN}/plugin.json", "bot": "SOUL.md"}

# What the bot and Orca keep in the bot's folder.
OWN_FILES = {
    "MEMORY.md": "# 記憶\n",
    "memory/2020/log.md": "日誌\r\n",
    "AGENTS.md": "written by Orca\n",
    "skills/sdd-watch/state.json": '{"old": "state"}\n',
    "skills/sdd-watch/records/demo.jsonl": '{"old": "record"}\n',
    "skills/mine/SKILL.md": "the bot's own skill\n",
}


@pytest.fixture
def places(env) -> dict[str, Path]:
    """All three places can be installed; the bot already has files of its own."""
    env.install_agy()
    bot = env.make_bot()
    write_tree(bot, OWN_FILES)
    return {"claude": env.target, "agy": env.agy_target, "bot": bot}


def record_path(folder: Path) -> Path:
    return folder / ".agent-settings" / "manifest.json"


def record(folder: Path) -> dict[str, str]:
    data = json.loads(record_path(folder).read_text(encoding="utf-8"))
    assert set(data) == {"entries"}
    assert all(set(entry) == {"path", "sha256"} for entry in data["entries"])
    return {entry["path"]: entry["sha256"] for entry in data["entries"]}


def files(folder: Path) -> dict[str, bytes]:
    """The files in a place, without folders and the install record."""
    return {rel: data for rel, data in snapshot(folder).items()
            if data is not None and rel != ".agent-settings/manifest.json"}


def installed(folder: Path, name: str) -> dict[str, bytes]:
    return {rel: data for rel, data in files(folder).items() if rel in EXPECTED[name]}


def install(env) -> str:
    code, out = env.run()
    assert code == 0, out
    return out


def actions(out: str) -> list[str]:
    """The lines about files, without the skipped ones and the sentences."""
    return [line for line in out.splitlines() if re.match(r"(created|updated|deleted|conflict) +\S", line)]


def assert_up_to_date(env) -> None:
    before = snapshot(env.home, with_mtime=True)
    assert install(env).splitlines()[-1] == UP_TO_DATE
    assert snapshot(env.home, with_mtime=True) == before


# ------------------------------------------------------- US1: install and update


def test_a_fresh_install_fills_all_three_places(env, places):
    own = files(places["bot"])

    out = install(env)

    assert files(places["claude"]) == CLAUDE_FILES
    assert files(places["agy"]) == AGY_FILES
    assert files(places["bot"]) == {**own, **BOT_FILES}
    expected = [f"created   {PREFIX[name]}/{rel}" for name in PLACES for rel in sorted(EXPECTED[name])]
    assert out.splitlines() == [*expected, f"Installed: {len(expected)} created."]


def test_an_update_applies_changes_additions_and_removals_everywhere(env, places):
    install(env)
    write_tree(env.source, {"CLAUDE.md": "# Changed\n", "skills/sdd-new/SKILL.md": "new\n"})
    shutil.rmtree(env.source / "skills" / "sdd-grill")
    write_tree(env.orca_source, {"SOUL.md": "changed\n"})
    (env.orca_source / "skills/sdd-watch/scripts/check.py").unlink()

    out = install(env)

    assert out.splitlines() == [
        "deleted   ~/.claude/skills/sdd-grill/SKILL.md",
        "updated   ~/.claude/CLAUDE.md",
        "created   ~/.claude/skills/sdd-new/SKILL.md",
        f"deleted   ~/.gemini/config/{PLUGIN}/skills/sdd-grill/SKILL.md",
        f"updated   ~/.gemini/config/{PLUGIN}/rules/AGENTS.md",
        f"created   ~/.gemini/config/{PLUGIN}/skills/sdd-new/SKILL.md",
        "deleted   ~/.orca/bots/project-supervisor/skills/sdd-watch/scripts/check.py",
        "updated   ~/.orca/bots/project-supervisor/SOUL.md",
        "Installed: 2 created, 3 updated, 3 deleted.",
    ]
    assert (places["claude"] / "CLAUDE.md").read_bytes() == b"# Changed\n"
    assert (places["agy"] / PLUGIN / "rules/AGENTS.md").read_bytes() == b"# Changed\n"
    assert (places["bot"] / "SOUL.md").read_bytes() == b"changed\n"
    # No empty folders are left behind, and the files next to the deleted ones stay.
    assert not (places["claude"] / "skills/sdd-grill").exists()
    assert not (places["agy"] / PLUGIN / "skills/sdd-grill").exists()
    assert not (places["bot"] / "skills/sdd-watch/scripts").exists()
    assert (places["bot"] / "skills/sdd-watch/state.json").is_file()
    for folder in places.values():
        assert record(folder) == {rel: env.deploy.sha256_bytes((folder / rel).read_bytes()) for rel in record(folder)}
    assert_up_to_date(env)


def test_a_folder_with_other_files_stays_when_its_skill_is_dropped(env):
    install(env)
    cache = env.target / "skills/sdd-grill/scripts/__pycache__/x.pyc"
    write_tree(env.target, {cache.relative_to(env.target).as_posix(): b"made by python"})
    shutil.rmtree(env.source / "skills" / "sdd-grill")

    install(env)

    assert cache.read_bytes() == b"made by python"
    assert not (env.target / "skills/sdd-grill/SKILL.md").exists()


def test_a_file_can_become_a_folder_with_the_same_name(env):
    write_tree(env.source, {"skills/demo": "a file\n"})
    install(env)
    (env.source / "skills/demo").unlink()
    write_tree(env.source, {"skills/demo/SKILL.md": "in a folder\n"})

    out = install(env)

    assert actions(out) == ["deleted   ~/.claude/skills/demo", "created   ~/.claude/skills/demo/SKILL.md"]
    assert (env.target / "skills/demo/SKILL.md").read_bytes() == b"in a folder\n"


def test_running_again_without_changes_writes_nothing(env, places):
    install(env)
    before = snapshot(env.home, with_mtime=True)

    for _ in range(3):
        assert install(env) == f"{UP_TO_DATE}\n"

    assert snapshot(env.home, with_mtime=True) == before


def test_places_that_do_not_exist_are_skipped(env):
    out = install(env)

    assert files(env.target) == CLAUDE_FILES
    assert out.splitlines()[-3:] == [SKIPPED_AGY, NO_ORCA, f"Installed: {len(CLAUDE_FILES)} created."]
    assert install(env).splitlines() == [SKIPPED_AGY, NO_ORCA, UP_TO_DATE]
    assert sorted(path.name for path in env.home.iterdir()) == [".claude"]


@pytest.mark.parametrize("content", [
    None, b'{"name": "Somebody else"}', b'{"name": "project supervisor"}', b"{not json", b"[]", b"\xff\xfe",
], ids=["no-bots", "other-name", "other-case", "not-json", "not-an-object", "not-utf-8"])
def test_orca_without_the_bot_is_skipped(env, content):
    write_tree(env.home, {".orca/settings.json": "{}\n"})
    if content is not None:
        write_tree(env.bots, {"someone/bot.json": content})
    before = snapshot(env.home / ".orca", with_mtime=True)

    assert NO_BOT in install(env).splitlines()

    assert snapshot(env.home / ".orca", with_mtime=True) == before


def test_the_folder_name_of_the_bot_does_not_matter(env):
    env.make_bot("someone", "Somebody else")
    bot = env.make_bot("bot-1")

    install(env)

    assert installed(bot, "bot") == BOT_FILES
    assert not (env.bots / "someone" / "SOUL.md").exists()


def test_installed_files_stay_when_agy_is_gone(env, places):
    install(env)
    env.uninstall_agy()
    before = snapshot(places["agy"], with_mtime=True)
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})

    assert SKIPPED_AGY in install(env).splitlines()

    assert snapshot(places["agy"], with_mtime=True) == before


def test_gitkeep_and_pycache_are_not_deployed(env, places):
    ignored = {"skills/.gitkeep": "", "skills/sdd-init/scripts/__pycache__/x.pyc": b"from the repo"}
    write_tree(env.source, ignored)
    write_tree(env.agy_source, {"agent-settings/hooks/__pycache__/x.pyc": b"from the repo"})
    write_tree(env.orca_source, {"skills/.gitkeep": ""})
    write_tree(env.target, {"skills/sdd-init/scripts/__pycache__/x.pyc": b"made by python"})

    install(env)

    assert files(places["claude"]) == {**CLAUDE_FILES, "skills/sdd-init/scripts/__pycache__/x.pyc": b"made by python"}
    assert files(places["agy"]) == AGY_FILES
    assert installed(places["bot"], "bot") == BOT_FILES
    assert not (places["bot"] / "skills/.gitkeep").exists()


def test_a_source_below_a_folder_named_pycache_is_still_deployed(env, tmp_path):
    shutil.move(tmp_path / "repo", tmp_path / "__pycache__")
    env.source = tmp_path / "__pycache__" / "claude"

    install(env)

    assert files(env.target) == CLAUDE_FILES


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_only_skill_md_is_rewritten_for_agy(env, places, newline):
    text = newline.join([
        "---", "name: demo", "disable-model-invocation: true", "---", "",
        'uv run "${CLAUDE_SKILL_DIR}/scripts/demo.py"', "disable-model-invocation: true", "---", "中文", "",
    ])
    write_tree(env.source, {
        "skills/demo/SKILL.md": text.encode("utf-8"),
        "skills/demo/README.md": text.encode("utf-8"),
        "skills/demo/parts/SKILL.md": text.encode("utf-8"),
    })

    install(env)

    folder = places["agy"] / PLUGIN / "skills/demo"
    expected = newline.join([
        "---", "name: demo", "---", "",
        f'uv run "{folder.as_posix()}/scripts/demo.py"', "disable-model-invocation: true", "---", "中文", "",
    ])
    assert (folder / "SKILL.md").read_bytes() == expected.encode("utf-8")
    for path in (folder / "README.md", folder / "parts/SKILL.md", places["claude"] / "skills/demo/SKILL.md"):
        assert path.read_bytes() == text.encode("utf-8")
    assert_up_to_date(env)


def test_the_record_has_only_relative_paths_and_hashes(env, places):
    install(env)

    for name, folder in places.items():
        text = record_path(folder).read_bytes().decode("utf-8")
        assert env.home.name not in text and "\\" not in text and "\r" not in text
        assert record(folder) == {rel: env.deploy.sha256_bytes(data) for rel, data in EXPECTED[name].items()}
        assert list(record(folder)) == sorted(record(folder))


def make_old_record(env, folder: Path, **changes) -> dict[str, bytes]:
    """Give a place the record of the previous version and its copies. Returns those copies."""
    entries = [{"path": rel, "sha256": value, "backup": rel == "CLAUDE.md"} for rel, value in record(folder).items()]
    data = {"schema": 1, "status": "complete", "repo_commit": "0" * 40, "entries": entries,
            "created_dirs": [".", "skills"], **changes}
    record_path(folder).write_bytes(json.dumps(data, indent=2).encode("utf-8"))
    copies = {"backups/CLAUDE.md": b"original\n", "discarded/20260101T000000Z/CLAUDE.md": b"edited\r\n"}
    write_tree(folder / ".agent-settings", copies)
    return copies


def test_the_record_of_the_previous_version_is_used_as_it_is(env, places):
    install(env)
    copies = {name: make_old_record(env, folder) for name, folder in places.items()}
    assert_up_to_date(env)
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})
    (env.source / "skills/sdd-grill/SKILL.md").unlink()
    write_tree(env.orca_source, {"SOUL.md": "changed\n"})

    out = install(env)

    assert out.splitlines()[-1] == "Installed: 3 updated, 2 deleted."
    for name, folder in places.items():
        assert record(folder)  # written in the new format
        state = {rel: data for rel, data in snapshot(folder / ".agent-settings").items() if data is not None}
        state.pop("manifest.json")
        assert state == copies[name]


def test_arguments_are_refused_without_writing(env, places):
    before = snapshot(env.home, with_mtime=True)

    for args in (["remove"], ["--replace"], ["remove", "--replace"], ["--help"], [""]):
        env.capsys.readouterr()
        assert env.deploy.main(args, source=env.source, target=env.target) == 1
        captured = env.capsys.readouterr()
        assert captured.out == ""
        assert captured.err == "usage: deploy.py\n"

    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("missing", ["source", "agy_source", "orca_source"])
def test_a_missing_source_folder_stops_before_anything_is_written(env, places, missing):
    install(env)
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})
    shutil.rmtree(getattr(env, missing))
    before = snapshot(env.home, with_mtime=True)

    env.capsys.readouterr()
    assert env.deploy.main([], source=env.source, target=env.target) == 1

    captured = env.capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: ")
    assert snapshot(env.home, with_mtime=True) == before


def test_a_failed_write_stops_and_the_next_run_continues(env, places, monkeypatch):
    real = env.deploy.write_atomic

    def full_disk(path, data):
        if path.name == "plugin.json":
            raise OSError(28, "No space left on device")
        real(path, data)

    env.capsys.readouterr()
    with monkeypatch.context() as patch:
        patch.setattr(env.deploy, "write_atomic", full_disk)
        assert env.deploy.main([], source=env.source, target=env.target) == 1
    assert env.capsys.readouterr().err.startswith("error: ")
    assert installed(places["bot"], "bot") == {}

    install(env)

    for name, folder in places.items():
        assert installed(folder, name) == EXPECTED[name]


@pytest.mark.parametrize("recorded", [True, False], ids=["after-the-record", "before-the-record"])
@pytest.mark.parametrize("step", range(4), ids=["delete", "update", "create", "update-again"])
def test_an_interrupted_update_is_finished_by_running_again(env, monkeypatch, step, recorded):
    install(env)
    write_tree(env.target, {"notes.txt": "mine\n"})
    (env.source / "skills/sdd-init/README.md").unlink()
    write_tree(env.source, {"CLAUDE.md": "v2\n", "skills/new/SKILL.md": "new\n", "skills/sdd-init/SKILL.md": "v2\n"})
    real = env.deploy.save_record
    saved = []

    def interrupted(target, entries):
        if len(saved) == step and not recorded:
            raise KeyboardInterrupt
        real(target, entries)
        if len(saved) == step:
            raise KeyboardInterrupt
        saved.append(target)

    with monkeypatch.context() as patch:
        patch.setattr(env.deploy, "save_record", interrupted)
        with pytest.raises(KeyboardInterrupt):
            env.run()

    if step == 2 and not recorded:
        # A new file that did not get into the record cannot be told from somebody else's.
        code, out = env.run()
        assert code == 2
        assert actions(out) == ["conflict  ~/.claude/skills/new/SKILL.md (not installed by this tool)"]
        (env.target / "skills/new/SKILL.md").unlink()
    out = install(env)

    assert "modified since install" not in out
    expected = {path.relative_to(env.source).as_posix(): path.read_bytes()
                for path in env.source.rglob("*") if path.is_file()}
    assert files(env.target) == {**expected, "notes.txt": b"mine\n"}
    assert set(record(env.target)) == set(expected)
    assert_up_to_date(env)


# ------------------------------------------------------- US2: modified files are overwritten and listed


def test_modified_files_are_overwritten_and_listed_once(env, places):
    install(env)
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})  # some modified files also changed in the repo
    edited = {
        "claude": ["CLAUDE.md", "skills/sdd-init/README.md"],
        "agy": [f"{PLUGIN}/plugin.json", f"{PLUGIN}/rules/AGENTS.md"],
        "bot": ["SOUL.md", "skills/sdd-watch/SKILL.md"],
    }
    for name, rels in edited.items():
        write_tree(places[name], {rel: "secret words\n" for rel in rels})
    before = {path for path in snapshot(env.home)}

    out = install(env)

    marked = [f"updated   {PREFIX[name]}/{rel} (modified since install)" for name in PLACES for rel in edited[name]]
    assert out.splitlines() == [*marked, "Installed: 6 updated."]
    assert "secret" not in out
    assert set(snapshot(env.home)) == before  # no copies
    assert (places["claude"] / "CLAUDE.md").read_bytes() == b"# Changed\n"
    assert (places["agy"] / PLUGIN / "rules/AGENTS.md").read_bytes() == b"# Changed\n"
    assert (places["agy"] / PLUGIN / "plugin.json").read_bytes() == AGY_FILES[f"{PLUGIN}/plugin.json"]
    assert installed(places["bot"], "bot") == BOT_FILES
    assert_up_to_date(env)


def test_a_modified_file_the_repo_dropped_is_deleted_and_listed(env, places):
    write_tree(env.source, {"skills/old/SKILL.md": "old\n", "skills/old/README.md": "old\n"})
    write_tree(env.orca_source, {"old.md": "old\n"})
    install(env)
    write_tree(places["claude"], {"skills/old/README.md": "edited\n"})
    write_tree(places["bot"], {"old.md": "edited\n"})
    shutil.rmtree(env.source / "skills/old")
    (env.orca_source / "old.md").unlink()

    out = install(env)

    assert actions(out) == [
        "deleted   ~/.claude/skills/old/README.md (modified since install)",
        "deleted   ~/.claude/skills/old/SKILL.md",
        f"deleted   ~/.gemini/config/{PLUGIN}/skills/old/README.md",
        f"deleted   ~/.gemini/config/{PLUGIN}/skills/old/SKILL.md",
        "deleted   ~/.orca/bots/project-supervisor/old.md (modified since install)",
    ]
    assert not (places["claude"] / "skills/old").exists()
    assert not (places["bot"] / "old.md").exists()


def test_a_change_of_the_bot_taken_back_into_the_repo_is_not_listed(env, places):
    install(env)
    write_tree(places["bot"], {"SOUL.md": "improved\n"})
    write_tree(env.orca_source, {"SOUL.md": "improved\n"})
    modified = (places["bot"] / "SOUL.md").stat().st_mtime_ns

    assert install(env) == f"{UP_TO_DATE}\n"

    assert (places["bot"] / "SOUL.md").stat().st_mtime_ns == modified
    assert record(places["bot"])["SOUL.md"] == env.deploy.sha256_bytes(b"improved\n")
    # The record knows the new content: the next change of the repo is an ordinary update.
    write_tree(env.orca_source, {"SOUL.md": "next\n"})
    assert actions(install(env)) == ["updated   ~/.orca/bots/project-supervisor/SOUL.md"]


def test_deleted_files_are_created_again(env, places):
    install(env)
    for name, folder in places.items():
        (folder / SAMPLE[name]).unlink()

    out = install(env)

    assert actions(out) == [f"created   {PREFIX[name]}/{SAMPLE[name]}" for name in PLACES]
    for name, folder in places.items():
        assert installed(folder, name) == EXPECTED[name]


def test_a_dropped_file_that_is_already_gone_only_leaves_the_record(env):
    install(env)
    (env.source / "skills/sdd-grill/SKILL.md").unlink()
    (env.target / "skills/sdd-grill/SKILL.md").unlink()

    assert install(env).splitlines()[-1] == UP_TO_DATE

    assert "skills/sdd-grill/SKILL.md" not in record(env.target)


# ------------------------------------------------------- US3: files of somebody else


def stopped_line(name: str) -> str:
    return f"Nothing was written to {PREFIX[name]}. Move or delete these files, then run this again."


def conflict(name: str, rel: str) -> str:
    return f"conflict  {PREFIX[name]}/{rel} (not installed by this tool)"


@pytest.mark.parametrize("same", [False, True], ids=["different", "same-content"])
@pytest.mark.parametrize("name", PLACES)
def test_a_foreign_file_stops_only_its_own_place(env, places, name, same):
    rel = SAMPLE[name]
    write_tree(places[name], {rel: EXPECTED[name][rel] if same else b"mine\n"})
    before = snapshot(places[name], with_mtime=True)

    code, out = env.run()

    assert code == 2
    lines = out.splitlines()
    at = lines.index(conflict(name, rel))
    assert lines[at + 1] == stopped_line(name)
    assert len(env.lines(out, "conflict")) == 1
    assert snapshot(places[name], with_mtime=True) == before
    others = [other for other in PLACES if other != name]
    for other in others:
        assert installed(places[other], other) == EXPECTED[other]
    assert lines[-1] == f"Installed: {sum(len(EXPECTED[other]) for other in others)} created."
    # With nothing left to do elsewhere there is no summary.
    code, out = env.run()
    assert code == 2
    assert out.splitlines() == [conflict(name, rel), stopped_line(name)]

    (places[name] / rel).unlink()
    install(env)

    assert installed(places[name], name) == EXPECTED[name]


def test_every_conflict_is_listed_and_an_update_stops_as_a_whole(env):
    install(env)
    write_tree(env.source, {"a.md": "a\n", "b.md": "b\n"})
    (env.source / "skills/sdd-grill/SKILL.md").unlink()
    write_tree(env.target, {"a.md": "mine\n", "b.md": "mine\n", "CLAUDE.md": "edited\n"})
    before = snapshot(env.target, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert out.splitlines() == [
        conflict("claude", "a.md"), conflict("claude", "b.md"), stopped_line("claude"), SKIPPED_AGY, NO_ORCA]
    assert snapshot(env.target, with_mtime=True) == before


def test_a_folder_in_the_place_of_a_file_is_a_conflict(env, places):
    install(env)
    (places["claude"] / "CLAUDE.md").unlink()
    write_tree(places["claude"], {"CLAUDE.md/mine.txt": "mine\n"})
    # Also for a file the repo dropped.
    (env.orca_source / "SOUL.md").unlink()
    (places["bot"] / "SOUL.md").unlink()
    (places["bot"] / "SOUL.md").mkdir()
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert out.splitlines() == [
        conflict("claude", "CLAUDE.md"), stopped_line("claude"), conflict("bot", "SOUL.md"), stopped_line("bot")]
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("blocker", [
    ".gemini", ".gemini/config", ".gemini/config/plugins", f".gemini/config/{PLUGIN}/skills",
    ".gemini/config/.agent-settings",
])
def test_a_file_in_the_place_of_a_folder_is_a_conflict(env, places, blocker):
    write_tree(env.home, {blocker: "mine\n"})

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == [f"conflict  ~/{blocker} (not installed by this tool)"]
    assert stopped_line("agy") in out.splitlines()
    assert {path: data for path, data in snapshot(env.home / ".gemini").items() if data is not None} == (
        {} if blocker == ".gemini" else {blocker.removeprefix(".gemini/"): b"mine\n"})
    assert installed(places["claude"], "claude") == CLAUDE_FILES
    assert installed(places["bot"], "bot") == BOT_FILES


def test_a_folder_in_the_place_of_the_record_is_a_conflict(env):
    record_path(env.target).mkdir(parents=True)

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == [conflict("claude", ".agent-settings/manifest.json")]
    assert files(env.target) == {}


@pytest.mark.parametrize("was_installed", [False, True], ids=["new", "was-installed"])
def test_a_broken_link_is_a_conflict(env, tmp_path, was_installed):
    if was_installed:
        install(env)
        (env.target / "CLAUDE.md").unlink()
    env.target.mkdir(exist_ok=True)
    link = env.target / "CLAUDE.md"
    try:
        link.symlink_to(tmp_path / "nowhere")
    except OSError:
        pytest.skip("symbolic links need extra rights here")

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == [conflict("claude", "CLAUDE.md")]
    assert link.is_symlink()
    assert not (tmp_path / "nowhere").exists()


def test_two_bots_with_the_name_stop_only_the_bot(env, places):
    other = env.make_bot("second")
    before = snapshot(env.bots, with_mtime=True)

    code, out = env.run()

    assert code == 2
    reason = '(more than one bot named "Project Supervisor")'
    lines = out.splitlines()
    assert lines[-4:-1] == [
        f"conflict  ~/.orca/bots/project-supervisor {reason}",
        f"conflict  ~/.orca/bots/second {reason}",
        "Nothing was written to these bots. Keep only one bot with this name, then run this again.",
    ]
    assert snapshot(env.bots, with_mtime=True) == before
    assert files(places["claude"]) == CLAUDE_FILES
    assert files(places["agy"]) == AGY_FILES

    shutil.rmtree(other)
    install(env)

    assert installed(places["bot"], "bot") == BOT_FILES


@pytest.mark.parametrize("content", [
    None, b"{not json", b"\xff", b"[]", b"{}", b'{"entries": [{"path": "CLAUDE.md"}]}', "applying",
], ids=["missing", "not-json", "not-utf-8", "not-an-object", "no-entries", "no-hash", "interrupted-old-version"])
def test_without_a_usable_record_existing_files_are_conflicts(env, content):
    install(env)
    if content is None:
        record_path(env.target).unlink()
    elif content == "applying":
        make_old_record(env, env.target, status="applying")
    else:
        record_path(env.target).write_bytes(content)
    before = snapshot(env.target, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == [conflict("claude", rel) for rel in sorted(CLAUDE_FILES)]
    assert snapshot(env.target, with_mtime=True) == before


def test_an_install_under_the_old_name_is_an_ordinary_conflict(env):
    install(env)
    (env.target / ".agent-settings").rename(env.target / ".claude-settings")
    write_tree(env.home, {".claude-settings/.git/HEAD": "ref: refs/heads/main\n"})
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == [conflict("claude", rel) for rel in sorted(CLAUDE_FILES)]
    assert snapshot(env.home, with_mtime=True) == before
