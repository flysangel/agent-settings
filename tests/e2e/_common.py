"""Helpers shared by the bootstrap-script tests."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from conftest import make_fake_agy, path_without_agy

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

HOME_FILES = {
    "CLAUDE.md": "# Global preferences\n",
    "skills/sdd-init/SKILL.md": "---\nname: sdd-init\n---\ninit\n",
}


def git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
    )


def make_source_repo(root: Path) -> Path:
    """A git repository holding the real tools/ and agy/, and a small claude/."""
    repo = root / "source"
    for name in ("tools", "agy"):
        shutil.copytree(REPO_ROOT / name, repo / name, ignore=shutil.ignore_patterns("__pycache__"))
    # Same line-ending rules as the real repository, so a Windows clone keeps LF.
    shutil.copy(REPO_ROOT / ".gitattributes", repo / ".gitattributes")
    for rel, content in HOME_FILES.items():
        path = repo / "claude" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
    git(repo, "init", "--quiet")
    git(repo, "add", "-A")
    git(repo, "commit", "--quiet", "-m", "init")
    return repo


def commit_change(repo: Path, rel: str, content: str) -> None:
    """Commit new content for a file of claude/."""
    (repo / "claude" / rel).write_bytes(content.encode("utf-8"))
    git(repo, "add", "-A")
    git(repo, "commit", "--quiet", "-m", "change")


def use_old_names(home: Path) -> None:
    """Give an installed home the folder names used before the project was renamed (spec 016)."""
    (home / ".agent-settings").rename(home / ".claude-settings")
    (home / ".claude" / ".agent-settings").rename(home / ".claude" / ".claude-settings")


def base_env(home: Path, repo: Path | None, agy: bool = False) -> dict[str, str]:
    """The environment for a setup script. agy is not installed unless asked for, whatever this machine has."""
    env = dict(os.environ)
    env["PATH"] = path_without_agy(home.parent / "shims")
    if agy:
        env["PATH"] = os.pathsep.join([str(make_fake_agy(home.parent / "agy-bin")), env["PATH"]])
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    # Keep uv's cache outside the temporary home so runs stay fast.
    cache = subprocess.run(["uv", "cache", "dir"], capture_output=True, text=True, check=True).stdout.strip()
    env["UV_CACHE_DIR"] = cache
    env.pop("AGENT_SETTINGS_REPO", None)
    if repo is not None:
        env["AGENT_SETTINGS_REPO"] = str(repo)
    return env
