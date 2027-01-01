"""Unit tests for the agy part of tools/deploy.py (specs 017 and 020)."""

from __future__ import annotations

import json
import os
import shutil

import pytest

from conftest import DEFAULT_AGY_SOURCE, DEFAULT_SOURCE, snapshot, write_tree

PREFIX = "~/.gemini/config/"
PLUGIN = "plugins/agent-settings"
RULES = f"{PLUGIN}/rules/AGENTS.md"
SKIPPED = "skipped   agy (no agy command on PATH; install agy, then run this again)"
SKIPPED_ORCA = 'skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)'
UP_TO_DATE = "Already up to date."

# Every file deployed to agy, relative to the target folder. The rules are the shared preferences.
# The skills of DEFAULT_SOURCE have nothing to rewrite, so they arrive unchanged.
AGY_FILES = {
    **{f"plugins/{rel}": content.encode("utf-8") for rel, content in DEFAULT_AGY_SOURCE.items()},
    RULES: DEFAULT_SOURCE["CLAUDE.md"].encode("utf-8"),
    **{
        f"{PLUGIN}/{rel}": content.encode("utf-8")
        for rel, content in DEFAULT_SOURCE.items()
        if rel.startswith("skills/")
    },
}


def agy_manifest(env) -> dict:
    path = env.agy_state / "manifest.json"
    assert path.is_file(), "agy has no install record"
    return json.loads(path.read_text(encoding="utf-8"))


def deployed_to_agy(env) -> dict:
    """The files below the agy target, without folders and the install record."""
    return {
        rel: content
        for rel, content in snapshot(env.agy_target).items()
        if not rel.endswith("/") and not rel.startswith(".agent-settings/")
    }


def install_both(env) -> None:
    env.install_agy()
    code, out = env.run()
    assert code == 0, out
    assert deployed_to_agy(env) == AGY_FILES


# ------------------------------------------------------- US1: install and update


def test_install_deploys_both_parts(env):
    env.install_agy()

    code, out = env.run()

    assert code == 0
    for rel, content in DEFAULT_SOURCE.items():
        assert (env.target / rel).read_bytes() == content.encode("utf-8")
    assert deployed_to_agy(env) == AGY_FILES
    assert (env.agy_target / RULES).read_bytes() == (env.source / "CLAUDE.md").read_bytes()
    record = agy_manifest(env)
    assert record["status"] == "complete"
    assert sorted(e["path"] for e in record["entries"]) == sorted(AGY_FILES)
    claude_record = json.loads((env.state / "manifest.json").read_text(encoding="utf-8"))
    assert sorted(e["path"] for e in claude_record["entries"]) == sorted(DEFAULT_SOURCE)


def test_output_has_the_agy_prefix_and_one_summary(env):
    env.install_agy()

    code, out = env.run()

    assert code == 0
    created = sorted(line.split()[1] for line in env.lines(out, "created"))
    assert created == sorted([*DEFAULT_SOURCE, *(PREFIX + rel for rel in AGY_FILES)])
    assert env.lines(out, "skipped") == [SKIPPED_ORCA]
    total = len(DEFAULT_SOURCE) + len(AGY_FILES)
    assert env.lines(out, "Installed:") == [f"Installed: {total} created."]
    assert out.splitlines()[-1] == f"Installed: {total} created."
    assert str(env.home) not in out
    assert "\\" not in out


def test_changed_preferences_update_both_parts(env):
    install_both(env)
    write_tree(env.source, {"CLAUDE.md": "# Changed 偏好\r\n"})

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == ["updated   CLAUDE.md", f"updated   {PREFIX}{RULES}", SKIPPED_ORCA, "Installed: 2 updated."]
    expected = "# Changed 偏好\r\n".encode("utf-8")
    assert (env.target / "CLAUDE.md").read_bytes() == expected
    assert deployed_to_agy(env) == {**AGY_FILES, RULES: expected}


