"""Unit tests for tools/deploy.py. Each section maps to a user story in spec.md."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from conftest import DEFAULT_SOURCE, GIT_IDENTITY, NEW_ORIGIN, OLD_ORIGIN, git_run, snapshot, write_tree

# Without agy on PATH and without Orca, every successful install or update says so right before its summary line.
SKIPPED = "skipped   agy (no agy command on PATH; install agy, then run this again)"
SKIPPED_ORCA = 'skipped   orca (Orca not found; install Orca and create the bot "Project Supervisor", then run this again)'
UP_TO_DATE = f"{SKIPPED}\n{SKIPPED_ORCA}\nAlready up to date."


def manifest(env) -> dict:
    return json.loads((env.state / "manifest.json").read_text(encoding="utf-8"))


def installed_files(env) -> dict:
    return {k: v for k, v in snapshot(env.target).items() if not k.startswith(".agent-settings")}


# ------------------------------------------------------- US1: fresh install


def test_fresh_install_creates_every_file(env):
    code, out = env.run()

    assert code == 0
    for rel, content in DEFAULT_SOURCE.items():
        assert (env.target / rel).read_bytes() == content.encode("utf-8")
    assert sorted(l.split()[1] for l in env.lines(out, "created")) == sorted(DEFAULT_SOURCE)
    assert manifest(env)["status"] == "complete"
    assert sorted(e["path"] for e in manifest(env)["entries"]) == sorted(DEFAULT_SOURCE)


def test_install_creates_missing_target_directory(env):
    assert not env.target.exists()

    code, _ = env.run()

    assert code == 0
    assert (env.target / "CLAUDE.md").is_file()


def test_manifest_has_no_absolute_paths_or_personal_data(env):
    env.run()

    text = (env.state / "manifest.json").read_text(encoding="utf-8")
    assert str(env.home) not in text
    assert env.home.name not in text
    assert "\\" not in text
    assert "@" not in text
    for entry in manifest(env)["entries"]:
        assert not entry["path"].startswith("/")
        assert re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])


def test_gitkeep_is_not_deployed(env):
    write_tree(env.source, {"skills/.gitkeep": ""})

    env.run()

    assert not (env.target / "skills" / ".gitkeep").exists()


CACHE = "skills/demo/scripts/__pycache__/demo.cpython-312.pyc"


def test_pycache_is_not_deployed(env):
    write_tree(env.source, {CACHE: b"from the repo", "skills/demo/scripts/demo.py": "print()\n"})

    code, _ = env.run()

    assert code == 0
    assert (env.target / "skills/demo/scripts/demo.py").is_file()
    assert not (env.target / CACHE).parent.exists()
    assert not any("__pycache__" in e["path"] for e in manifest(env)["entries"])


def test_pycache_in_the_target_is_not_a_conflict(env):
    write_tree(env.source, {CACHE: b"from the repo"})
    write_tree(env.target, {CACHE: b"made by running the skill"})

    code, out = env.run()

    assert code == 0
    assert env.lines(out, "conflict") == []
    assert (env.target / CACHE).read_bytes() == b"made by running the skill"


def test_source_below_a_folder_named_pycache_is_still_deployed(env, tmp_path):
    env.source = tmp_path / "__pycache__" / "claude"
    write_tree(env.source, DEFAULT_SOURCE)

    code, _ = env.run()

    assert code == 0
    assert (env.target / "CLAUDE.md").is_file()


def test_unknown_argument_fails_without_writing(env):
    code, _ = env.run("--force")

    assert code == 1
    assert not env.target.exists()


def test_missing_source_fails_without_writing(env, tmp_path):
    env.source = tmp_path / "nowhere"

    code, _ = env.run()

    assert code == 1
    assert not env.target.exists()


# ------------------------------------------------------------- US2: update


def test_update_applies_changes_additions_and_removals(env):
    env.run()
    write_tree(env.source, {"CLAUDE.md": "# Changed\n", "skills/sdd-drive/SKILL.md": "drive\n"})
    (env.source / "skills" / "sdd-grill" / "SKILL.md").unlink()

    code, out = env.run()

    assert code == 0
    assert env.lines(out, "updated") == ["updated   CLAUDE.md"]
    assert env.lines(out, "created") == ["created   skills/sdd-drive/SKILL.md"]
    assert env.lines(out, "deleted") == ["deleted   skills/sdd-grill/SKILL.md"]
    assert (env.target / "CLAUDE.md").read_text(encoding="utf-8") == "# Changed\n"
    assert not (env.target / "skills" / "sdd-grill").exists()
    paths = [e["path"] for e in manifest(env)["entries"]]
    assert "skills/sdd-grill/SKILL.md" not in paths
    assert "skills/sdd-drive/SKILL.md" in paths


def test_repeated_runs_change_nothing(env):
    env.run()
    before = snapshot(env.target, with_mtime=True)

    for _ in range(10):
        code, out = env.run()
        assert code == 0
        assert out.strip() == UP_TO_DATE

    assert snapshot(env.target, with_mtime=True) == before


def test_interrupted_run_converges(env):
    env.run()
    write_tree(env.source, {"CLAUDE.md": "# v2\n", "skills/sdd-init/SKILL.md": "v2\n"})
    # Simulate a crash after the journal and the first file were written.
    data = manifest(env)
    data["status"] = "applying"
    for entry in data["entries"]:
        if entry["path"] in ("CLAUDE.md", "skills/sdd-init/SKILL.md"):
            entry["previous"] = entry["sha256"]
            entry["sha256"] = env.deploy.sha256_bytes((env.source / entry["path"]).read_bytes())
    (env.state / "manifest.json").write_bytes(json.dumps(data).encode("utf-8"))
    (env.target / "CLAUDE.md").write_bytes(b"# v2\n")

    code, out = env.run()

    assert code == 0
    assert not env.lines(out, "conflict")
    assert (env.target / "skills" / "sdd-init" / "SKILL.md").read_text(encoding="utf-8") == "v2\n"
    assert manifest(env)["status"] == "complete"
    assert all("previous" not in e for e in manifest(env)["entries"])
    assert env.run()[1].strip() == UP_TO_DATE


# ---------------------------------------------------- US3: protect existing


def test_foreign_file_blocks_everything(env):
    write_tree(env.target, {"CLAUDE.md": "mine\n", "notes.txt": "keep me\n"})
    before = snapshot(env.target, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == ["conflict  CLAUDE.md (not installed by this tool)"]
    assert "Nothing was written" in out
    assert snapshot(env.target, with_mtime=True) == before


def test_all_conflicts_are_listed_at_once(env):
    write_tree(env.target, {"CLAUDE.md": "mine\n", "skills/sdd-init/SKILL.md": "mine too\n"})

    code, out = env.run()

    assert code == 2
    assert len(env.lines(out, "conflict")) == 2


def test_manual_edit_blocks_update(env):
    env.run()
    (env.target / "CLAUDE.md").write_text("edited by hand\n", encoding="utf-8")
    write_tree(env.source, {"skills/sdd-init/SKILL.md": "new version\n"})
    before = snapshot(env.target, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == ["conflict  CLAUDE.md (modified since install)"]
    assert snapshot(env.target, with_mtime=True) == before


def test_manual_edit_blocks_even_without_source_changes(env):
    env.run()
    (env.target / "CLAUDE.md").write_text("edited by hand\n", encoding="utf-8")

    code, _ = env.run()

    assert code == 2


def test_replace_backs_up_foreign_file(env):
    write_tree(env.target, {"CLAUDE.md": "mine\n"})

    code, out = env.run("--replace")

    assert code == 0
    assert (env.state / "backups" / "CLAUDE.md").read_text(encoding="utf-8") == "mine\n"
    assert (env.target / "CLAUDE.md").read_text(encoding="utf-8") == DEFAULT_SOURCE["CLAUDE.md"]
    assert env.lines(out, "backup") == ["backup    CLAUDE.md -> .agent-settings/backups/CLAUDE.md"]
    entry = next(e for e in manifest(env)["entries"] if e["path"] == "CLAUDE.md")
    assert entry["backup"] is True


def test_replace_sets_aside_manual_edit_and_keeps_first_backup(env):
    write_tree(env.target, {"CLAUDE.md": "original\n"})
    env.run("--replace")
    (env.target / "CLAUDE.md").write_text("edited by hand\n", encoding="utf-8")

    code, out = env.run("--replace")

    assert code == 0
    assert (env.state / "backups" / "CLAUDE.md").read_text(encoding="utf-8") == "original\n"
    discarded = list((env.state / "discarded").rglob("CLAUDE.md"))
    assert len(discarded) == 1
    assert discarded[0].read_text(encoding="utf-8") == "edited by hand\n"
    assert len(env.lines(out, "discarded")) == 1
    assert (env.target / "CLAUDE.md").read_text(encoding="utf-8") == DEFAULT_SOURCE["CLAUDE.md"]


def test_identical_existing_file_is_adopted_without_backup(env):
    write_tree(env.target, {"CLAUDE.md": DEFAULT_SOURCE["CLAUDE.md"]})

    code, out = env.run()

    assert code == 0
    assert env.lines(out, "adopted") == ["adopted   CLAUDE.md"]
    assert not (env.state / "backups").exists()
    assert "CLAUDE.md" in [e["path"] for e in manifest(env)["entries"]]


def test_lost_manifest_treats_files_as_foreign(env):
    env.run()
    (env.state / "manifest.json").unlink()
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == ["conflict  CLAUDE.md (not installed by this tool)"]


def test_corrupt_manifest_treats_files_as_foreign(env):
    env.run()
    (env.state / "manifest.json").write_text("{not json", encoding="utf-8")
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})

    code, _ = env.run()

    assert code == 2


# ------------------------------------------------------------- US4: remove


def test_install_then_remove_restores_everything(env):
    write_tree(env.target, {"CLAUDE.md": "original\n", "settings.json": "{}\n", "skills/other/SKILL.md": "x\n"})
    before = snapshot(env.target)

    assert env.run("--replace")[0] == 0
    code, out = env.run("remove")

    assert code == 0
    assert env.lines(out, "restored") == ["restored  CLAUDE.md"]
    assert snapshot(env.target) == before
    assert not env.state.exists()


def test_remove_after_fresh_install_leaves_no_trace(env):
    env.run()

    code, _ = env.run("remove")

    assert code == 0
    assert not env.target.exists()


def test_remove_keeps_unrelated_content(env):
    write_tree(env.target, {"settings.json": "{}\n"})
    env.run()

    env.run("remove")

    assert snapshot(env.target) == {"settings.json": b"{}\n"}


def test_remove_when_never_installed_changes_nothing(env):
    write_tree(env.target, {"CLAUDE.md": "mine\n"})
    before = snapshot(env.target, with_mtime=True)

    code, out = env.run("remove")

    assert code == 0
    assert out.strip() == "Nothing to remove."
    assert snapshot(env.target, with_mtime=True) == before


def test_remove_blocked_by_manual_edit(env):
    env.run()
    (env.target / "CLAUDE.md").write_text("edited by hand\n", encoding="utf-8")
    before = snapshot(env.target, with_mtime=True)

    code, out = env.run("remove")

    assert code == 2
    assert env.lines(out, "conflict") == ["conflict  CLAUDE.md (modified since install)"]
    assert snapshot(env.target, with_mtime=True) == before


def test_remove_replace_keeps_modified_file_in_discarded(env):
    env.run()
    (env.target / "CLAUDE.md").write_text("edited by hand\n", encoding="utf-8")

    code, out = env.run("remove", "--replace")

    assert code == 0
    assert installed_files(env) == {}
    discarded = list((env.state / "discarded").rglob("CLAUDE.md"))
    assert [d.read_text(encoding="utf-8") for d in discarded] == ["edited by hand\n"]
    assert not (env.state / "manifest.json").exists()
    assert "discarded" in out.splitlines()[-1]


def test_remove_ignores_files_already_deleted_by_hand(env):
    env.run()
    (env.target / "CLAUDE.md").unlink()

    code, out = env.run("remove")

    assert code == 0
    assert not env.lines(out, "conflict")
    assert not env.target.exists()


# ------------------------------------------------------------------ polish


def test_output_is_platform_neutral(env):
    write_tree(env.target, {"CLAUDE.md": "mine\n"})
    outputs = [env.run()[1], env.run("--replace")[1], env.run("remove")[1]]

    for out in outputs:
        assert "\\" not in out
        assert str(env.home) not in out


# ------------------------------------- spec 012: a whole skill disappears from the source


def test_a_skill_removed_from_the_source_disappears_from_the_machine(env):
    write_tree(env.source, {"skills/sdd-old/SKILL.md": "old\n", "skills/sdd-old/scripts/run.py": "print(1)\n",
                            "skills/sdd-new/SKILL.md": "new\n"})
    env.run()
    assert (env.target / "skills" / "sdd-old" / "scripts" / "run.py").is_file()
    for path in sorted((env.source / "skills" / "sdd-old").rglob("*"), reverse=True):
        path.unlink() if path.is_file() else path.rmdir()
    (env.source / "skills" / "sdd-old").rmdir()

    code, out = env.run()

    assert code == 0
    assert env.lines(out, "deleted") == ["deleted   skills/sdd-old/SKILL.md", "deleted   skills/sdd-old/scripts/run.py"]
    assert not (env.target / "skills" / "sdd-old").exists()
    assert (env.target / "skills" / "sdd-new" / "SKILL.md").is_file()
    assert [e["path"] for e in manifest(env)["entries"] if "sdd-old" in e["path"]] == []


def test_a_modified_file_of_a_removed_skill_is_a_conflict_and_nothing_changes(env):
    write_tree(env.source, {"skills/sdd-old/SKILL.md": "old\n", "skills/sdd-old/README.md": "readme\n"})
    env.run()
    (env.target / "skills" / "sdd-old" / "README.md").write_text("mine\n", encoding="utf-8")
    for name in ("SKILL.md", "README.md"):
        (env.source / "skills" / "sdd-old" / name).unlink()
    (env.source / "skills" / "sdd-old").rmdir()
    before = snapshot(env.target, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == ["conflict  skills/sdd-old/README.md (modified since install)"]
    assert snapshot(env.target, with_mtime=True) == before


# ------------------------------------- spec 016: installs made under the old name

MIGRATED_CLONE = "migrated  ~/.claude-settings -> ~/.agent-settings"
MIGRATED_RECORD = "migrated  ~/.claude/.claude-settings -> ~/.claude/.agent-settings"
MIGRATED_ONLY = "Migrated. Files are already up to date."
BOTH_CLONES = "conflict  ~/.claude-settings and ~/.agent-settings both exist"
BOTH_RECORDS = "conflict  ~/.claude/.claude-settings and ~/.claude/.agent-settings both exist"
KEEP_ONE = "Nothing was written. Keep only one of each pair, then run this again."
OLD_TMP = ".claude-settings-tmp"


def make_old_setup(env, *args: str) -> None:
    """An old install record and an old clone. The install comes first: running it would migrate the clone."""
    env.make_old_install(*args)
    env.make_old_clone()


def assert_only_new_names(env) -> None:
    assert not env.old_state.exists()
    assert not env.old_clone.exists()
    assert (env.state / "manifest.json").is_file()
    assert (env.clone / ".git").is_dir()


def test_update_migrates_the_clone_and_the_record(env):
    make_old_setup(env)
    write_tree(env.old_clone, {"notes.txt": "mine\n"})
    installed = installed_files(env)
    record = snapshot(env.old_state)

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == [MIGRATED_CLONE, MIGRATED_RECORD, SKIPPED, SKIPPED_ORCA, MIGRATED_ONLY]
    assert_only_new_names(env)
    assert snapshot(env.state) == record
    assert {k: v for k, v in installed.items() if not k.startswith(".claude-settings")} == installed_files(env)
    assert (env.clone / "notes.txt").read_bytes() == b"mine\n"
    code, out = env.run()
    assert code == 0
    assert out.strip() == UP_TO_DATE


def test_migration_also_applies_source_changes(env):
    make_old_setup(env)
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == [MIGRATED_CLONE, MIGRATED_RECORD, "updated   CLAUDE.md", SKIPPED, SKIPPED_ORCA, "Installed: 1 updated."]
    assert_only_new_names(env)
    assert (env.target / "CLAUDE.md").read_bytes() == b"# Changed\n"


def test_migration_works_when_the_source_is_in_the_moved_clone(env):
    make_old_setup(env)
    env.source = env.old_clone / "claude"
    write_tree(env.source, {**DEFAULT_SOURCE, "CLAUDE.md": "# Changed\n"})
    git_run(env.old_clone, "add", "-A")
    git_run(env.old_clone, *GIT_IDENTITY, "commit", "--quiet", "-m", "change")
    head = git_run(env.old_clone, "rev-parse", "HEAD").strip()

    code, _ = env.run()

    assert code == 0
    assert_only_new_names(env)
    assert (env.target / "CLAUDE.md").read_bytes() == b"# Changed\n"
    assert manifest(env)["repo_commit"] == head


def test_remove_after_migration_restores_the_backup(env):
    write_tree(env.target, {"CLAUDE.md": "original\n", "settings.json": "{}\n"})
    before = snapshot(env.target)
    make_old_setup(env, "--replace")
    assert env.run()[0] == 0
    assert (env.state / "backups" / "CLAUDE.md").read_bytes() == b"original\n"

    code, out = env.run("remove")

    assert code == 0
    assert env.lines(out, "restored") == ["restored  CLAUDE.md"]
    assert snapshot(env.target) == before


def test_manual_edit_blocks_migration(env):
    make_old_setup(env)
    (env.target / "CLAUDE.md").write_bytes(b"edited by hand\n")
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert env.lines(out, "conflict") == ["conflict  CLAUDE.md (modified since install)"]
    assert env.lines(out, "migrated") == []
    assert snapshot(env.home, with_mtime=True) == before


def test_replace_migrates_despite_a_manual_edit(env):
    make_old_setup(env)
    (env.target / "CLAUDE.md").write_bytes(b"edited by hand\n")

    code, out = env.run("--replace")

    assert code == 0
    assert env.lines(out, "migrated") == [MIGRATED_CLONE, MIGRATED_RECORD]
    assert_only_new_names(env)
    assert [d.read_bytes() for d in (env.state / "discarded").rglob("CLAUDE.md")] == [b"edited by hand\n"]
    assert " -> .agent-settings/discarded/" in env.lines(out, "discarded")[0]
    assert (env.target / "CLAUDE.md").read_bytes() == DEFAULT_SOURCE["CLAUDE.md"].encode("utf-8")


@pytest.mark.parametrize(
    "args",
    [(), ("--replace",), ("remove",), ("remove", "--replace")],
    ids=["update", "update-replace", "remove", "remove-replace"],
)
@pytest.mark.parametrize(
    "pairs, conflicts",
    [
        (("clone",), [BOTH_CLONES]),
        (("state",), [BOTH_RECORDS]),
        (("clone", "state"), [BOTH_CLONES, BOTH_RECORDS]),
    ],
    ids=["clone", "record", "both"],
)
def test_old_and_new_names_together_stop_everything(env, pairs, conflicts, args):
    make_old_setup(env)
    for name in pairs:
        getattr(env, name).mkdir()
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run(*args)

    assert code == 2
    assert out.splitlines() == [*conflicts, KEEP_ONE]
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize("name, conflict", [("clone", BOTH_CLONES), ("state", BOTH_RECORDS)])
def test_a_file_at_the_new_name_also_counts_as_existing(env, name, conflict):
    make_old_setup(env)
    getattr(env, name).write_bytes(b"something\n")
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run()

    assert code == 2
    assert out.splitlines() == [conflict, KEEP_ONE]
    assert snapshot(env.home, with_mtime=True) == before


@pytest.mark.parametrize(
    "rel",
    [".claude-settings", ".claude-settings/notes.txt", ".claude/.claude-settings"],
    ids=["clone-is-a-file", "clone-without-git", "record-is-a-file"],
)
def test_unrelated_items_with_the_old_name_are_left_alone(env, rel):
    write_tree(env.home, {rel: "mine\n"})
    env.clone.mkdir()

    code, out = env.run()

    assert code == 0
    assert env.lines(out, "migrated") == []
    assert (env.home / rel).read_bytes() == b"mine\n"
    assert (env.state / "manifest.json").is_file()
    # The new record now exists next to the unrelated item; that is not a conflict either.
    code, out = env.run()
    assert code == 0
    assert out.strip() == UP_TO_DATE
    assert (env.home / rel).read_bytes() == b"mine\n"


@pytest.mark.parametrize("content", [b"{not json", None], ids=["corrupt", "missing"])
def test_a_record_without_a_usable_manifest_is_moved_as_a_whole(env, content):
    write_tree(env.target, {"CLAUDE.md": "original\n"})
    env.make_old_install("--replace")
    write_tree(env.old_state, {"discarded/20260101T000000Z/CLAUDE.md": "edited\n"})
    if content is None:
        (env.old_state / "manifest.json").unlink()
    else:
        (env.old_state / "manifest.json").write_bytes(content)

    code, out = env.run()

    assert code == 0
    assert env.lines(out, "migrated") == [MIGRATED_RECORD]
    assert sorted(l.split()[1] for l in env.lines(out, "adopted")) == sorted(DEFAULT_SOURCE)
    assert not env.old_state.exists()
    assert (env.state / "backups" / "CLAUDE.md").read_bytes() == b"original\n"
    assert (env.state / "discarded" / "20260101T000000Z" / "CLAUDE.md").read_bytes() == b"edited\n"
    assert manifest(env)["status"] == "complete"


def test_interrupted_migration_continues_with_the_record(env):
    make_old_setup(env)
    env.old_clone.rename(env.clone)

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == [MIGRATED_RECORD, SKIPPED, SKIPPED_ORCA, MIGRATED_ONLY]
    assert_only_new_names(env)


def test_record_migrates_when_there_is_no_clone(env):
    env.make_old_install()

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == [MIGRATED_RECORD, SKIPPED, SKIPPED_ORCA, MIGRATED_ONLY]
    assert not env.old_state.exists()
    assert not env.clone.exists()


def test_clone_migrates_when_the_record_is_already_new(env):
    env.run()
    env.make_old_clone()

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == [MIGRATED_CLONE, SKIPPED, SKIPPED_ORCA, MIGRATED_ONLY]
    assert_only_new_names(env)


def test_migration_deletes_leftover_temporary_files(env):
    env.make_old_install()
    unrelated = "notes.txt" + OLD_TMP
    write_tree(env.target, {
        "CLAUDE.md" + OLD_TMP: "half",
        "skills/sdd-init/SKILL.md" + OLD_TMP: "half",
        ".claude-settings/manifest.json" + OLD_TMP: "half",
        unrelated: "mine\n",
    })

    code, _ = env.run()

    assert code == 0
    assert [rel for rel in snapshot(env.target) if rel.endswith(OLD_TMP)] == [unrelated]
    assert (env.target / unrelated).read_bytes() == b"mine\n"


@pytest.mark.parametrize(
    "origin, expected",
    [
        (OLD_ORIGIN, NEW_ORIGIN),
        ("https://example.invalid/fork/claude-settings.git", "https://example.invalid/fork/claude-settings.git"),
        ("git@github.com:flysangel/claude-settings.git", "git@github.com:flysangel/claude-settings.git"),
    ],
    ids=["old-default", "fork", "ssh"],
)
def test_only_the_old_default_origin_is_rewritten(env, origin, expected):
    env.make_old_install()
    env.make_old_clone(origin)

    code, _ = env.run()

    assert code == 0
    assert env.origin_of(env.clone) == expected


def test_failed_clone_move_changes_nothing_in_the_target(env, monkeypatch):
    make_old_setup(env)
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})
    before = snapshot(env.target, with_mtime=True)
    real_rename = env.deploy.os.rename

    def refuse_the_clone(src, dst, **kwargs):
        if Path(src) == env.old_clone:
            raise PermissionError(13, "Permission denied", str(src), None, str(dst))
        return real_rename(src, dst, **kwargs)

    env.capsys.readouterr()
    with monkeypatch.context() as patch:
        patch.setattr(env.deploy.os, "rename", refuse_the_clone)
        code = env.deploy.main([], source=env.source, target=env.target)
    captured = env.capsys.readouterr()

    assert code == 1
    assert captured.err.startswith("error: could not move ~/.claude-settings to ~/.agent-settings: ")
    assert "Leave that folder, close programs using it, then run this again." in captured.err
    assert env.lines(captured.out, "migrated") == []
    for text in (captured.out, captured.err):
        assert str(env.home) not in text
        assert "\\" not in text
    assert snapshot(env.target, with_mtime=True) == before
    assert (env.old_clone / ".git").is_dir()
    assert not env.clone.exists()

    code, out = env.run()
    assert code == 0
    assert env.lines(out, "migrated") == [MIGRATED_CLONE, MIGRATED_RECORD]
    assert_only_new_names(env)


def test_remove_uses_the_old_record_without_migrating(env):
    write_tree(env.target, {"CLAUDE.md": "original\n", "settings.json": "{}\n"})
    before = snapshot(env.target)
    make_old_setup(env, "--replace")
    clone = snapshot(env.old_clone, with_mtime=True)

    code, out = env.run("remove")

    assert code == 0
    assert env.lines(out, "migrated") == []
    assert env.lines(out, "restored") == ["restored  CLAUDE.md"]
    assert snapshot(env.target) == before
    assert snapshot(env.old_clone, with_mtime=True) == clone
    assert not env.clone.exists()


def test_files_discarded_by_removing_an_old_install_migrate_with_the_next_install(env):
    env.make_old_install()
    (env.target / "CLAUDE.md").write_bytes(b"edited by hand\n")

    code, out = env.run("remove", "--replace")

    assert code == 0
    assert " -> .claude-settings/discarded/" in env.lines(out, "discarded")[0]
    assert out.splitlines()[-1] == "Modified files were kept in .claude-settings/discarded."
    assert not env.state.exists()

    code, out = env.run()

    assert code == 0
    assert env.lines(out, "migrated") == [MIGRATED_RECORD]
    assert not env.old_state.exists()
    assert [d.read_bytes() for d in (env.state / "discarded").rglob("CLAUDE.md")] == [b"edited by hand\n"]
