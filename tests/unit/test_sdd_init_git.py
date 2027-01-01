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

from conftest import (
    AGY_MANIFEST,
    FAKE_VERSION,
    fake_official_files,
    find_bash,
    git_run,
    make_claude_only,
    snapshot,
    write_fake_official_output,
    write_tree,
)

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

# ============================================= US1: init creates the repository

OFFICIAL = sorted(fake_official_files())
OFFICIAL_SH = [p for p in OFFICIAL if p.endswith(".sh")]
CREATED = sorted(OFFICIAL + [".specify/.gitattributes"])
OTHER_FILES = "Git: other files are not committed. Review and commit them yourself before running /sdd-drive."
CONSTITUTION = ".specify/memory/constitution.md"
SKILL = ".claude/skills/speckit-plan/SKILL.md"
AGY_SKILL = ".agents/skills/speckit-plan/SKILL.md"
AGY_FILES = [p for p in CREATED if p.startswith(".agents/") or p == AGY_MANIFEST]
AGY_MISSING = "Agy: this project has Spec Kit for Claude only. Run /sdd-update to add agy."


class Init:
    """Runs main() in-process; the official tool and the version lookup are replaced."""

    def __init__(self, module, capsys, monkeypatch):
        self.module, self.capsys, self.monkeypatch = module, capsys, monkeypatch
        self.official_versions: list[str] = []

    def official(self, version: str, dest: Path, integration: str) -> None:
        self.official_versions.append(version)
        write_fake_official_output(Path(dest), version, integration)

    def __call__(self, root: Path, command: str = "init") -> tuple[int, list[str], str]:
        self.monkeypatch.chdir(root)
        self.capsys.readouterr()
        code = self.module.main([command], resolve_version=lambda: FAKE_VERSION, run_official=self.official)
        captured = self.capsys.readouterr()
        return code, captured.out.splitlines(), captured.err


@pytest.fixture
def init(sdd_init, capsys, monkeypatch):
    return Init(sdd_init, capsys, monkeypatch)


def committed(root: Path, ref: str = "HEAD") -> dict[str, str]:
    """Mode of every file in the commit."""
    rows = git_run(root, "ls-tree", "-r", ref).splitlines()
    return {row.split("\t", 1)[1]: row.split(" ")[0] for row in rows}


def commits(root: Path) -> int:
    done = subprocess.run(["git", "rev-list", "--count", "--all"], cwd=root, capture_output=True)
    return int(done.stdout) if done.returncode == 0 else 0


def status(root: Path) -> str:
    return git_run(root, "status", "--porcelain", "--untracked-files=all")


def git_lines(out: list[str]) -> list[str]:
    return [text for text in out if text.startswith("Git:")]


def created_line(root: Path, files: int) -> str:
    short = git_run(root, "rev-parse", "--short", "HEAD").strip()
    return f"Git: created a repository and the initial commit {short} with {files} files."


def test_an_empty_directory_gets_a_repository_and_one_commit(init, make_project):
    root = make_project(git=False)

    code, out, err = init(root)

    assert code == 0 and err == ""
    assert git_lines(out) == [created_line(root, len(CREATED) + 1)]
    assert commits(root) == 1 and status(root) == ""
    files = committed(root)
    assert sorted(files) == sorted(CREATED + [RECORD])
    assert {SKILL, AGY_SKILL, AGY_MANIFEST} <= set(files), "one commit holds both agents"
    assert {p for p, mode in files.items() if mode == "100755"} == set(OFFICIAL_SH)
    assert git_run(root, "log", "--format=%B").strip() == f"chore: add Spec Kit {FAKE_VERSION} with sdd-init"
    assert not [text for text in out if text.startswith(("staged", "excluded"))]
    record = json.loads(git_run(root, "show", f"HEAD:{RECORD}"))
    assert record["repository_created"] is True
    assert {e["path"] for e in record["entries"] if e["staged_executable"]} == set(OFFICIAL_SH)