def test_repeated_runs_change_nothing(env):
    install_both(env)
    before = snapshot(env.home, with_mtime=True)

    for _ in range(3):
        code, out = env.run()
        assert code == 0
        assert out.splitlines() == [SKIPPED_ORCA, UP_TO_DATE]

    assert snapshot(env.home, with_mtime=True) == before


def test_existing_agy_files_are_left_alone(env):
    existing = {
        ".gemini/GEMINI.md": "my rules\n",
        ".gemini/config/hooks.json": '{"mine": {}}\n',
        ".gemini/config/AGENTS.md": "my agents\n",
        ".gemini/config/config.json": '{"mine": true}\n',
        ".gemini/config/plugins/other/plugin.json": '{"name": "other"}\n',
        ".gemini/config/plugins/other/rules/AGENTS.md": "other rules\n",
    }
    write_tree(env.home, existing)

    def existing_now() -> dict:
        files = snapshot(env.home, with_mtime=True)
        return {rel: files.get(rel) for rel in existing}

    before = existing_now()
    env.install_agy()

    code, out = env.run()

    assert code == 0, out
    assert (env.agy_target / RULES).is_file()
    assert existing_now() == before

    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})
    write_tree(env.agy_source, {"agent-settings/hooks.json": '{"changed": {}}\n'})
    code, out = env.run()

    assert code == 0, out
    assert (env.agy_target / RULES).read_bytes() == b"# Changed\n"
    assert (env.agy_target / PLUGIN / "hooks.json").read_bytes() == b'{"changed": {}}\n'
    assert existing_now() == before


# ------------------------------------------------------- US1: without agy


def test_without_agy_only_claude_is_installed(env):
    code, out = env.run()

    assert code == 0
    for rel, content in DEFAULT_SOURCE.items():
        assert (env.target / rel).read_bytes() == content.encode("utf-8")
    assert not (env.home / ".gemini").exists()
    assert env.lines(out, "skipped") == [SKIPPED, SKIPPED_ORCA]
    assert out.splitlines()[-1] == f"Installed: {len(DEFAULT_SOURCE)} created."


def test_repeated_runs_without_agy_still_say_it_was_skipped(env):
    assert env.run()[0] == 0
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == [SKIPPED, SKIPPED_ORCA, UP_TO_DATE]
    assert snapshot(env.home, with_mtime=True) == before


def test_agy_installed_later_is_added_by_the_next_run(env):
    assert env.run()[0] == 0
    claude = snapshot(env.target, with_mtime=True)
    env.install_agy()

    code, out = env.run()

    assert code == 0
    assert deployed_to_agy(env) == AGY_FILES
    assert sorted(line.split()[1] for line in env.lines(out, "created")) == sorted(PREFIX + rel for rel in AGY_FILES)
    assert env.lines(out, "skipped") == [SKIPPED_ORCA]
    assert out.splitlines()[-1] == f"Installed: {len(AGY_FILES)} created."
    assert snapshot(env.target, with_mtime=True) == claude


def test_deployed_files_stay_when_agy_is_gone(env):
    install_both(env)
    before = snapshot(env.agy_target, with_mtime=True)
    env.uninstall_agy()
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})
    (env.agy_source / "agent-settings" / "hooks.json").unlink()

    code, out = env.run()

    assert code == 0
    assert out.splitlines()[-1] == "Installed: 1 updated."
    assert env.lines(out, "skipped") == [SKIPPED, SKIPPED_ORCA]
    assert env.lines(out, "updated") == ["updated   CLAUDE.md"]
    assert env.lines(out, "deleted") == []
    assert snapshot(env.agy_target, with_mtime=True) == before


# ------------------------------------------------------- US1: interrupted and invalid


