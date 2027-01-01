"""Cross-platform exchange: a project initialized on one platform is used on the other.

Runs only in the CI jobs that set SDD_CROSS_PLATFORM (see .github/workflows/ci.yml):

- SDD_CROSS_PLATFORM=produce  run init in a folder that is not a repository, and
  write a git bundle of its initial commit plus a sorted file list into
  SDD_CROSS_PLATFORM_OWN.
- SDD_CROSS_PLATFORM=verify   clone the bundle the *other* platform wrote
  (SDD_CROSS_PLATFORM_OTHER), check that both Claude and agy find their skills,
  run Spec Kit's scripts in it without any extra step, and compare its file list with this platform's (SDD_CROSS_PLATFORM_OWN).

Needs the network, like tests/integration.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import GIT_IDENTITY, real_run_env, run_sdd_init, run_spec_kit_scripts

MODE_VARIABLE = "SDD_CROSS_PLATFORM"
MODE = os.environ.get(MODE_VARIABLE, "")
BUNDLE = "repo.bundle"
FILE_LIST = "files.txt"

pytestmark = [
    pytest.mark.network,
    pytest.mark.skipif(
        MODE not in ("produce", "verify"),
        reason=f"runs only in the CI cross-platform jobs, which set {MODE_VARIABLE}",
    ),
]


def directory(variable: str) -> Path:
    value = os.environ.get(variable)
    assert value, f"{variable} must be set when {MODE_VARIABLE}={MODE}"
    return Path(value)


def git(cwd: Path, env: dict, *args: str) -> str:
    done = subprocess.run(["git", *GIT_IDENTITY, *args], cwd=cwd, env=env, capture_output=True)
    assert done.returncode == 0, done.stderr.decode("utf-8", errors="replace")
    return done.stdout.decode("utf-8")


def file_list(repo: Path, env: dict) -> str:
    """Mode and path of every committed file, sorted by path, one per line."""
    rows = []
    for row in git(repo, env, "ls-tree", "-r", "HEAD").splitlines():
        meta, path = row.split("\t", 1)
        rows.append((path, meta.split(" ")[0]))
    return "".join(f"{mode} {path}\n" for path, mode in sorted(rows))


def skill_names(repo: Path, agent_dir: str) -> set[str]:
    """The speckit-* skills of one agent, each checked to be readable and to start with frontmatter."""
    names = set()
    for folder in (repo / agent_dir / "skills").glob("speckit-*"):
        # splitlines, because a Windows clone may have CRLF line endings.
        lines = (folder / "SKILL.md").read_text(encoding="utf-8").splitlines()
        assert lines and lines[0] == "---", f"{agent_dir}: {folder.name} has no frontmatter"
        assert "---" in lines[1:], f"{agent_dir}: {folder.name} has unclosed frontmatter"
        frontmatter = lines[1 : lines.index("---", 1)]
        assert any(line.startswith("name:") for line in frontmatter), f"{agent_dir}: {folder.name} has no name"
        names.add(folder.name)
    return names


def check_both_agents(repo: Path) -> None:
    """Claude and agy have the same speckit-* skills, and Spec Kit lists both as installed."""
    claude, agy = skill_names(repo, ".claude"), skill_names(repo, ".agents")
    assert claude, "no speckit skills for Claude"
    assert claude == agy
    state = json.loads((repo / ".specify" / "integration.json").read_text(encoding="utf-8"))
    assert {"claude", "agy"} <= set(state["installed_integrations"])


@pytest.fixture
def env(tmp_path):
    home = tmp_path / "fake-home"
    home.mkdir()
    env = real_run_env(home)
    # The temporary home has no git config, and init's own commit needs an identity.
    for role in ("AUTHOR", "COMMITTER"):
        env[f"GIT_{role}_NAME"] = "test"
        env[f"GIT_{role}_EMAIL"] = "test@example.invalid"
    return env


@pytest.mark.skipif(MODE != "produce", reason=f"{MODE_VARIABLE} is not 'produce'")
def test_produce_bundle(tmp_path, env):
    out_dir = directory("SDD_CROSS_PLATFORM_OWN")
    out_dir.mkdir(parents=True, exist_ok=True)
    repo = tmp_path / "project"
    repo.mkdir()

    done = run_sdd_init(repo, env, "init")
    assert done.returncode == 0, done.stderr
    assert "\\" not in done.stdout

    git(repo, env, "bundle", "create", str(out_dir / BUNDLE), "--all")
    listing = file_list(repo, env)
    (out_dir / FILE_LIST).write_bytes(listing.encode("utf-8"))

    scripts = [row for row in listing.splitlines() if row.endswith(".sh")]
    assert scripts and all(row.startswith("100755 ") for row in scripts)
    assert "100644 .specify/.gitattributes\n" in listing
    assert "100644 .specify/sdd-init.json\n" in listing


@pytest.mark.skipif(MODE != "verify", reason=f"{MODE_VARIABLE} is not 'verify'")
def test_verify_bundle_from_the_other_platform(tmp_path, env):
    other = directory("SDD_CROSS_PLATFORM_OTHER")
    own = directory("SDD_CROSS_PLATFORM_OWN")
    clone = tmp_path / "clone"
    # Git for Windows converts line endings by default; set it explicitly so the test does not depend on the runner.
    options = ["-c", "core.autocrlf=true"] if sys.platform == "win32" else []

    git(tmp_path, env, "clone", "--quiet", *options, str(other / BUNDLE), str(clone))

    scripts = sorted((clone / ".specify" / "scripts" / "bash").glob("*.sh"))
    assert scripts
    for script in scripts:
        assert b"\r" not in script.read_bytes(), script.name
        if sys.platform != "win32":
            assert os.access(script, os.X_OK), script.name
    assert git(clone, env, "status", "--porcelain") == ""
    # What the other platform committed is usable by both agents as it is.
    check_both_agents(clone)

    # No extra step between the clone and Spec Kit's own scripts.
    run_spec_kit_scripts(clone, env)

    theirs = (other / FILE_LIST).read_bytes().decode("utf-8")
    mine = (own / FILE_LIST).read_bytes().decode("utf-8")
    assert file_list(clone, env) == theirs
    assert theirs == mine

    again = run_sdd_init(clone, env, "init")
    assert again.returncode == 0, again.stderr
    assert "is already initialized. Nothing changed." in again.stdout
