"""Integration tests: the real script, the real PyPI and the real official tool.

Everything here needs the network. A network failure is a test failure, not a
skip; offline, run `pytest -m "not network"`. All work happens under tmp_path.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

from conftest import (
    AGY_MANIFEST,
    CLAUDE_MANIFEST,
    GIT_IDENTITY,
    INTEGRATION_JSON,
    git_run,
    path_without_agy,
    real_run_env,
    run_sdd_init,
    run_spec_kit_scripts,
    snapshot,
)

pytestmark = pytest.mark.network

RECORD = ".specify/sdd-init.json"


def latest_stable_on_pypi() -> str:
    """Looked up independently of the script under test."""
    with urllib.request.urlopen("https://pypi.org/pypi/specify-cli/json", timeout=30) as response:
        releases = json.loads(response.read().decode("utf-8"))["releases"]
    stable = [
        version
        for version, files in releases.items()
        if re.fullmatch(r"\d+(\.\d+)*", version) and any(not f.get("yanked") for f in files)
    ]
    return max(stable, key=lambda v: [int(n) for n in v.split(".")])


def snap(root: Path, with_mtime: bool = False) -> dict:
    return {
        k: v
        for k, v in snapshot(root, with_mtime=with_mtime).items()
        if k != ".git/" and not k.startswith(".git/")
    }


def status(root: Path) -> str:
    return git_run(root, "status", "--porcelain", "--untracked-files=all")


@pytest.fixture
def env(tmp_path):
    home = tmp_path / "fake-home"
    home.mkdir()
    return real_run_env(home)


@pytest.fixture
def project(tmp_path, env):
    root = tmp_path / "project"
    root.mkdir()
    subprocess.run(["git", "init", "--quiet"], cwd=root, env=env, check=True, capture_output=True)
    return root


def git(root: Path, env: dict, *args: str) -> str:
    done = subprocess.run(["git", *GIT_IDENTITY, *args], cwd=root, env=env, check=True, capture_output=True)
    return done.stdout.decode("utf-8")


def skill_names(root: Path, agent_dir: str) -> set[str]:
    return {p.parent.name for p in (root / agent_dir / "skills").glob("speckit-*/SKILL.md")}


def test_init_brings_in_the_latest_stable_release(project, env, tmp_path):
    expected = latest_stable_on_pypi()
    # Neither the script nor the official tool may need agy on the machine.
    env = {**env, "PATH": path_without_agy(tmp_path / "shims")}
    assert shutil.which("agy", path=env["PATH"]) is None

    started = time.monotonic()
    done = run_sdd_init(project, env, "init")
    elapsed = time.monotonic() - started

    assert done.returncode == 0, done.stderr
    assert elapsed < 120, f"init took {elapsed:.0f} seconds"
    out = done.stdout.splitlines()
    record = json.loads((project / RECORD).read_bytes().decode("utf-8"))
    assert record["speckit_version"] == expected
    assert record["status"] == "complete"
    created = [l.split()[1] for l in out if l.startswith("created ")]
    assert out[-4] == f"Spec Kit {expected} initialized: {len(created)} created, 0 skipped."
    assert out[-2:] == [
        "Next: run /sdd-grill to be questioned until the constitution and specs are decided.",
        "Or use Spec Kit directly: run /speckit-constitution, then /speckit-specify.",
    ]
    assert created == sorted(e["path"] for e in record["entries"])
    assert "\\" not in done.stdout

    scripts = sorted(p.name for p in (project / ".specify" / "scripts" / "bash").glob("*.sh"))
    assert scripts, "no .sh scripts were installed"
    assert not (project / ".specify" / "scripts" / "powershell").exists()
    skills = skill_names(project, ".claude")
    assert {"speckit-constitution", "speckit-specify", "speckit-plan"} <= skills
    assert skill_names(project, ".agents") == skills
    integrations = json.loads((project / INTEGRATION_JSON).read_bytes().decode("utf-8"))
    assert sorted(integrations["installed_integrations"]) == ["agy", "claude"]
    assert {CLAUDE_MANIFEST, AGY_MANIFEST} <= set(created)
    assert {f".agents/skills/{name}/SKILL.md" for name in skills} <= set(created)
    options = json.loads((project / ".specify" / "init-options.json").read_bytes().decode("utf-8"))
    assert options["speckit_version"] == expected
    assert (project / ".specify" / ".gitattributes").read_bytes() == b"scripts/bash/*.sh text eol=lf\n"

    # The .sh files, and only they, are in the index, as executables.
    staged = [l.split()[1] for l in out if l.startswith("staged ")]
    assert sorted(Path(p).name for p in staged) == scripts
    index = {row.split("\t")[1]: row.split(" ")[0] for row in git_run(project, "ls-files", "-s").splitlines()}
    assert index == {path: "100755" for path in staged}
    assert out[-3] == (
        f"Git: {len(staged)} files were added to the index and nothing was committed. "
        f"{len(created)} paths are uncommitted."
    )
    assert subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=project, capture_output=True).returncode != 0

    before = snap(project, with_mtime=True)
    before_status = status(project)

    again = run_sdd_init(project, env, "init")

    assert again.returncode == 0, again.stderr
    assert again.stdout.splitlines() == [f"Spec Kit {expected} is already initialized. Nothing changed."]
    assert snap(project, with_mtime=True) == before
    assert status(project) == before_status


def test_init_in_an_empty_directory_makes_the_initial_commit(tmp_path, env):
    # The identity comes from the environment only; no configuration of the machine is read.
    env = {
        **env,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "XDG_CONFIG_HOME": str(tmp_path / "no-config"),
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    root = tmp_path / "empty"
    root.mkdir()

    done = run_sdd_init(root, env, "init")

    assert done.returncode == 0, done.stderr
    out = done.stdout.splitlines()
    record = json.loads((root / RECORD).read_bytes().decode("utf-8"))
    version = record["speckit_version"]
    assert record["status"] == "complete"
    assert record["repository_created"] is True
    recorded = sorted([e["path"] for e in record["entries"]] + [RECORD])
    created = [l.split()[1] for l in out if l.startswith("created ")]
    assert sorted(created + [RECORD]) == recorded
    assert not [l for l in out if l.startswith(("staged ", "excluded ", "skipped ", "warning "))]

    short = git(root, env, "rev-parse", "--short", "HEAD").strip()
    assert out[-4:] == [
        f"Spec Kit {version} initialized: {len(created)} created, 0 skipped.",
        f"Git: created a repository and the initial commit {short} with {len(recorded)} files.",
        "Next: run /sdd-grill to be questioned until the constitution and specs are decided.",
        "Or use Spec Kit directly: run /speckit-constitution, then /speckit-specify.",
    ]
    assert git(root, env, "rev-list", "--all", "--count").strip() == "1"
    assert git(root, env, "log", "-1", "--format=%s").strip() == f"chore: add Spec Kit {version} with sdd-init"
    assert git(root, env, "status", "--porcelain", "--untracked-files=all") == ""

    rows = git(root, env, "ls-tree", "-r", "HEAD").splitlines()
    modes = {row.split("\t")[1]: row.split(" ")[0] for row in rows}
    assert sorted(modes) == recorded
    scripts = [path for path in modes if path.endswith(".sh")]
    assert scripts, "no .sh scripts were committed"
    assert {path: modes[path] for path in scripts} == {path: "100755" for path in scripts}

    before = snap(root, with_mtime=True)
    head = git(root, env, "rev-parse", "HEAD")

    again = run_sdd_init(root, env, "init")

    assert again.returncode == 0, again.stderr
    assert again.stdout.splitlines() == [f"Spec Kit {version} is already initialized. Nothing changed."]
    assert snap(root, with_mtime=True) == before
    assert git(root, env, "rev-parse", "HEAD") == head
    assert git(root, env, "status", "--porcelain", "--untracked-files=all") == ""


def test_spec_kit_scripts_run_in_a_clone_made_with_autocrlf(project, env, tmp_path):
    done = run_sdd_init(project, env, "init")
    assert done.returncode == 0, done.stderr
    git(project, env, "add", "-A")
    git(project, env, "commit", "--quiet", "-m", "spec kit")

    clone = tmp_path / "clone"
    git(tmp_path, env, "clone", "--quiet", "-c", "core.autocrlf=true", str(project), str(clone))

    scripts = sorted((clone / ".specify" / "scripts" / "bash").glob("*.sh"))
    assert scripts
    for script in scripts:
        assert b"\r" not in script.read_bytes(), script.name
    # The clone really converts other text files, so the rule is what keeps .sh as LF.
    assert b"\r\n" in (clone / ".specify" / "templates" / "plan-template.md").read_bytes()
    index = {row.split("\t")[1]: row.split(" ")[0] for row in git_run(clone, "ls-files", "-s").splitlines()}
    for script in scripts:
        assert index[script.relative_to(clone).as_posix()] == "100755"
    assert git_run(clone, "status", "--porcelain") == ""

    run_spec_kit_scripts(clone, env)

    # In the converted clone the record still matches: nothing is reported as changed.
    again = run_sdd_init(clone, env, "init")
    assert again.returncode == 0, again.stderr
    assert "is already initialized. Nothing changed." in again.stdout


@pytest.mark.parametrize(
    "own_files",
    [
        # Without files of the maintainer, every agent directory is emptied and has to go.
        {},
        # The maintainer's own agy skill keeps .agents/skills/ and has to survive.
        {".agents/skills/mine/SKILL.md": b"---\nname: mine\n---\nmine\n"},
    ],
    ids=["no-own-files", "own-agy-skill"],
)
def test_remove_right_after_init_restores_the_project(project, env, own_files):
    (project / "README.md").write_bytes(b"# demo\n")
    for path, content in own_files.items():
        (project / path).parent.mkdir(parents=True)
        (project / path).write_bytes(content)
    git(project, env, "add", "-A")
    git(project, env, "commit", "--quiet", "-m", "first")
    before = snap(project, with_mtime=True)
    before_status = status(project)
    before_index = git_run(project, "ls-files", "-s")

    done = run_sdd_init(project, env, "init")
    assert done.returncode == 0, done.stderr
    record = json.loads((project / RECORD).read_bytes().decode("utf-8"))
    recorded = sorted(e["path"] for e in record["entries"])
    # Both agents really were brought in, so removing has something to take back for each.
    skills = skill_names(project, ".claude")
    assert skills
    assert skill_names(project, ".agents") == skills
    of_both = {f"{folder}/skills/{name}/SKILL.md" for folder in (".claude", ".agents") for name in skills}
    of_both |= {CLAUDE_MANIFEST, AGY_MANIFEST}
    assert of_both <= set(recorded)
    assert not set(own_files) & set(recorded)

    removed = run_sdd_init(project, env, "remove")

    assert removed.returncode == 0, removed.stderr
    out = removed.stdout.splitlines()
    deleted = [l.split()[1] for l in out if l.startswith("deleted ")]
    assert sorted(deleted) == recorded
    assert out[-1] == f"Spec Kit removed: {len(deleted)} deleted, 0 kept because they were modified."
    # Every file and directory, with content and mtime: nothing is left over and nothing is gone.
    assert snap(project, with_mtime=True) == before
    assert status(project) == before_status
    assert git_run(project, "ls-files", "-s") == before_index
    for folder in (".specify", ".claude"):
        assert not (project / folder).exists(), folder
    assert (project / ".agents").exists() == bool(own_files)