def test_interrupted_agy_part_is_completed(env):
    install_both(env)
    write_tree(env.source, {"CLAUDE.md": "# v2\n"})
    write_tree(env.agy_source, {"agent-settings/plugin.json": '{"name": "v2"}\n'})
    # Claude is complete; agy stopped after the journal and its first file were written.
    env.uninstall_agy()
    assert env.run()[0] == 0
    env.install_agy()
    changed = {f"{PLUGIN}/plugin.json": b'{"name": "v2"}\n', RULES: b"# v2\n"}
    data = agy_manifest(env)
    data["status"] = "applying"
    for entry in data["entries"]:
        if entry["path"] in changed:
            entry["previous"] = entry["sha256"]
            entry["sha256"] = env.deploy.sha256_bytes(changed[entry["path"]])
    (env.agy_state / "manifest.json").write_bytes(json.dumps(data).encode("utf-8"))
    write_tree(env.agy_target, {f"{PLUGIN}/plugin.json": changed[f"{PLUGIN}/plugin.json"]})
    claude = snapshot(env.target, with_mtime=True)

    code, out = env.run()

    assert code == 0
    assert env.lines(out, "conflict") == []
    assert deployed_to_agy(env) == {**AGY_FILES, **changed}
    record = agy_manifest(env)
    assert record["status"] == "complete"
    assert all("previous" not in e for e in record["entries"])
    assert snapshot(env.target, with_mtime=True) == claude
    assert env.run()[1].splitlines() == [SKIPPED_ORCA, UP_TO_DATE]


def test_rules_in_the_agy_source_stop_the_install(env):
    # The rules come from the shared preferences; a second source for the same file is an error.
    write_tree(env.agy_source, {"agent-settings/rules/AGENTS.md": "a second source\n"})
    env.install_agy()

    code, _ = env.run()

    assert code == 1
    assert snapshot(env.home) == {}


# ------------------------------------------------------- US3: conflicts

PLUGIN_JSON = f"{PLUGIN}/plugin.json"
FOREIGN = "not installed by this tool"
MODIFIED = "modified since install"


def conflict_summary(count: int) -> str:
    noun = "conflict" if count == 1 else "conflicts"
    return f"{count} {noun}. Nothing was written. Re-run with --replace to overwrite (originals are backed up)."


@pytest.mark.parametrize(
    "existing, conflicts",
    [
        ({f".gemini/config/{PLUGIN_JSON}": "mine\n"}, [PREFIX + PLUGIN_JSON]),
        ({".claude/CLAUDE.md": "mine\n"}, ["CLAUDE.md"]),
        (
            {".claude/CLAUDE.md": "mine\n", f".gemini/config/{PLUGIN_JSON}": "mine\n"},
            ["CLAUDE.md", PREFIX + PLUGIN_JSON],
        ),
    ],
    ids=["agy", "claude", "both"],
)
def test_a_foreign_file_in_one_part_blocks_both(env, existing, conflicts):
    write_tree(env.home, existing)
    env.install_agy()
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert out.splitlines() == [*(f"conflict  {c} ({FOREIGN})" for c in conflicts), conflict_summary(len(conflicts))]
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("args", [(), ("remove",)], ids=["update", "remove"])
@pytest.mark.parametrize(
    "edited, conflicts",
    [
        ([f".gemini/config/{RULES}"], [PREFIX + RULES]),
        ([".claude/CLAUDE.md"], ["CLAUDE.md"]),
        ([".claude/CLAUDE.md", f".gemini/config/{RULES}"], ["CLAUDE.md", PREFIX + RULES]),
    ],
    ids=["agy", "claude", "both"],
)
def test_a_manual_edit_in_one_part_blocks_both(env, edited, conflicts, args):
    install_both(env)
    write_tree(env.home, {rel: "edited by hand\n" for rel in edited})
    write_tree(env.source, {"skills/sdd-init/SKILL.md": "---\nname: sdd-init\n---\nv2\n"})
    write_tree(env.agy_source, {"agent-settings/hooks.json": '{"v2": {}}\n'})
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run(*args)

    assert code == 2
    assert out.splitlines() == [*(f"conflict  {c} ({MODIFIED})" for c in conflicts), conflict_summary(len(conflicts))]
    assert snapshot(env.home, with_mtime=True) == before