def test_the_maintainers_files_are_left_out_of_the_commit(init, make_project):
    root = make_project(git=False)
    write_tree(root, {"notes.txt": "mine\n", CONSTITUTION: "my constitution\n"})

    code, out, _ = init(root)

    assert code == 0
    assert git_lines(out) == [created_line(root, len(CREATED)), OTHER_FILES]
    assert sorted(committed(root)) == sorted([p for p in CREATED if p != CONSTITUTION] + [RECORD])
    assert status(root).splitlines() == [f"?? {CONSTITUTION}", "?? notes.txt"]
    assert (root / "notes.txt").read_bytes() == b"mine\n"
    assert (root / CONSTITUTION).read_bytes() == b"my constitution\n"


@pytest.mark.parametrize("shown", ["no", "normal"])
def test_the_reminder_does_not_depend_on_status_show_untracked_files(init, make_project, shown):
    root = make_project(git=False)
    write_tree(root, {"notes.txt": "mine\n"})
    config = Path(os.environ["GIT_CONFIG_GLOBAL"])
    config.write_bytes(config.read_bytes() + f"[status]\n\tshowUntrackedFiles = {shown}\n".encode())

    assert OTHER_FILES in init(root)[1]


def test_a_clone_gets_the_executable_scripts(init, make_project, tmp_path):
    root = make_project(git=False)
    init(root)

    git_run(tmp_path, "clone", "--quiet", str(root), str(tmp_path / "clone"))

    assert committed(tmp_path / "clone") == committed(root)
    assert status(tmp_path / "clone") == ""


def test_a_second_run_changes_nothing(init, make_project):
    root = make_project(git=False)
    init(root)
    before = snapshot(root, with_mtime=True)

    code, out, err = init(root)

    assert code == 0 and err == ""
    assert out == [f"Spec Kit {FAKE_VERSION} is already initialized. Nothing changed."]
    after = snapshot(root, with_mtime=True)
    # git itself may refresh its index while looking.
    assert {k: v for k, v in after.items() if not k.startswith(".git/")} == {
        k: v for k, v in before.items() if not k.startswith(".git/")
    }
    assert commits(root) == 1


