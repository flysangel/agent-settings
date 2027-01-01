"""Integration tests: sdd-update with the real PyPI and two real versions of the official tool.

Everything here needs the network. A network failure is a test failure, not a
skip; offline, run `pytest -m "not network"`. All work happens under tmp_path;
neither this repository's .specify/ nor the real ~/.claude is touched.

The starting point is Spec Kit 1.2.6, brought in through sdd-init's own entry
point with only the version lookup replaced (research.md R5). Between 1.2.6 and
the current release files were added, removed and changed. If PyPI ever pulls
1.2.6, these tests fail and the starting version has to be changed.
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
    GIT_IDENTITY,
    git_run,
    init_with_version,
    make_claude_only,
    real_run_env,
    run_sdd_init,
    run_sdd_update,
    run_spec_kit_scripts,
    snapshot,
)

pytestmark = pytest.mark.network

START = "1.2.6"
RECORD = ".specify/sdd-init.json"
PROTECTED = ".specify/memory/"
# The official tool writes the time it ran into a few files (manifests, the workflow registry).
TIMESTAMP = re.compile(rb"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:?\d{2})?")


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


def spec_kit_files(root: Path) -> dict[str, bytes]:
    """Every file under .specify/, .claude/ and .agents/, by path, except the record and the comparison copies."""
    result = {}
    for top in (".specify", ".claude", ".agents"):
        for path in sorted((root / top).rglob("*")):
            rel = path.relative_to(root).as_posix()
            if path.is_file() and rel != RECORD and not rel.startswith(".specify/sdd-update/"):
                result[rel] = path.read_bytes()
    return result


def without_timestamps(data: bytes) -> bytes:
    return TIMESTAMP.sub(b"<time>", data)


def status(root: Path) -> str:
    return git_run(root, "status", "--porcelain", "--untracked-files=all")


def ls_files(root: Path) -> dict[str, str]:
    return {row.split("\t")[1]: row.split(" ")[0] for row in git_run(root, "ls-files", "-s").splitlines()}


@pytest.fixture
def env(tmp_path, monkeypatch):
    home = tmp_path / "fake-home"
    home.mkdir()
    result = real_run_env(home)
    # The in-process sdd-init run below starts the official tool with this process's environment.
    for key in ("HOME", "USERPROFILE", "UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR"):
        monkeypatch.setenv(key, result[key])
    return result


def git(root: Path, env: dict, *args: str) -> str:
    done = subprocess.run(["git", *GIT_IDENTITY, *args], cwd=root, env=env, check=True, capture_output=True)
    return done.stdout.decode("utf-8")


@pytest.fixture
def old_project(tmp_path, env, sdd_init, capsys):
    """A git repository with Spec Kit 1.2.6 brought in by sdd-init and committed."""
    root = tmp_path / "project"
    root.mkdir()
    git(root, env, "init", "--quiet")
    assert init_with_version(sdd_init, root, START, sdd_init.run_official_tool) == 0, capsys.readouterr()
    capsys.readouterr()
    record = json.loads((root / RECORD).read_bytes())
    assert record["speckit_version"] == START
    git(root, env, "add", "-A")
    git(root, env, "commit", "--quiet", "-m", f"spec kit {START}")
    return root


def protected(root: Path) -> dict:
    return {k: v for k, v in snap(root).items() if k.startswith(PROTECTED)}


def skill_names(root: Path, agent_dir: str) -> set[str]:
    return {p.name for p in (root / agent_dir / "skills").glob("speckit-*")}


def change_counts(out: list[str]) -> dict[str, int]:
    return {action: len([l for l in out if l.startswith(action + " ")]) for action in ("updated", "created", "removed", "kept")}


def claude_only_copy(source: Path, dest: Path, env: dict) -> Path:
    """A committed copy of source as an older sdd-init left it: Spec Kit for Claude only."""
    shutil.copytree(source, dest, symlinks=True)
    make_claude_only(dest)
    assert not (dest / ".agents").exists()
    git(dest, env, "add", "-A")
    git(dest, env, "commit", "--quiet", "-m", "claude only")
    return dest


def assert_same_as_direct_import(root: Path, direct: Path, memory_before: dict, sdd_init) -> None:
    """root has the same files for both agents as the project brought in with the latest release directly."""
    mine, theirs = spec_kit_files(root), spec_kit_files(direct)
    assert AGY_MANIFEST in theirs and any(p.startswith(".agents/skills/speckit-") for p in theirs)
    assert sorted(mine) == sorted(theirs)
    for path in mine:
        if not path.startswith(PROTECTED):
            assert without_timestamps(mine[path]) == without_timestamps(theirs[path]), path
    assert protected(root) == memory_before
    assert skill_names(root, ".claude") == skill_names(root, ".agents") != set()

    record = json.loads((root / RECORD).read_bytes())
    assert record["status"] == "complete"
    assert record["init_options"] == {"integrations": ["claude", "agy"], "script": "sh"}
    # Every recorded hash matches the file.
    for entry in record["entries"]:
        assert sdd_init.content_hash((root / entry["path"]).read_bytes()) == entry["sha256"], entry["path"]


def assert_nothing_left_to_do(root: Path, env: dict, latest: str, attempts: int = 1) -> None:
    git(root, env, "add", "-A")
    git(root, env, "commit", "--quiet", "-m", "update")
    for attempt in range(attempts):
        before, before_status = snap(root, with_mtime=True), status(root)
        again = run_sdd_update(root, env)
        assert again.returncode == 0, again.stderr
        assert again.stdout.splitlines() == [
            f"Spec Kit {latest} is already the latest stable release. Nothing changed."
        ], attempt
        assert snap(root, with_mtime=True) == before
        assert status(root) == before_status == ""


def test_update_from_an_older_release_to_the_latest(old_project, env, tmp_path, sdd_init):
    """Also covers adding agy to Claude-only projects, sharing the one direct import.

    The older project is updated twice (set up for both agents, and for Claude only), and a
    Claude-only project already on the latest release is made from the direct import.
    """
    root = old_project
    latest = latest_stable_on_pypi()
    assert latest != START
    old_claude_only = claude_only_copy(root, tmp_path / "old-claude-only", env)
    memory_before = protected(root)

    started = time.monotonic()
    done = run_sdd_update(root, env)
    elapsed = time.monotonic() - started

    assert done.returncode == 0, done.stderr
    assert elapsed < 120, f"the update took {elapsed:.0f} seconds"
    out = done.stdout.splitlines()
    assert "\\" not in done.stdout
    counts = change_counts(out)
    assert not [l for l in out if l.startswith("Agy:")]
    assert counts["kept"] == 0
    assert counts["updated"] > 0
    expected_summary = (
        f"Spec Kit updated from {START} to {latest}: {counts['updated']} updated, "
        f"{counts['created']} created, {counts['removed']} removed, 0 kept."
    )
    assert expected_summary in out
    record = json.loads((root / RECORD).read_bytes())
    assert record["speckit_version"] == latest

    # The same files as a project brought in with the latest release directly.
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    git(fresh, env, "init", "--quiet")  # outside a repository sdd-init would commit, which needs an identity
    direct = run_sdd_init(fresh, env, "init")
    assert direct.returncode == 0, direct.stderr
    assert_same_as_direct_import(root, fresh, memory_before, sdd_init)
    # Copied before fresh is committed or touched by anything else.
    latest_claude_only = claude_only_copy(fresh, tmp_path / "latest-claude-only", env)
    assert_nothing_left_to_do(root, env, latest, attempts=5)
    run_spec_kit_scripts(root, env)

    # Claude only, older release: updated to the latest and agy added.
    memory_before = protected(old_claude_only)
    done = run_sdd_update(old_claude_only, env)
    assert done.returncode == 0, done.stderr
    out = done.stdout.splitlines()
    counts = change_counts(out)
    assert counts["kept"] == 0
    summary = (
        f"Spec Kit updated from {START} to {latest}: {counts['updated']} updated, "
        f"{counts['created']} created, {counts['removed']} removed, 0 kept."
    )
    assert summary in out
    assert out[out.index(summary) + 1] == f"Agy: added, so both Claude and agy now use Spec Kit {latest}."
    assert json.loads((old_claude_only / RECORD).read_bytes())["speckit_version"] == latest
    assert_same_as_direct_import(old_claude_only, fresh, memory_before, sdd_init)
    assert_nothing_left_to_do(old_claude_only, env, latest)

    # Claude only, already on the latest release: only agy is added.
    memory_before = protected(latest_claude_only)
    done = run_sdd_update(latest_claude_only, env)
    assert done.returncode == 0, done.stderr
    out = done.stdout.splitlines()
    counts = change_counts(out)
    assert counts["created"] > 0 and counts["removed"] == counts["kept"] == 0
    assert (
        f"Spec Kit {latest} now supports both Claude and agy: {counts['updated']} updated, "
        f"{counts['created']} created, 0 removed, 0 kept."
    ) in out
    assert not [l for l in out if l.startswith("Agy:")]
    assert_same_as_direct_import(latest_claude_only, fresh, memory_before, sdd_init)
    assert_nothing_left_to_do(latest_claude_only, env, latest)


def test_update_keeps_changes_and_the_result_runs_in_a_clone_made_with_autocrlf(old_project, env, tmp_path):
    root = old_project
    gone = ".specify/scripts/bash/setup-plan.sh"
    changed = ".specify/templates/plan-template.md"
    (root / gone).unlink()
    git(root, env, "add", "-A")
    git(root, env, "commit", "--quiet", "-m", "remove a script")
    original = (root / changed).read_bytes()
    (root / changed).write_bytes(original + b"\n<!-- my change -->\n")
    git(root, env, "add", "-A")
    git(root, env, "commit", "--quiet", "-m", "change a template")
    constitution = (root / ".specify/memory/constitution.md").read_bytes()

    done = run_sdd_update(root, env)

    assert done.returncode == 0, done.stderr
    out = done.stdout.splitlines()
    copy = f".specify/sdd-update/{changed}.new"
    assert f"kept      {changed} (modified; new version: {copy})" in out
    assert f"created   {gone}" in out
    assert f"staged    {gone} (executable bit recorded in the git index)" in out
    assert out[-1].startswith("Next: ")
    assert (root / changed).read_bytes() == original + b"\n<!-- my change -->\n"
    assert (root / copy).is_file()
    assert (root / ".specify/memory/constitution.md").read_bytes() == constitution
    git(root, env, "add", "-A")
    git(root, env, "commit", "--quiet", "-m", "update")

    clone = tmp_path / "clone"
    git(tmp_path, env, "clone", "--quiet", "-c", "core.autocrlf=true", str(root), str(clone))

    scripts = sorted((clone / ".specify" / "scripts" / "bash").glob("*.sh"))
    names = {p.name for p in scripts}
    assert {"common.sh", "create-new-feature.sh", "setup-plan.sh"} <= names
    index = ls_files(clone)
    for script in scripts:
        assert b"\r" not in script.read_bytes(), script.name
        assert index[script.relative_to(clone).as_posix()] == "100755", script.name
    for path, mode in index.items():
        if path.startswith(".specify/scripts/") and not path.endswith(".sh"):
            assert mode == "100644", path
    assert b"\r\n" in (clone / ".specify" / "templates" / "spec-template.md").read_bytes()
    assert git_run(clone, "status", "--porcelain") == ""

    run_spec_kit_scripts(clone, env)
    assert (clone / "specs" / "001-demo" / "plan.md").is_file()
    assert os.path.isdir(clone / "specs" / "001-demo")
