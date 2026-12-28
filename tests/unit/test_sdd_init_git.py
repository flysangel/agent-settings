"""sdd-init creating the git repository and its initial commit.

Contracts: specs/013-sdd-init-git/contracts/cli.md and data-model.md. git is the
real one; only the official tool and the version lookup are replaced.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from conftest import git_run

RECORD = ".specify/sdd-init.json"

# ================================================================== record


def plain_record(sdd_init, **changes):
    entry = sdd_init.Entry(".specify/templates/a.md", "a" * 64, "speckit")
    return sdd_init.Record("complete", "1.2.3", [entry], [".specify"], **changes)


def test_repository_created_is_written_after_created_dirs_and_read_back(sdd_init, tmp_path):
    sdd_init.write_record(tmp_path, plain_record(sdd_init, repository_created=True))

    data = json.loads((tmp_path / RECORD).read_bytes().decode("utf-8"))
    assert data["schema"] == 1
    assert data["repository_created"] is True
    assert list(data)[-2:] == ["created_dirs", "repository_created"]
    assert sdd_init.load_record(tmp_path).repository_created is True


@pytest.mark.parametrize("value", [None, False])
def test_a_record_without_the_field_is_rewritten_with_the_same_bytes(sdd_init, tmp_path, value):
    sdd_init.write_record(tmp_path, plain_record(sdd_init))
    before = (tmp_path / RECORD).read_bytes()
    assert b"repository_created" not in before
    if value is False:
        data = json.loads(before)
        data["repository_created"] = False
        (tmp_path / RECORD).write_bytes(json.dumps(data).encode("utf-8"))

    record = sdd_init.load_record(tmp_path)
    sdd_init.write_record(tmp_path, record)

    assert record.repository_created is False
    assert (tmp_path / RECORD).read_bytes() == before


@pytest.mark.parametrize("value", ["true", 1, 0, None, []])
def test_a_repository_created_that_is_not_a_boolean_is_unreadable(sdd_init, tmp_path, value):
    sdd_init.write_record(tmp_path, plain_record(sdd_init))
    data = json.loads((tmp_path / RECORD).read_bytes())
    data["repository_created"] = value
    (tmp_path / RECORD).write_bytes(json.dumps(data).encode("utf-8"))

    with pytest.raises(sdd_init.InvalidRecord) as caught:
        sdd_init.load_record(tmp_path)

    assert caught.value.kind == "unreadable"


# ======================================================== repository state


def empty_commit(root: Path) -> None:
    git_run(root, "commit", "--quiet", "--allow-empty", "-m", "first")


def state(sdd_init, root: Path) -> str:
    result, reason = sdd_init.repository_state(root)
    assert bool(reason) == (result == "unknown"), (result, reason)
    assert "\n" not in reason
    return result


def test_a_plain_directory_is_not_in_a_repository(sdd_init, make_project):
    assert state(sdd_init, make_project(git=False)) == "none"


@pytest.mark.parametrize("commit", [False, True])
def test_the_root_and_a_subdirectory_of_a_repository_are_inside(sdd_init, make_project, commit):
    root = make_project(git=True)
    if commit:
        empty_commit(root)
    (root / "sub" / "deeper").mkdir(parents=True)

    assert state(sdd_init, root) == "inside"
    assert state(sdd_init, root / "sub" / "deeper") == "inside"


def test_a_worktree_is_inside(sdd_init, make_project, tmp_path):
    root = make_project(git=True)
    empty_commit(root)
    git_run(root, "worktree", "add", "--quiet", str(tmp_path / "tree"))

    assert state(sdd_init, tmp_path / "tree") == "inside"


def test_a_bare_repository_is_inside(sdd_init, make_project):
    root = make_project(git=False)
    git_run(root, "init", "--quiet", "--bare")

    assert state(sdd_init, root) == "inside"


def test_git_dir_naming_a_repository_is_inside(sdd_init, make_project, monkeypatch):
    other = make_project(git=True)
    root = make_project(git=False)
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))

    assert state(sdd_init, root) == "inside"


@pytest.mark.parametrize(
    "variable", ["GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR"]
)
def test_git_location_variables_without_a_repository_are_unknown(sdd_init, make_project, monkeypatch, tmp_path, variable):
    root = make_project(git=False)
    monkeypatch.setenv(variable, str(tmp_path / "nowhere"))

    assert state(sdd_init, root) == "unknown"


def test_an_empty_git_directory_is_unknown(sdd_init, make_project):
    root = make_project(git=False)
    (root / ".git").mkdir()

    assert state(sdd_init, root) == "unknown"


@pytest.mark.parametrize("content", ["x", "gitdir: nowhere\n"])
def test_a_damaged_git_file_is_unknown(sdd_init, make_project, content):
    root = make_project(git=False)
    (root / ".git").write_bytes(content.encode("utf-8"))

    assert state(sdd_init, root) == "unknown"


def test_a_repository_git_stops_short_of_is_unknown(sdd_init, make_project, monkeypatch):
    root = make_project(git=True)
    (root / "a" / "b").mkdir(parents=True)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str((root / "a").resolve()))

    assert state(sdd_init, root / "a" / "b") == "unknown"


def test_a_directory_that_cannot_be_checked_is_unknown(sdd_init, make_project, monkeypatch):
    root = make_project(git=False)
    real_lstat = os.lstat

    def lstat(path, *args, **kwargs):
        if Path(path).name == ".git":
            raise PermissionError("denied")
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(sdd_init.os, "lstat", lstat)

    assert state(sdd_init, root) == "unknown"


def test_a_repository_owned_by_someone_else_is_unknown(sdd_init, make_project, monkeypatch):
    root = make_project(git=True)
    monkeypatch.setenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")
    if subprocess.run(["git", "rev-parse", "--git-dir"], cwd=root, capture_output=True).returncode == 0:
        pytest.skip("this git does not honour GIT_TEST_ASSUME_DIFFERENT_OWNER")

    assert state(sdd_init, root) == "unknown"