def test_files_changed_since_an_earlier_partial_run_are_excluded(init, sdd_init, make_project, monkeypatch):
    root = make_project(git=False)
    real_copy = sdd_init.copy_new_file

    class Killed(BaseException):
        """Not caught by sdd-init, so nothing is undone: like a forced kill."""

    def failing_copy(source, target):
        if Path(target).name == "plan-template.md":
            raise Killed
        real_copy(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(sdd_init, "copy_new_file", failing_copy)
        with pytest.raises(Killed):
            init(root)
    assert not (root / ".git").exists(), "a failed import creates no repository"
    (root / SKILL).write_bytes(b"changed\n")

    code, out, _ = init(root)

    assert code == 0
    assert [text for text in out if text.startswith("excluded")] == [
        f"excluded  {SKILL} (modified since init, not committed)"
    ]
    assert SKILL not in committed(root)
    assert OTHER_FILES in out


def test_ignored_files_are_listed_and_not_forced_in(init, make_project):
    root = make_project(git=False)
    write_tree(root, {".gitignore": "speckit-plan/\n*.json\n!sdd-init.json\n"})

    code, out, _ = init(root)

    assert code == 0
    ignored = [
        ".agents/skills/speckit-plan/SKILL.md",
        SKILL,
        ".specify/init-options.json",
        ".specify/integration.json",
        ".specify/integrations/agy.manifest.json",
        ".specify/integrations/claude.manifest.json",
    ]
    assert [text for text in out if text.startswith("excluded")] == [
        f"excluded  {path} (ignored by git, not committed)" for path in ignored
    ]
    assert sorted(committed(root)) == sorted([p for p in CREATED if p not in ignored] + [RECORD])
    # The ignore rules hide them; only the .gitignore itself is left to commit.
    assert status(root).splitlines() == ["?? .gitignore"]


def test_the_maintainers_git_settings_are_used(init, make_project, tmp_path):
    hooks = tmp_path / "hooks"
    write_tree(hooks, {"post-commit": "#!/bin/sh\necho ran > hook-ran.txt\n"})
    os.chmod(hooks / "post-commit", 0o755)
    config = Path(os.environ["GIT_CONFIG_GLOBAL"])
    settings = f"[init]\n\tdefaultBranch = trunk\n[core]\n\thooksPath = {hooks.as_posix()}\n"
    config.write_bytes(config.read_bytes() + settings.encode("utf-8"))
    root = make_project(git=False)

    code, _, _ = init(root)

    assert code == 0
    assert git_run(root, "symbolic-ref", "--short", "HEAD").strip() == "trunk"
    assert (root / "hook-ran.txt").is_file()
    assert git_run(root, "log", "--format=%an <%ae>").strip() == "test <test@example.invalid>"


# ============================= US1: imported earlier, still in no repository


def import_without_repository(init, sdd_init, monkeypatch, root: Path) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(sdd_init, "repository_state", lambda _root: ("unknown", "kept outside git"))
        assert init(root)[0] == 0
    assert not (root / ".git").exists()
    init.official_versions.clear()


def test_an_earlier_import_gets_its_repository_without_going_online(init, sdd_init, make_project, monkeypatch):
    root = make_project(git=False)
    import_without_repository(init, sdd_init, monkeypatch, root)
    (root / SKILL).write_bytes(b"changed\n")

    code, out, err = init(root)

    assert code == 0 and err == ""
    assert out[:4] == [
        f"excluded  {SKILL} (modified since init, not committed)",
        f"Spec Kit {FAKE_VERSION} is already initialized. Nothing was created.",
        created_line(root, len(CREATED)),
        OTHER_FILES,
    ]
    assert out[4].startswith("Next: ") and len(out) == 6
    assert init.official_versions == []
    assert commits(root) == 1 and SKILL not in committed(root)

    before = (root / RECORD).read_bytes()
    assert init(root)[1] == [f"Spec Kit {FAKE_VERSION} is already initialized. Nothing changed."]
    assert commits(root) == 1 and (root / RECORD).read_bytes() == before


def test_an_earlier_import_that_cannot_be_judged_only_says_why(init, sdd_init, make_project, monkeypatch):
    root = make_project(git=False)
    import_without_repository(init, sdd_init, monkeypatch, root)
    (root / ".git").write_bytes(b"x")
    before = snapshot(root, with_mtime=True)

    code, out, err = init(root)

    assert code == 0 and err == ""
    assert out[0] == f"Spec Kit {FAKE_VERSION} is already initialized. Nothing changed."
    assert out[1].startswith(
        "Git: no repository was created, because it is unclear whether this project is already in one: "
    )
    assert len(out) == 2
    assert snapshot(root, with_mtime=True) == before
    assert init.official_versions == []


# =============================================================== US1: failures

MESSAGE = f"chore: add Spec Kit {FAKE_VERSION} with sdd-init"
COMMIT_COMMAND = f'git commit -m "{MESSAGE}"'
WILL_NOT_COMMIT = "Running /sdd-init again will not commit: the project is already in a repository."
INIT_FAILED = "Git: no repository was created: git init failed."
COMMIT_FAILED = "Git: created a repository, but the initial commit failed."


def add_config(text: str) -> None:
    config = Path(os.environ["GIT_CONFIG_GLOBAL"])
    config.write_bytes(config.read_bytes() + text.encode("utf-8"))


def commands(err: str) -> list[str]:
    """The commands sdd-init lists; git's own output above them may hold examples of its own."""
    _, _, listed = err.partition("Fix the cause, then run:\n")
    return [text.strip() for text in listed.splitlines() if text.startswith("  git ")]


def run_commands(root: Path, err: str) -> None:
    for command in commands(err):
        done = subprocess.run([find_bash(), "-c", command], cwd=root, capture_output=True)
        assert done.returncode == 0, (command, done.stderr)


def assert_import_kept(root: Path, out: list[str]) -> None:
    for rel, content in fake_official_files().items():
        assert (root / rel).read_bytes() == content.encode("utf-8"), rel
    assert not [p for p in CREATED if not (root / p).is_file()], "exit code 5 undoes nothing"
    assert json.loads((root / RECORD).read_bytes())["status"] == "complete"
    assert f"Spec Kit {FAKE_VERSION} initialized: {len(CREATED)} created, 0 skipped." in out
    assert out[-2].startswith("Next: ")


def assert_initial_commit_is_complete(root: Path) -> None:
    files = committed(root)
    assert sorted(files) == sorted(CREATED + [RECORD])
    assert {p for p, mode in files.items() if mode == "100755"} == set(OFFICIAL_SH)
    assert commits(root) == 1 and status(root) == ""


def without_identity(monkeypatch, tmp_path: Path) -> Path:
    config = tmp_path / "empty-gitconfig"
    config.write_bytes(b"")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    for name in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "EMAIL"):
        monkeypatch.delenv(name, raising=False)
    return config


