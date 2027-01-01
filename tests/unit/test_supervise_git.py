"""supervise.py and git: the bot's clone of a project (data-model.md §2, research R2, R5, R14)."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
from pathlib import Path

from conftest import git_commit_all, git_run, snapshot, write_tree


def remove_tree(root: Path) -> None:
    """rmtree; Windows refuses to delete the read-only object files of git."""
    for path in root.rglob("*"):
        if path.is_file():
            os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    shutil.rmtree(root)


def touch(path: Path) -> None:
    """Give a file another mtime, so that a git command that may refresh the index would rewrite it."""
    info = path.stat()
    os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns - 10_000_000_000))


def push_status(clone: Path) -> int:
    return subprocess.run(["git", "push", "origin", "HEAD"], cwd=clone, capture_output=True).returncode


def config_of(clone: Path, key: str) -> str | None:
    done = subprocess.run(["git", "config", "--local", "--get", key], cwd=clone, capture_output=True)
    return done.stdout.decode("utf-8").strip() if done.returncode == 0 else None


# --------------------------------------------------------- handover: the clone and its settings

def test_first_handover_clones_and_records(bot):
    name, email = "Local Maintainer Xq7", "local.maint.xq7@example.invalid"
    git_run(bot.source, "config", "user.name", name)
    git_run(bot.source, "config", "user.email", email)
    head = bot.git("rev-parse", "HEAD", cwd=bot.source)

    result = bot.run("handover")

    assert result.code == 0, result.out
    out = result.out
    assert (out["created"], out["recorded"]) == (True, True)
    assert out["commit"] == head
    assert out["specs"] == ["001-alpha"]
    assert out["source"] == str(bot.source)
    assert out["workspace"] == str(bot.workspace)
    assert out["project"] == bot.record_file().stem
    (event,) = bot.events()
    assert event["type"] == "handover"
    assert {key: event[key] for key in ("source", "workspace", "commit", "specs")} == {
        key: out[key] for key in ("source", "workspace", "commit", "specs")}

    assert bot.git("symbolic-ref", "--short", "HEAD") == "main"
    assert config_of(bot.workspace, "agentsettings.source") == str(bot.source)
    assert config_of(bot.workspace, "user.name") == name
    assert config_of(bot.workspace, "user.email") == email
    for secret in (name, email):
        assert secret.encode() not in result.raw
        assert secret not in bot.record_file().read_text(encoding="utf-8")
    assert bot.git("rev-parse", "refs/agent-settings/source") == head
    assert push_status(bot.workspace) != 0


def test_identity_that_is_not_set_locally_is_not_written_to_the_clone(bot):
    for key in ("user.name", "user.email"):
        assert config_of(bot.source, key) is None

    bot.ok("handover")

    for key in ("user.name", "user.email"):
        assert config_of(bot.workspace, key) is None


def test_repeated_handover_keeps_one_clone(bot):
    first = bot.ok("handover")
    mark = bot.workspace / ".git" / "test-mark"
    mark.write_bytes(b"same clone")

    again = bot.ok("handover")
    assert (again["created"], again["recorded"]) == (False, False)
    assert again["commit"] == first["commit"]
    assert len(bot.events()) == 1

    commit = bot.commit_source({"app.txt": "more\n"})  # not pushed: the clone only gets it from the maintainer
    newer = bot.ok("handover")
    assert (newer["created"], newer["recorded"]) == (False, True)
    assert newer["commit"] == commit
    assert newer["workspace"] == first["workspace"]
    assert [e["commit"] for e in bot.events("handover")] == [first["commit"], commit]
    assert bot.git("rev-parse", "refs/agent-settings/source") == commit
    assert mark.read_bytes() == b"same clone"

    remove_tree(bot.workspace)
    remade = bot.ok("handover")
    assert remade["created"] is True
    assert config_of(bot.workspace, "agentsettings.source") == str(bot.source)
    assert bot.git("rev-parse", "refs/agent-settings/source") == commit
    assert push_status(bot.workspace) != 0


def test_folder_without_the_mark_is_a_workspace_conflict(bot):
    def plain_folder():
        write_tree(bot.workspace, {"mine.txt": "keep\n"})

    def other_repository():
        plain_folder()
        git_run(bot.workspace, "init", "--quiet", "--initial-branch=main")
        git_commit_all(bot.workspace, "mine")

    def clone_of_another_project():
        other_repository()
        git_run(bot.workspace, "config", "agentsettings.source", str(bot.tmp / "another"))

    for make in (plain_folder, other_repository, clone_of_another_project):
        make()
        before = snapshot(bot.workspace, with_mtime=True)

        result = bot.run("handover")

        assert (result.code, result.out.get("reason")) == (3, "workspace-conflict"), (make.__name__, result.out)
        assert snapshot(bot.workspace, with_mtime=True) == before, make.__name__
        assert not list(bot.records.glob("*.jsonl")), make.__name__
        remove_tree(bot.workspace)


def test_worktree_of_the_project_uses_the_same_clone(bot):
    side = bot.tmp / "side tree"
    git_run(bot.source, "worktree", "add", "--quiet", "-b", "side", str(side))
    write_tree(side, {"side.txt": "side\n"})
    git_commit_all(side, "on the side")
    side_head = bot.git("rev-parse", "HEAD", cwd=side)
    main_head = bot.git("rev-parse", "HEAD", cwd=bot.source)

    from_side = bot.ok("handover", project=side)
    assert from_side["created"] is True
    assert from_side["commit"] == side_head
    assert from_side["source"] == str(bot.source)
    assert from_side["workspace"] == str(bot.workspace)
    assert config_of(bot.workspace, "agentsettings.source") == str(bot.source)
    assert bot.git("rev-parse", "refs/agent-settings/source") == side_head
    assert not (bot.tmp / "side tree-bot").exists()

    from_main = bot.ok("handover")
    assert (from_main["created"], from_main["recorded"]) == (False, True)
    assert from_main["commit"] == main_head
    assert (from_main["project"], from_main["workspace"]) == (from_side["project"], from_side["workspace"])
    assert [e["commit"] for e in bot.events("handover")] == [side_head, main_head]  # one record for both

    bot.ok("stop", "--reason", "done", project=side)
    bot.refused("not-handed-over", "stop", "--reason", "done")


# --------------------------------------------------------- handover: preconditions

def test_project_without_origin_is_refused(bot):
    plain = bot.tmp / "plain"
    write_tree(plain, {"app.txt": "app\n"})
    result = bot.run("handover", project=plain)
    assert (result.code, result.out.get("reason")) == (3, "no-origin"), result.out
    assert not (bot.tmp / "plain-bot").exists()

    git_run(bot.source, "remote", "remove", "origin")
    result = bot.run("handover")
    assert (result.code, result.out.get("reason")) == (3, "no-origin"), result.out
    assert not bot.workspace.exists()
    assert not list(bot.records.glob("*.jsonl"))


def test_default_branch_other_than_main_is_refused(bot):
    git_run(bot.origin, "branch", "trunk", "main")
    git_run(bot.origin, "symbolic-ref", "HEAD", "refs/heads/trunk")

    result = bot.run("handover")

    assert (result.code, result.out.get("reason")) == (3, "default-branch"), result.out
    assert not bot.workspace.exists()
    assert not list(bot.records.glob("*.jsonl"))


# --------------------------------------------------------- the maintainer's folder

def test_maintainer_folder_is_not_changed(bot):
    write_tree(bot.source, {"app.txt": "uncommitted\n"})

    def unchanged(*args, reason: str | None = None):
        touch(bot.source / ".gitignore")  # tracked and unchanged, but stale in the index
        before = snapshot(bot.source, with_mtime=True)
        if reason:
            bot.refused(reason, *args)
        else:
            bot.ok(*args)
        assert snapshot(bot.source, with_mtime=True) == before, args

    unchanged("handover")
    unchanged("handover")
    unchanged("stop", "--reason", "done")
    unchanged("stop", "--reason", "done", reason="not-handed-over")
    unchanged("handover")


def test_uncommitted_document_to_bring_in_is_source_dirty(bot):
    documents = (
        ".specify/memory/constitution.md",  # changed
        "specs/001-alpha/spec.md",  # changed, unfinished spec
        "specs/002-new/spec.md",  # new and untracked
        "specs/001-alpha/plan-input.md",
        "specs/001-alpha/checklists/requirements.md",
    )
    for document in documents:
        path = bot.source / document
        original = path.read_bytes() if path.exists() else None
        write_tree(bot.source, {document: "uncommitted\n"})
        before = snapshot(bot.source, with_mtime=True)

        result = bot.run("handover")

        assert (result.code, result.out.get("reason")) == (1, "source-dirty"), (document, result.out)
        assert result.out["paths"] == [document]
        assert snapshot(bot.source, with_mtime=True) == before, document
        assert not list(bot.records.glob("*.jsonl")), document
        if original is None:
            path.unlink()
        else:
            path.write_bytes(original)

    bot.ok("handover")


def test_uncommitted_change_of_a_finished_spec_does_not_stop_handover(make_bot):
    bot = make_bot({"001-alpha": "done", "002-beta": "tasks"})
    write_tree(bot.source, {"specs/001-alpha/spec.md": "uncommitted\n"})
    before = snapshot(bot.source, with_mtime=True)

    out = bot.ok("handover")

    assert out["specs"] == ["002-beta"]
    assert snapshot(bot.source, with_mtime=True) == before


# --------------------------------------------------------- handover: the specs

def test_specs_are_the_unfinished_ones_of_the_maintainer_and_origin(make_bot):
    bot = make_bot({"001-alpha": "done", "002-beta": "tasks", "004-delta": "tasks", "005-epsilon": "spec"})
    other = bot.tmp / "other"
    git_run(bot.tmp, "clone", "--quiet", str(bot.origin), str(other))
    # origin only: a new spec, and 004 finished there
    write_tree(other, {**bot.spec_files("003-gamma", "tasks"), **bot.spec_files("004-delta", "done")})
    git_commit_all(other, "on origin")
    git_run(other, "push", "--quiet", "origin", "HEAD:refs/heads/main")
    # the maintainer only: a new spec, and 002 finished there
    bot.commit_source({**bot.spec_files("006-zeta", "spec"), **bot.spec_files("002-beta", "done")})

    out = bot.ok("handover")

    assert out["specs"] == ["003-gamma", "005-epsilon", "006-zeta"]
    assert bot.events("handover")[0]["specs"] == out["specs"]


# --------------------------------------------------------- stop

def test_stop_ends_supervision_until_the_next_handover(bot):
    result = bot.run("stop", "--reason", "nothing yet")
    assert (result.code, result.out.get("reason")) == (3, "not-handed-over"), result.out

    bot.ok("handover")
    stopped = bot.ok("stop", "--reason", "enough")
    assert stopped["open_pr"] is None
    assert (stopped["event"]["type"], stopped["event"]["reason"]) == ("stop", "enough")
    assert bot.events()[-1] == stopped["event"]

    for args in (("stop", "--reason", "again"), ("wait", "--until", "2020-09-13T13:00:00Z", "--reason", "CI")):
        result = bot.run(*args)
        assert (result.code, result.out.get("reason")) == (3, "not-handed-over"), (args, result.out)
    assert [e["type"] for e in bot.events()] == ["handover", "stop"]

    again = bot.ok("handover")
    assert (again["created"], again["recorded"]) == (False, True)
    events = bot.events()
    assert [e["type"] for e in events] == ["handover", "stop", "handover"]
    assert [e["id"] for e in events] == sorted({e["id"] for e in events})
    bot.ok("stop", "--reason", "supervised again")