def test_an_agy_conflict_also_blocks_the_migration(env):
    env.make_old_install()
    env.install_agy()
    write_tree(env.agy_target, {PLUGIN_JSON: "mine\n"})
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "migrated") == []
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("args", [(), ("--replace",)], ids=["install", "replace"])
@pytest.mark.parametrize(
    "existing, shown",
    [
        (f"{PLUGIN_JSON}/notes.txt", PREFIX + PLUGIN_JSON),  # a folder where a file goes
        ("plugins", f"{PREFIX}plugins"),  # a file where a folder goes
    ],
    ids=["folder", "file"],
)
def test_something_in_the_way_of_agy_stops_both_parts(env, existing, shown, args):
    write_tree(env.agy_target, {existing: "mine\n"})
    env.install_agy()
    before = snapshot(env.home, with_mtime=True)

    env.capsys.readouterr()
    code = env.deploy.main(list(args), source=env.source, target=env.target)
    error = env.capsys.readouterr().err

    assert code == 1
    assert error.rstrip().endswith(f": {shown}")
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("args", [(), ("--replace",)], ids=["install", "replace"])
@pytest.mark.parametrize("blocker", [".gemini", ".gemini/config"], ids=["above-the-target", "target"])
def test_a_file_at_or_above_the_agy_target_stops_both_parts(env, blocker, args):
    write_tree(env.home, {blocker: "mine\n"})
    env.install_agy()
    before = snapshot(env.home, with_mtime=True)

    env.capsys.readouterr()
    code = env.deploy.main(list(args), source=env.source, target=env.target)
    error = env.capsys.readouterr().err

    assert code == 1
    assert error.rstrip().endswith(f": ~/{blocker}")
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("args", [(), ("--replace",)], ids=["install", "replace"])
@pytest.mark.parametrize(
    "existing, shown",
    [
        (".agent-settings", ".agent-settings"),
        (".agent-settings/backups", ".agent-settings/backups"),
        (".agent-settings/backups/plugins", ".agent-settings/backups/plugins"),
        (".agent-settings/discarded", ".agent-settings/discarded"),
        (".agent-settings/manifest.json/notes.txt", ".agent-settings/manifest.json"),  # a folder where a file goes
        (f".agent-settings/backups/{PLUGIN_JSON}/notes.txt", f".agent-settings/backups/{PLUGIN_JSON}"),
    ],
    ids=["record", "backups", "inside-backups", "discarded", "manifest-folder", "backup-folder"],
)
def test_something_in_the_way_of_the_agy_record_stops_both_parts(env, existing, shown, args):
    # The foreign plugin.json makes --replace need a backup.
    write_tree(env.agy_target, {existing: "mine\n", PLUGIN_JSON: "mine\n"})
    env.install_agy()
    before = snapshot(env.home, with_mtime=True)

    env.capsys.readouterr()
    code = env.deploy.main(list(args), source=env.source, target=env.target)
    error = env.capsys.readouterr().err

    assert code == 1
    assert error.rstrip().endswith(f": {PREFIX}{shown}")
    assert snapshot(env.home, with_mtime=True) == before


def test_a_file_that_becomes_a_folder_is_still_updated(env):
    write_tree(env.agy_source, {"agent-settings/extra": "a file\n"})
    env.install_agy()
    assert env.run()[0] == 0
    (env.agy_source / "agent-settings" / "extra").unlink()
    write_tree(env.agy_source, {"agent-settings/extra/notes.txt": "now a folder\n"})

    code, out = env.run()

    assert code == 0, out
    assert (env.agy_target / PLUGIN / "extra" / "notes.txt").read_bytes() == b"now a folder\n"


def test_replace_backs_up_the_agy_original(env):
    write_tree(env.agy_target, {PLUGIN_JSON: "mine\n"})
    env.install_agy()

    code, out = env.run("--replace")

    assert code == 0
    backup = f".agent-settings/backups/{PLUGIN_JSON}"
    assert env.lines(out, "backup") == [f"backup    {PREFIX}{PLUGIN_JSON} -> {PREFIX}{backup}"]
    assert (env.agy_target / backup).read_bytes() == b"mine\n"
    assert deployed_to_agy(env) == AGY_FILES