def test_without_an_identity_the_commit_fails_and_the_command_finishes_it(init, make_project, monkeypatch, tmp_path):
    root = make_project(git=False)
    config = without_identity(monkeypatch, tmp_path)

    code, out, err = init(root)

    assert code == 5
    assert_import_kept(root, out)
    assert git_lines(out) == [COMMIT_FAILED]
    assert commits(root) == 0
    assert err.startswith("error: git commit failed: ")
    assert "user.name" in err and "user.email" in err and WILL_NOT_COMMIT in err
    assert commands(err) == [COMMIT_COMMAND]
    assert config.read_bytes() == b"", "no identity is set for the maintainer"

    # Running again does not commit: the project is in a repository now.
    assert init(root)[0] == 0 and commits(root) == 0

    config.write_bytes(b"[user]\n\tname = test\n\temail = test@example.invalid\n")
    run_commands(root, err)
    assert_initial_commit_is_complete(root)


def test_a_signing_failure_is_reported_and_not_bypassed(init, make_project, tmp_path):
    missing = (tmp_path / "no-such-gpg").as_posix()
    add_config(f"[commit]\n\tgpgSign = true\n[gpg]\n\tprogram = {missing}\n")
    root = make_project(git=False)

    code, out, err = init(root)

    assert code == 5
    assert_import_kept(root, out)
    assert git_lines(out) == [COMMIT_FAILED]
    assert commits(root) == 0 and "user.email" not in err
    assert commands(err) == [COMMIT_COMMAND]


def test_a_rejecting_hook_is_reported_with_its_last_lines(init, make_project, tmp_path):
    template = tmp_path / "template"
    hook = "#!/bin/sh\nfor i in $(seq 1 30); do echo \"hook line $i\" >&2; done\nexit 1\n"
    write_tree(template, {"hooks/pre-commit": hook})
    os.chmod(template / "hooks" / "pre-commit", 0o755)
    add_config(f"[init]\n\ttemplateDir = {template.as_posix()}\n")
    root = make_project(git=False)

    code, out, err = init(root)

    assert code == 5 and commits(root) == 0
    assert_import_kept(root, out)
    assert "hook line 30" in err and "hook line 16" in err.splitlines()
    assert "hook line 15" not in err.splitlines()


def fail_git(sdd_init, monkeypatch, subcommand: str) -> None:
    real_git = sdd_init.git

    def failing(cwd, *args):
        if subcommand in args:
            return subprocess.CompletedProcess(["git", *args], 128, b"", b"fatal: it broke\n")
        return real_git(cwd, *args)

    monkeypatch.setattr(sdd_init, "git", failing)


def test_a_failing_git_init_keeps_the_files(init, sdd_init, make_project, monkeypatch):
    root = make_project(git=False)
    with monkeypatch.context() as patch:
        fail_git(sdd_init, patch, "init")
        code, out, err = init(root)

    assert code == 5
    assert_import_kept(root, out)
    assert git_lines(out) == [INIT_FAILED]
    assert not (root / ".git").exists()
    assert err.splitlines()[:2] == ["error: git init failed: it broke", "fatal: it broke"]
    assert "run /sdd-init again" in err and commands(err) == []

    assert init(root)[0] == 0
    assert_initial_commit_is_complete(root)


@pytest.mark.parametrize("step", ["git add", "writing the record"])
def test_a_failure_before_the_commit_can_be_finished_by_hand(init, sdd_init, make_project, monkeypatch, step):
    root = make_project(git=False)
    with monkeypatch.context() as patch:
        if step == "git add":
            fail_git(sdd_init, patch, "add")
        else:
            real_write = sdd_init.write_record

            def write(target, record):
                if record.repository_created:
                    raise OSError("disk full")
                real_write(target, record)

            patch.setattr(sdd_init, "write_record", write)
        code, out, err = init(root)

    assert code == 5
    assert_import_kept(root, out)
    assert git_lines(out) == [COMMIT_FAILED]
    assert (root / ".git").is_dir() and commits(root) == 0
    assert err.startswith(f"error: {step} failed: ")
    assert WILL_NOT_COMMIT in err and "excluded" not in err
    assert commands(err) == [
        "git add .specify .claude/skills/speckit-* .agents/skills/speckit-*",
        "git add --chmod=+x .specify/scripts/bash/*.sh",
        COMMIT_COMMAND,
    ]
    run_commands(root, err)
    assert_initial_commit_is_complete(root)