# ------------------------------------------------------- US3: remove


@pytest.mark.parametrize("with_agy", [True, False], ids=["agy", "agy-is-gone"])
def test_remove_restores_what_was_there_before(env, with_agy):
    write_tree(env.home, {
        ".gemini/GEMINI.md": "my rules\n",
        ".gemini/config/hooks.json": '{"mine": {}}\n',
        ".gemini/config/AGENTS.md": "my agents\n",
        ".gemini/config/config.json": '{"mine": true}\n',
        ".gemini/config/plugins/other/plugin.json": '{"name": "other"}\n',
        f".gemini/config/{PLUGIN_JSON}": "original\n",
        ".claude/settings.json": "{}\n",
    })
    before = snapshot(env.home)
    env.install_agy()
    assert env.run("--replace")[0] == 0
    if not with_agy:
        env.uninstall_agy()

    code, out = env.run("remove")

    assert code == 0
    assert env.lines(out, "restored") == [f"restored  {PREFIX}{PLUGIN_JSON}"]
    assert env.lines(out, "skipped") == []
    deleted = sorted(line.split()[1] for line in env.lines(out, "deleted"))
    assert deleted == sorted([*DEFAULT_SOURCE, *(PREFIX + rel for rel in AGY_FILES)])
    assert out.splitlines()[-1] == f"Removed {len(DEFAULT_SOURCE) + len(AGY_FILES)} files."
    assert snapshot(env.home) == before


def test_remove_after_a_fresh_install_leaves_no_files(env):
    install_both(env)

    code, _ = env.run("remove")

    assert code == 0
    assert not env.target.exists()
    assert not env.agy_target.exists()
    code, out = env.run("remove")
    assert code == 0
    assert out.splitlines() == ["Nothing to remove."]


def test_remove_with_only_the_claude_part_installed(env):
    assert env.run()[0] == 0
    write_tree(env.agy_target, {PLUGIN_JSON: "mine\n"})
    env.install_agy()
    before = snapshot(env.agy_target, with_mtime=True)

    code, out = env.run("remove")

    assert code == 0
    assert out.splitlines()[-1] == f"Removed {len(DEFAULT_SOURCE)} files."
    assert not env.target.exists()
    assert snapshot(env.agy_target, with_mtime=True) == before


def test_remove_with_only_the_agy_part_left(env):
    # The state after a removal that stopped between the two parts.
    install_both(env)
    shutil.rmtree(env.target)

    code, out = env.run("remove")

    assert code == 0
    assert out.splitlines()[-1] == f"Removed {len(AGY_FILES)} files."
    assert not env.agy_target.exists()


@pytest.mark.parametrize("parts", [("claude",), ("agy",), ("claude", "agy")], ids="+".join)
def test_remove_replace_says_where_modified_files_were_kept(env, parts):
    install_both(env)
    files = {"claude": env.target / "CLAUDE.md", "agy": env.agy_target / RULES}
    shown = {"claude": ".agent-settings/discarded", "agy": f"{PREFIX}.agent-settings/discarded"}
    states = {"claude": env.state, "agy": env.agy_state}
    for part in parts:
        files[part].write_bytes(b"edited by hand\n")

    code, out = env.run("remove", "--replace")

    assert code == 0
    total = len(DEFAULT_SOURCE) + len(AGY_FILES)
    kept = [f"Modified files were kept in {shown[part]}." for part in parts]
    assert out.splitlines()[-1 - len(parts):] == [f"Removed {total} files.", *kept]
    for part, state in states.items():
        assert not (state / "manifest.json").exists()
        contents = [path.read_bytes() for path in state.rglob("*") if path.is_file()]
        assert contents == ([b"edited by hand\n"] if part in parts else [])


def replace_with(path, existing: str) -> None:
    """Put a file ("file") or a folder with a file in it ("folder") where path is."""
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)
    write_tree(path.parent, {path.name if existing == "file" else f"{path.name}/notes.txt": "mine\n"})


@pytest.mark.parametrize("args", [("remove",), ("remove", "--replace")], ids=["remove", "replace"])
@pytest.mark.parametrize(
    "blocked, existing, edited",
    [
        (PLUGIN_JSON, "folder", False),
        (PLUGIN, "file", False),
        (".agent-settings/discarded", "file", True),
        (".agent-settings/discarded", "file", False),
        (".agent-settings/backups", "file", False),
    ],
    ids=["original-folder", "parent-file", "discarded-edited", "discarded", "backups"],
)
def test_something_in_the_way_of_the_agy_removal_stops_both_parts(env, blocked, existing, edited, args):
    write_tree(env.agy_target, {PLUGIN_JSON: "original\n"})
    env.install_agy()
    assert env.run("--replace")[0] == 0
    if edited:
        write_tree(env.agy_target, {RULES: "edited by hand\n"})
    replace_with(env.agy_target / blocked, existing)
    before = snapshot(env.home, with_mtime=True)

    env.capsys.readouterr()
    code = env.deploy.main(list(args), source=env.source, target=env.target)
    error = env.capsys.readouterr().err

    assert code == 1
    assert error.rstrip().endswith(f": {PREFIX}{blocked}")
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize(
    "blocked, existing, left",
    [(PLUGIN_JSON, "folder", f"{PLUGIN_JSON}/notes.txt"), (PLUGIN, "file", PLUGIN)],
    ids=["original-folder", "parent-file"],
)
def test_remove_without_a_backup_leaves_what_replaced_the_files(env, blocked, existing, left):
    install_both(env)
    replace_with(env.agy_target / blocked, existing)

    code, out = env.run("remove")

    assert code == 0, out
    assert not env.target.exists()
    assert deployed_to_agy(env) == {left: b"mine\n"}
    assert not env.agy_state.exists()


# ------------------------------------------------------- spec 020: the skills in agy

SKILL = "skills/sdd-demo/SKILL.md"
AGY_SKILL = f"{PLUGIN}/{SKILL}"
# The body repeats the frontmatter line, which stays there.
DEMO = (
    "---\n"
    "name: sdd-demo\n"
    "disable-model-invocation: true\n"
    'argument-hint: "<path>"\n'
    "---\n"
    "# 示範\n"
    'uv run "${CLAUDE_SKILL_DIR}/scripts/demo.py" check\n'
    "disable-model-invocation: true\n"
    'uv run "${CLAUDE_SKILL_DIR}/scripts/demo.py" save'
)


def rewritten_demo(env) -> bytes:
    folder = (env.agy_target / PLUGIN / "skills" / "sdd-demo").as_posix()
    return (
        "---\n"
        "name: sdd-demo\n"
        'argument-hint: "<path>"\n'
        "---\n"
        "# 示範\n"
        f'uv run "{folder}/scripts/demo.py" check\n'
        "disable-model-invocation: true\n"
        f'uv run "{folder}/scripts/demo.py" save'
    ).encode("utf-8")


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_only_skill_md_is_rewritten_for_agy(env, newline):
    source = DEMO.replace("\n", newline).encode("utf-8")
    script = b'print("${CLAUDE_SKILL_DIR}")\r\n\xff'
    other = "---\ndisable-model-invocation: true\n---\n${CLAUDE_SKILL_DIR}\n".encode("utf-8")
    write_tree(env.source, {
        SKILL: source,
        "skills/sdd-demo/scripts/demo.py": script,
        "skills/sdd-demo/README.md": other,
        "skills/sdd-demo/docs/SKILL.md": other,
        "skills/sdd-demo/__pycache__/demo.pyc": b"cache",
        "skills/.gitkeep": b"",
    })
    env.install_agy()

    code, out = env.run()

    assert code == 0, out
    expected = rewritten_demo(env).replace(b"\n", newline.encode())
    assert deployed_to_agy(env) == {
        **AGY_FILES,
        AGY_SKILL: expected,
        f"{PLUGIN}/skills/sdd-demo/scripts/demo.py": script,
        f"{PLUGIN}/skills/sdd-demo/README.md": other,
        f"{PLUGIN}/skills/sdd-demo/docs/SKILL.md": other,
    }
    assert (env.target / SKILL).read_bytes() == source
    hashes = {e["path"]: e["sha256"] for e in agy_manifest(env)["entries"]}
    assert hashes[AGY_SKILL] == env.deploy.sha256_bytes(expected)