def test_a_claude_only_project_is_told_to_add_only_claudes_skills(init, sdd_init, make_project, monkeypatch):
    root = make_project(git=False)
    import_without_repository(init, sdd_init, monkeypatch, root)
    make_claude_only(root)
    with monkeypatch.context() as patch:
        fail_git(sdd_init, patch, "add")
        code, out, err = init(root)

    assert code == 5 and commits(root) == 0
    assert out[-1] == AGY_MISSING
    assert commands(err) == [
        "git add .specify .claude/skills/speckit-*",
        "git add --chmod=+x .specify/scripts/bash/*.sh",
        COMMIT_COMMAND,
    ]
    run_commands(root, err)
    assert sorted(committed(root)) == sorted([p for p in CREATED if p not in AGY_FILES] + [RECORD])
    assert status(root) == ""


def test_an_ignored_record_fails_the_commit(init, make_project):
    root = make_project(git=False)
    write_tree(root, {".gitignore": "sdd-init.json\n"})

    code, out, err = init(root)

    assert code == 5 and commits(root) == 0
    assert_import_kept(root, out)
    assert err.startswith(f"error: git add failed: {RECORD} is ignored by git")
    assert json.loads((root / RECORD).read_bytes())["repository_created"] is True


def test_a_modified_file_is_pointed_out_before_the_manual_git_add(init, sdd_init, make_project, monkeypatch):
    root = make_project(git=False)
    import_without_repository(init, sdd_init, monkeypatch, root)
    (root / SKILL).write_bytes(b"changed\n")
    fail_git(sdd_init, monkeypatch, "add")

    code, out, err = init(root)

    assert code == 5
    assert out[0] == f"excluded  {SKILL} (modified since init, not committed)"
    assert "check the files listed as excluded" in err


def test_a_failed_import_creates_no_repository(init, sdd_init, make_project, monkeypatch):
    root = make_project(git=False)

    def failing_copy(source, target):
        raise OSError("disk full")

    monkeypatch.setattr(sdd_init, "copy_new_file", failing_copy)

    assert init(root)[0] == 1
    assert not (root / ".git").exists()
    assert list(root.iterdir()) == [], "everything the run had written was undone"


# ================================================ US2: an existing repository

BARE_MESSAGE = (
    "Git: not a git repository, and none was created. Executable bits cannot be recorded "
    "until the files are added with: git add --chmod=+x .specify/scripts/bash/*.sh"
)


def git_state(repository: Path) -> tuple[int, str, str, bytes]:
    """Commit count, branches, HEAD and configuration."""
    git_dir = Path(git_run(repository, "rev-parse", "--absolute-git-dir").strip())
    common = git_dir if (git_dir / "config").is_file() else git_dir.parent.parent
    return (
        commits(repository),
        git_run(repository, "for-each-ref"),
        (git_dir / "HEAD").read_text(),
        (common / "config").read_bytes(),
    )


@pytest.mark.parametrize("where", ["root", "no commit", "subdirectory", "worktree"])
def test_init_inside_a_repository_creates_nothing_and_commits_nothing(init, make_project, tmp_path, where):
    repository = make_project(git=True)
    if where != "no commit":
        empty_commit(repository)
    start = repository
    if where == "subdirectory":
        start = repository / "sub"
        start.mkdir()
    elif where == "worktree":
        start = tmp_path / "tree"
        git_run(repository, "worktree", "add", "--quiet", str(start))
    project = start if where == "worktree" else repository
    before = git_state(project)

    code, out, err = init(start)

    assert code == 0 and err == ""
    assert git_lines(out) == [
        f"Git: {len(OFFICIAL_SH)} files were added to the index and nothing was committed. "
        f"{len(CREATED)} paths are uncommitted."
    ]
    assert not [text for text in out if text.startswith("excluded")]
    assert git_state(project) == before
    assert not (start / "sub" / ".git").exists()
    if where == "subdirectory":
        assert not (start / ".git").exists() and (repository / RECORD).is_file()
    record = json.loads((project / RECORD).read_bytes())
    assert "repository_created" not in record

    assert init(start)[1] == [f"Spec Kit {FAKE_VERSION} is already initialized. Nothing changed."]
    assert git_state(project) == before


def test_init_in_a_bare_repository_creates_nothing(init, make_project):
    root = make_project(git=False)
    git_run(root, "init", "--quiet", "--bare")
    before = git_state(root)

    code, out, err = init(root)

    assert code == 0 and err == ""
    assert git_lines(out) == [BARE_MESSAGE]
    assert git_state(root) == before and not (root / ".git").exists()

    assert init(root)[1] == [f"Spec Kit {FAKE_VERSION} is already initialized. Nothing changed."]
    assert git_state(root) == before


@pytest.mark.parametrize("cause", ["damaged .git file", "different owner"])
def test_init_that_cannot_be_judged_reports_why_and_creates_nothing(init, make_project, monkeypatch, cause):
    if cause == "damaged .git file":
        root = make_project(git=False)
        (root / ".git").write_bytes(b"x")
    else:
        root = make_project(git=True)
        with monkeypatch.context() as patch:
            patch.setenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")
            if subprocess.run(["git", "rev-parse", "--git-dir"], cwd=root, capture_output=True).returncode == 0:
                pytest.skip("this git does not honour GIT_TEST_ASSUME_DIFFERENT_OWNER")
        monkeypatch.setenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")

    code, out, err = init(root)

    assert code == 0 and err == ""
    lines = git_lines(out)
    assert len(lines) == 1 and lines[0].startswith(
        "Git: no repository was created, because it is unclear whether this project is already in one: "
    )
    assert out[-2].startswith("Next: ")
    assert (root / RECORD).is_file()
    monkeypatch.delenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", raising=False)
    if cause == "damaged .git file":
        assert (root / ".git").read_bytes() == b"x"
    else:
        assert commits(root) == 0 and git_run(root, "ls-files") == ""


# ============================================ US3: remove keeps the repository

KEPT = "Git: the repository created by sdd-init and all its commits were kept."


def test_remove_keeps_the_repository_and_every_commit(init, make_project):
    root = make_project(git=False)
    init(root)
    write_tree(root, {"mine.txt": "x\n"})
    git_run(root, "add", "mine.txt")
    git_run(root, "commit", "--quiet", "-m", "mine")
    history = git_run(root, "log", "--all", "--format=%H")

    code, out, err = init(root, "remove")

    assert code == 0 and err == ""
    assert git_lines(out) == [f"{KEPT} The deletions are not committed."]
    assert out[-1] == git_lines(out)[0]
    assert not [text for text in out if text.startswith("unstaged")]
    assert git_run(root, "log", "--all", "--format=%H") == history
    assert not (root / ".specify").exists() and (root / "mine.txt").is_file()
    assert sorted(status(root).splitlines()) == sorted(f" D {p}" for p in CREATED + [RECORD])


def test_filling_in_a_missing_file_keeps_repository_created(init, make_project):
    root = make_project(git=False)
    init(root)
    (root / SKILL).unlink()

    assert init(root)[0] == 0

    assert (root / SKILL).is_file()
    assert json.loads((root / RECORD).read_bytes())["repository_created"] is True
    code, out, _ = init(root, "remove")
    assert code == 0
    assert git_lines(out) == [f"{KEPT} The deletions are not committed."]


def test_remove_after_a_failed_initial_commit_leaves_nothing_in_the_index(init, make_project, monkeypatch, tmp_path):
    root = make_project(git=False)
    without_identity(monkeypatch, tmp_path)
    assert init(root)[0] == 5

    code, out, _ = init(root, "remove")

    assert code == 0
    assert [text for text in out if text.startswith("unstaged")] == [f"unstaged  {p}" for p in CREATED + [RECORD]]
    assert git_run(root, "ls-files") == "" and status(root) == ""
    assert (root / ".git").is_dir()


def test_remove_that_deletes_nothing_does_not_mention_deletions(init, make_project):
    root = make_project(git=False)
    init(root)
    for path in CREATED:
        (root / path).write_bytes(b"changed\n")

    code, out, _ = init(root, "remove")

    assert code == 0
    assert git_lines(out) == [KEPT]
    assert commits(root) == 1