def test_a_rewritten_skill_is_unchanged_by_later_runs_then_updated_and_removed(env):
    write_tree(env.source, {SKILL: DEMO})
    env.install_agy()
    assert env.run()[0] == 0
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == [SKIPPED_ORCA, UP_TO_DATE]
    assert snapshot(env.home, with_mtime=True) == before

    write_tree(env.source, {SKILL: DEMO + "\nmore\n"})
    code, out = env.run()

    assert code == 0, out
    assert env.lines(out, "updated") == [f"updated   {SKILL}", f"updated   {PREFIX}{AGY_SKILL}"]
    assert (env.agy_target / AGY_SKILL).read_bytes() == rewritten_demo(env) + b"\nmore\n"

    (env.source / SKILL).unlink()
    code, out = env.run()

    assert code == 0, out
    assert env.lines(out, "deleted") == [f"deleted   {SKILL}", f"deleted   {PREFIX}{AGY_SKILL}"]
    assert deployed_to_agy(env) == AGY_FILES
    assert not (env.agy_target / PLUGIN / "skills" / "sdd-demo").exists()


def assert_stops_without_writing(env, args, message: str) -> None:
    env.install_agy()
    before = snapshot(env.home, with_mtime=True)

    env.capsys.readouterr()
    code = env.deploy.main(list(args), source=env.source, target=env.target)
    captured = env.capsys.readouterr()

    assert code == 1
    assert message in captured.err
    assert captured.out == ""
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("args", [(), ("--replace",)], ids=["install", "replace"])
@pytest.mark.parametrize(
    "content, message",
    [
        (b"---\nname: x\n---\n\xff\n", "not UTF-8"),
        (b"no frontmatter\n", "no frontmatter"),
        (b"text\n---\nname: x\n---\n", "no frontmatter"),
        (b"---\nname: x\nbody\n", "no frontmatter"),
        (b"---\nname: x\n---\n${CLAUDE_PLUGIN_ROOT}\n", "cannot expand"),
    ],
    ids=["encoding", "none", "not-first", "not-closed", "variable"],
)
def test_an_unusable_skill_stops_both_parts(env, content, message, args):
    write_tree(env.source, {SKILL: content})

    assert_stops_without_writing(env, args, message)
    assert snapshot(env.home) == {}


@pytest.mark.parametrize("char", ['"', "$", "`"], ids=["quote", "dollar", "backtick"])
def test_a_home_path_that_cannot_be_quoted_stops_both_parts(env, char):
    if char == '"' and os.name == "nt":
        pytest.skip("Windows does not allow this character in a name")
    env.home = env.home.parent / f"ho{char}me"
    env.home.mkdir()
    env.target = env.home / ".claude"
    write_tree(env.source, {SKILL: DEMO})

    assert_stops_without_writing(env, (), "cannot be used in a command")
    assert snapshot(env.home) == {}

    # Without anything to rewrite, such a path does no harm.
    write_tree(env.source, {SKILL: "---\nname: sdd-demo\n---\n"})
    assert env.run()[0] == 0


def test_a_skill_in_the_agy_source_stops_both_parts(env):
    write_tree(env.agy_source, {f"agent-settings/{SKILL}": "a second source\n"})
    write_tree(env.source, {SKILL: DEMO})

    assert_stops_without_writing(env, (), "two sources for one file")
    assert snapshot(env.home) == {}
