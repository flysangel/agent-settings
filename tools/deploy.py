# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Deploy claude/ into ~/.claude, the agy plugin into ~/.gemini/config and the Orca bot into its folder.

The agy part needs agy to be installed. The plugin is agy/plugins/ plus the shared preferences
(claude/CLAUDE.md) as its rules file and the skills (claude/skills/), whose SKILL.md files are adapted to agy.

The bot part needs a bot named "Project Supervisor" in Orca: orca/project-supervisor/ goes into the folder
~/.orca/bots/<folder>/ whose bot.json has that name. The bot's memory and Orca's own files are never touched,
and removal goes by the install record in the folder, not by the name.

All parts are planned before anything is written, so a conflict or an unusable source in one of them
leaves every part untouched.

Usage:
    uv run tools/deploy.py                   install or update
    uv run tools/deploy.py --replace         install or update, replacing conflicting files (backed up first)
    uv run tools/deploy.py remove            remove what this tool installed and restore backups
    uv run tools/deploy.py remove --replace  remove, setting aside files modified since install

Exit codes: 0 success, 1 failure, 2 conflicts (nothing written), 3 missing prerequisites.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_CONFLICT = 2
EXIT_MISSING = 3

SCHEMA = 1
STATE_DIR = ".agent-settings"  # the install record, in the target
CLONE_DIR = ".agent-settings"  # the local clone, next to the target
TMP_SUFFIX = ".agent-settings-tmp"
DEFAULT_ORIGIN = "https://github.com/flysangel/agent-settings.git"

# The names used before the project was renamed; only needed to find and migrate old installs.
OLD_STATE_DIR = ".claude-settings"
OLD_CLONE_DIR = ".claude-settings"
OLD_TMP_SUFFIX = ".claude-settings-tmp"
OLD_DEFAULT_ORIGIN = "https://github.com/flysangel/claude-settings.git"

AGY_RULES = "plugins/agent-settings/rules/AGENTS.md"  # in agy's target; the content is claude/CLAUDE.md
AGY_PLUGIN = "plugins/agent-settings"  # in agy's target
AGY_SKIPPED = "agy (no agy command on PATH; install agy, then run this again)"

ORCA_BOT = "Project Supervisor"  # the name of the bot in Orca; its folder name is chosen by Orca
ORCA_SOURCE = "project-supervisor"  # in orca/
ORCA_MISSING = f'orca (Orca not found; install Orca and create the bot "{ORCA_BOT}", then run this again)'
ORCA_NO_BOT = f'orca (no bot named "{ORCA_BOT}"; create it in Orca, then run this again)'
# What the bot or Orca writes in the bot's folder, in lower case. A trailing slash is a whole folder.
ORCA_UNMANAGED = (
    "memory.md",
    "memory/",
    "agents.md",
    "claude.md",
    "bot.json",
    ".agents/",
    ".claude/",
    f"{STATE_DIR}/",
    "skills/sdd-watch/state.json",
    "skills/sdd-watch/records/",
)

# What looks like a secret: a copy of the list in claude/skills/sdd-grill/scripts/sdd_grill.py (a test compares
# them), so that this tool does not depend on the files it deploys.
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"(?<![A-Za-z0-9])ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"(?<![A-Za-z0-9])xox[abpr]-[A-Za-z0-9-]{10,}"),
    re.compile(r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}"),
    re.compile(r"(?<![A-Za-z0-9+.-])[0-9+.-]*[A-Za-z][A-Za-z0-9+.-]*://[^\s/:@]+:[^\s/@]+@"),
    re.compile(r"(?i)(?<![A-Za-z])(password|secret|token|api[_-]?key)\s*[=:]\s*\S"),
]
KEY_BEGIN = SECRET_PATTERNS[0]
KEY_END = re.compile(r"-----END [A-Z0-9 ]*PRIVATE KEY-----")
HIDDEN = "<hidden: looks like a secret>"
NO_NEWLINE = "\n\\ No newline at end of file"
# Would change what the console shows instead of being shown. Tabs are fine.
CONTROL = re.compile(r"[\x00-\x08\x0a-\x1f\x7f-\x9f\ufeff]")

IGNORED_NAMES = {".gitkeep", "__pycache__"}  # files or folders, at any depth

USAGE = "usage: deploy.py [--replace] | remove [--replace]"


class DeployError(Exception):
    """A failure that should be reported to the user with exit code 1."""


# ---------------------------------------------------------------- helpers


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def emit(action: str, text: str) -> None:
    print(f"{action:<9} {text}")


def scan_source(source: Path) -> dict[str, bytes]:
    """Return every deployable file under source, keyed by POSIX relative path."""
    if not source.is_dir():
        raise DeployError(f"deploy source not found: {source}")
    files: dict[str, bytes] = {}
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        if path.is_file() and IGNORED_NAMES.isdisjoint(rel.parts):
            files[rel.as_posix()] = path.read_bytes()
    return files


def agy_skill(rel: str, data: bytes, folder: str) -> bytes:
    """A SKILL.md as agy needs it. rel names the source file; folder is where the skill is installed.

    agy hides a skill that only the maintainer may start, and does not expand ${CLAUDE_SKILL_DIR}.
    Nothing else changes, line endings included.
    """
    try:
        lines = data.decode("utf-8").split("\n")
    except UnicodeDecodeError as error:
        raise DeployError(f"not UTF-8: claude/{rel}") from error
    fences = [number for number, line in enumerate(lines) if line.removesuffix("\r") == "---"]
    if len(fences) < 2 or fences[0] != 0:
        raise DeployError(f"no frontmatter between two --- lines: claude/{rel}")
    end = fences[1]
    head = [line for line in lines[:end] if line.removesuffix("\r") != "disable-model-invocation: true"]
    text = "\n".join(head + lines[end:])
    if "${CLAUDE_SKILL_DIR}" in text:
        if any(char in folder for char in '"$`'):
            raise DeployError(
                f"claude/{rel} needs the install path, which cannot be used in a command "
                f'because it contains ", $ or a backtick: {folder}'
            )
        text = text.replace("${CLAUDE_SKILL_DIR}", folder)
    if "${CLAUDE_" in text:
        raise DeployError(f"agy cannot expand a ${{CLAUDE_...}} variable left in claude/{rel}")
    return text.encode("utf-8")


def agy_source(source: Path, shared: dict[str, bytes], target: Path) -> dict[str, bytes]:
    """The files of the agy part, keyed by their path in agy's target. source is the claude/ folder."""
    files = {f"plugins/{rel}": data for rel, data in scan_source(source.parent / "agy" / "plugins").items()}
    if AGY_RULES in files:
        raise DeployError(f"two sources for one file: agy/{AGY_RULES} and claude/CLAUDE.md")
    if "CLAUDE.md" not in shared:
        raise DeployError("the shared preferences are missing: claude/CLAUDE.md")
    files[AGY_RULES] = shared["CLAUDE.md"]
    for rel, data in shared.items():
        parts = rel.split("/")
        if parts[0] != "skills":
            continue
        dest = f"{AGY_PLUGIN}/{rel}"
        if dest in files:
            raise DeployError(f"two sources for one file: agy/{dest} and claude/{rel}")
        if len(parts) == 3 and parts[2] == "SKILL.md":
            folder = target.absolute().joinpath(*dest.split("/")[:-1]).as_posix()
            data = agy_skill(rel, data, folder)
        files[dest] = data
    return files


def orca_source(source: Path) -> dict[str, bytes]:
    """The files of the bot part, keyed by their path in the bot's folder. source is the claude/ folder."""
    files = scan_source(source.parent / "orca" / ORCA_SOURCE)
    for rel in files:
        # A folder also matches as a file: either would take the place of what the bot or Orca keeps there.
        if f"{rel.lower()}/".startswith(tuple(f"{path.rstrip('/')}/" for path in ORCA_UNMANAGED)):
            raise DeployError(f"this file belongs to the bot or to Orca: orca/{ORCA_SOURCE}/{rel}")
    return files


def write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + TMP_SUFFIX)
    tmp.write_bytes(data)
    os.replace(tmp, path)


def git_output(cwd: Path, *args: str) -> str:
    """The output of a git command, or an empty string when it fails."""
    try:
        result = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


# --------------------------------------------------------------- manifest


class Manifest:
    """What this tool installed. Holds relative paths and hashes only."""

    def __init__(self) -> None:
        self.exists = False
        self.status = "complete"
        self.repo_commit = ""
        # path -> {"sha256": str, "backup": bool, "previous": str | None}
        self.entries: dict[str, dict] = {}
        self.created_dirs: list[str] = []

    @classmethod
    def load(cls, path: Path) -> "Manifest":
        manifest = cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            entries = {}
            for item in raw["entries"]:
                entries[str(item["path"])] = {
                    "sha256": str(item["sha256"]),
                    "backup": bool(item.get("backup", False)),
                    "previous": item.get("previous"),
                }
            manifest.status = str(raw.get("status", "complete"))
            manifest.repo_commit = str(raw.get("repo_commit", ""))
            manifest.created_dirs = [str(d) for d in raw.get("created_dirs", [])]
            manifest.entries = entries
            manifest.exists = True
        except (OSError, ValueError, KeyError, TypeError):
            # Missing or unreadable: we cannot prove ownership of anything.
            return cls()
        return manifest

    def to_json(self) -> str:
        entries = []
        for path in sorted(self.entries):
            entry = self.entries[path]
            item = {"path": path, "sha256": entry["sha256"], "backup": entry["backup"]}
            if entry.get("previous"):
                item["previous"] = entry["previous"]
            entries.append(item)
        data = {
            "schema": SCHEMA,
            "status": self.status,
            "repo_commit": self.repo_commit,
            "entries": entries,
            "created_dirs": sorted(set(self.created_dirs)),
        }
        return json.dumps(data, indent=2) + "\n"

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(path, self.to_json().encode("utf-8"))

    def owns(self, path: str, current_hash: str) -> bool:
        """True when the file on disk is exactly what this tool last put there."""
        entry = self.entries.get(path)
        if entry is None:
            return False
        return current_hash in (entry["sha256"], entry.get("previous"))


# ------------------------------------------------------------------ paths


class Layout:
    """Where one part (Claude, agy or the bot) is installed, and how its files are shown to the user."""

    def __init__(
        self,
        target: Path,
        state_dir: str = STATE_DIR,
        prefix: str = "",
        name: str = "~/.claude",
        project: str = "",
    ) -> None:
        self.target = target
        self.prefix = prefix
        # Where the files are in this repo. Only set for the bot, which changes its own rules: there a
        # deleted file is a conflict too, and conflicts are shown with their differences.
        self.project = project
        self.name = name  # the target folder as shown to the user
        self.state = target / state_dir
        self.manifest = self.state / "manifest.json"
        self.backups = self.state / "backups"
        self.discarded = self.state / "discarded"

    def file(self, rel: str) -> Path:
        return self.target.joinpath(*rel.split("/"))

    def backup(self, rel: str) -> Path:
        return self.backups.joinpath(*rel.split("/"))

    def rel(self, path: Path) -> str:
        return path.relative_to(self.target).as_posix()

    def show(self, item: str | Path) -> str:
        return self.prefix + (item if isinstance(item, str) else self.rel(item))


def agy_layout(claude_target: Path) -> Layout:
    name = "~/.gemini/config"
    return Layout(claude_target.parent / ".gemini" / "config", prefix=f"{name}/", name=name)


def bots_dir(claude_target: Path) -> Path:
    return claude_target.parent / ".orca" / "bots"


def bot_layout(folder: Path) -> Layout:
    name = f"~/.orca/bots/{folder.name}"
    return Layout(folder, prefix=f"{name}/", name=name, project=f"orca/{ORCA_SOURCE}")


def find_bots(claude_target: Path) -> list[Layout]:
    """The folders of the bots named ORCA_BOT. A folder without a usable bot.json does not count."""
    found = []
    for path in sorted(bots_dir(claude_target).glob("*/bot.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("name") == ORCA_BOT:
            found.append(bot_layout(path.parent))
    return found


def recorded_bots(claude_target: Path) -> list[Layout]:
    """Every bot folder with an install record, whatever the bot is called now."""
    records = bots_dir(claude_target).glob(f"*/{STATE_DIR}/manifest.json")
    return [bot_layout(path.parent.parent) for path in sorted(records)]


def missing_dirs(layout: Layout, rels: list[str]) -> list[str]:
    """Directories (relative, '.' for the target itself) that must be created."""
    needed: set[str] = set()
    for rel in rels:
        parent = layout.file(rel).parent
        while True:
            if parent.exists():
                break
            needed.add("." if parent == layout.target else layout.rel(parent))
            if parent == layout.target:
                break
            parent = parent.parent
    return sorted(needed)


def prune_dirs(layout: Layout, created_dirs: list[str]) -> list[str]:
    """Remove created directories that are now empty. Returns the ones still present."""
    remaining = []
    for rel in sorted(set(created_dirs), key=lambda d: (-d.count("/"), d)):
        if rel == ".":
            remaining.append(rel)
            continue
        path = layout.file(rel)
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()
        elif path.exists():
            remaining.append(rel)
    return remaining


def already_restored(layout: Layout, entry: dict, rel: str) -> bool:
    """The original is on disk: an interrupted run put it back, or stopped before backing it up."""
    return bool(entry.get("backup")) and not layout.backup(rel).exists()


def replaceable(layout: Layout, manifest: Manifest, rel: str, current: str) -> bool:
    """True when the file on disk can be overwritten or deleted without losing anything.

    Either this tool put it there, or an interrupted run stopped after backing it up and before replacing it.
    An original that is back in place has no other copy, even when its content is also what was installed.
    """
    if already_restored(layout, manifest.entries.get(rel, {}), rel):
        return False
    if manifest.owns(rel, current):
        return True
    backup = layout.backup(rel)
    return (
        manifest.status == "applying"
        and bool(manifest.entries.get(rel, {}).get("backup"))
        and backup.is_file()
        and sha256_file(backup) == current
    )


def back_up(path: Path, backup: Path) -> None:
    """Copy an original. An interrupted copy never looks like a finished backup."""
    backup.parent.mkdir(parents=True, exist_ok=True)
    tmp = backup.with_name(backup.name + TMP_SUFFIX)
    shutil.copy2(path, tmp)
    os.replace(tmp, backup)


def set_aside(layout: Layout, rel: str, stamp: str) -> None:
    """Move a user-modified file out of the way so nothing is lost."""
    dest = layout.discarded.joinpath(stamp, *rel.split("/"))
    dest.parent.mkdir(parents=True, exist_ok=True)
    os.replace(layout.file(rel), dest)
    emit("discarded", f"{layout.show(rel)} -> {layout.show(dest)}")


def restore_backup(layout: Layout, rel: str) -> None:
    backup = layout.backup(rel)
    if backup.exists():
        dest = layout.file(rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.replace(backup, dest)
        emit("restored", layout.show(rel))


def diff_lines(text: str) -> list[str]:
    """The lines of a file without their line feeds. A missing one at the end is part of the last line."""
    lines = text.split("\n")
    if lines[-1]:
        lines[-1] += NO_NEWLINE
    else:
        lines.pop()
    return lines


def bare(line: str) -> str:
    """The text of a line, the same whether or not it ends the file and whatever its line ending is."""
    return line.removesuffix(NO_NEWLINE).strip()


def secret_lines(lines: list[str]) -> set[str]:
    """The text of the lines that must not be shown; of a private key, every line from its BEGIN to its END."""
    hidden = set()
    in_key = False
    for line in lines:
        in_key = in_key or KEY_BEGIN.search(line) is not None
        text = bare(line)
        if text and (in_key or any(pattern.search(line) for pattern in SECRET_PATTERNS)):
            hidden.add(text)
        if KEY_END.search(line):
            in_key = False
    return hidden


def describe_difference(wanted: bytes, current: bytes) -> list[str]:
    """A unified diff from the project's version to the installed one, without its two header lines."""
    try:
        old, new = (diff_lines(data.decode("utf-8")) for data in (wanted, current))
    except UnicodeDecodeError:
        return ["(binary files differ)"]
    hidden = secret_lines(old) | secret_lines(new)
    shown = []
    for line in list(difflib.unified_diff(old, new, lineterm=""))[2:]:
        if line[0] != "@" and bare(line[1:]) in hidden:
            shown.append(line[0] + HIDDEN)
            continue
        text = line.removesuffix(NO_NEWLINE)
        shown.append(CONTROL.sub(lambda match: ascii(match.group())[1:-1], text))
        if text != line:
            shown.append(NO_NEWLINE.lstrip("\n"))
    return shown


def report_conflicts(conflicts: list[tuple[str, str]], differences: Collection[str] = ()) -> int:
    for rel, reason in conflicts:
        emit("conflict", f"{rel} ({reason})")
    for line in differences:
        print(line)
    count = len(conflicts)
    noun = "conflict" if count == 1 else "conflicts"
    print(
        f"{count} {noun}. Nothing was written. "
        "Re-run with --replace to overwrite (originals are backed up)."
    )
    return EXIT_CONFLICT


def report_same_name(bots: list[Layout]) -> int:
    names = [bot.name for bot in bots]
    both = "both" if len(names) == 2 else "all"
    emit("conflict", f'{", ".join(names[:-1])} and {names[-1]} are {both} named "{ORCA_BOT}"')
    print("Nothing was written. Keep only one bot with this name, then run this again.")
    return EXIT_CONFLICT


FOREIGN = "not installed by this tool"
MODIFIED = "modified since install"
REASONS = {
    "conflict-foreign": FOREIGN,
    "conflict-modified": MODIFIED,
    "conflict-deleted": "deleted since install",
}


# -------------------------------------------------------------- migration


class Move:
    """A folder that had another name before the project was renamed."""

    def __init__(self, parent: Path, shown_parent: str, old: str, new: str, marker: str = "") -> None:
        self.old = parent / old
        self.new = parent / new
        self.shown_old = f"{shown_parent}/{old}"
        self.shown_new = f"{shown_parent}/{new}"
        # Without the marker the folder was not made by this tool and is left alone.
        self.pending = self.old.is_dir() and (self.old / marker).exists()

    @property
    def conflict(self) -> bool:
        return self.pending and os.path.lexists(self.new)

    def run(self) -> None:
        try:
            os.rename(self.old, self.new)
        except OSError as error:
            reason = error.strerror or type(error).__name__
            raise DeployError(
                f"could not move {self.shown_old} to {self.shown_new}: {reason}. "
                "Leave that folder, close programs using it, then run this again."
            ) from error
        emit("migrated", f"{self.shown_old} -> {self.shown_new}")


def find_moves(target: Path) -> tuple[Move, Move]:
    """The clone and the install record, in the order they are migrated."""
    return (
        Move(target.parent, "~", OLD_CLONE_DIR, CLONE_DIR, marker=".git"),
        Move(target, "~/.claude", OLD_STATE_DIR, STATE_DIR),
    )


def report_both_names(moves: list[Move]) -> int:
    for move in moves:
        emit("conflict", f"{move.shown_old} and {move.shown_new} both exist")
    print("Nothing was written. Keep only one of each pair, then run this again.")
    return EXIT_CONFLICT


def migrate(layout: Layout, manifest: Manifest, clone: Move, record: Move) -> bool:
    """Give an old install the new names. Each step is one rename, so an interrupted run can continue.

    The clone goes first: it is the one that can fail (Windows refuses while a program is in that
    folder), and nothing in the target has changed yet at that point.
    """
    if clone.pending:
        read_origin = ("config", "--get", "remote.origin.url")
        if git_output(clone.old, *read_origin) == OLD_DEFAULT_ORIGIN:
            git_output(clone.old, "remote", "set-url", "origin", DEFAULT_ORIGIN)
            if git_output(clone.old, *read_origin) != DEFAULT_ORIGIN:
                raise DeployError(f"could not change the origin of {clone.shown_old}")
        clone.run()
    if record.pending:
        # An interrupted write left these behind; no later run would recognise the old suffix.
        for path in (layout.manifest, *map(layout.file, manifest.entries)):
            leftover = path.with_name(path.name + OLD_TMP_SUFFIX)
            if leftover.is_file():
                leftover.unlink()
        record.run()
    return clone.pending or record.pending


# ---------------------------------------------------------------- install


def check_folders(layout: Layout, rel: str, source: Collection[str], manifest: Manifest) -> None:
    """Stop when a file is where a folder is needed, unless this run deletes that file first.

    The search goes up to the first folder that exists, which may be above the target.
    """
    parent = layout.file(rel).parent
    while not parent.is_dir():
        if os.path.lexists(parent):
            if layout.target in parent.parents:
                blocker = layout.rel(parent)
                if blocker not in manifest.entries or blocker in source:
                    raise DeployError(f"a file is in the way of a folder: {layout.show(blocker)}")
            else:
                shown = PurePosixPath(layout.name)
                for _ in range(len(layout.target.parts) - len(parent.parts)):
                    shown = shown.parent
                raise DeployError(f"a file is in the way of a folder: {shown}")
        parent = parent.parent


def check_record(layout: Layout, source: dict[str, bytes], manifest: Manifest, foreign: list[str]) -> None:
    """Stop when something is in the way of the install record or of a backup this run may write."""
    backups = [layout.backup(rel) for rel in foreign]
    for path in (layout.manifest, *backups):
        if path.is_dir():
            raise DeployError(f"a directory is in the way of a file: {layout.show(path)}")
    # The names below backups/ and discarded/ only stand for any file in those folders.
    for path in (layout.manifest, layout.backups / "file", layout.discarded / "file", *backups):
        check_folders(layout, layout.rel(path), source, manifest)


def check_originals(layout: Layout, source: Collection[str], manifest: Manifest, plan: dict[str, str]) -> None:
    """Stop when an original of a file the project dropped cannot be in its place next to the project's files."""
    originals = {
        rel
        for rel, action in plan.items()
        if rel not in source
        and (layout.backup(rel).is_file() or (action == "forget" and layout.file(rel).is_file()))
    }
    staying = {*source, *originals}
    for rel in sorted(staying):
        for parent in map(str, PurePosixPath(rel).parents):
            if parent in staying and (parent in originals or rel in originals):
                raise DeployError(f"a file is in the way of a folder: {layout.show(parent)}")
    for rel in sorted(originals):
        if layout.file(rel).is_dir():
            raise DeployError(f"a directory is in the way of a file: {layout.show(rel)}")
        check_folders(layout, rel, staying, manifest)


def plan_install(layout: Layout, source: dict[str, bytes], manifest: Manifest) -> dict[str, str]:
    """Classify every path without touching the disk. See data-model.md."""
    plan: dict[str, str] = {}
    for rel, data in source.items():
        path = layout.file(rel)
        if path.is_dir():
            raise DeployError(f"a directory is in the way of a file: {layout.show(rel)}")
        check_folders(layout, rel, source, manifest)
        if not path.exists():
            # While "applying", a missing file is one an interrupted run did not get to.
            deleted = layout.project and rel in manifest.entries and manifest.status == "complete"
            plan[rel] = "conflict-deleted" if deleted else "create"
            continue
        current = sha256_file(path)
        wanted = sha256_bytes(data)
        if current == wanted:
            plan[rel] = "keep" if rel in manifest.entries else "adopt"
        elif replaceable(layout, manifest, rel, current):
            plan[rel] = "update"
        elif rel in manifest.entries and not already_restored(layout, manifest.entries[rel], rel):
            plan[rel] = "conflict-modified"
        else:
            plan[rel] = "conflict-foreign"
    for rel, entry in manifest.entries.items():
        if rel in source:
            continue
        path = layout.file(rel)
        if not path.is_file():
            plan[rel] = "restore" if layout.backup(rel).is_file() else "forget"
        elif replaceable(layout, manifest, rel, sha256_file(path)):
            plan[rel] = "delete"
        elif already_restored(layout, entry, rel):
            plan[rel] = "forget"
        else:
            plan[rel] = "conflict-modified"
    check_originals(layout, source, manifest, plan)
    check_record(layout, source, manifest, [r for r, action in plan.items() if action == "conflict-foreign"])
    return plan


@dataclass
class InstallPart:
    """One part that will be installed, planned but not yet written."""

    layout: Layout
    source: dict[str, bytes]
    manifest: Manifest
    plan: dict[str, str]

    @classmethod
    def prepare(cls, layout: Layout, source: dict[str, bytes]) -> "InstallPart":
        manifest = Manifest.load(layout.manifest)
        return cls(layout, source, manifest, plan_install(layout, source, manifest))

    def conflicts(self) -> list[tuple[str, str]]:
        return [
            (self.layout.show(rel), REASONS[action])
            for rel, action in sorted(self.plan.items())
            if action.startswith("conflict-")
        ]

    def differences(self) -> list[str]:
        """What the bot changed, so the maintainer can decide. Nothing for the other parts."""
        lines: list[str] = []
        if not self.layout.project:
            return lines
        for rel, action in sorted(self.plan.items()):
            if action in ("conflict-foreign", "conflict-modified") and rel in self.source:
                lines.append(f"--- project: {self.layout.project}/{rel}")
                lines.append(f"+++ bot: {self.layout.show(rel)}")
                lines += describe_difference(self.source[rel], self.layout.file(rel).read_bytes())
        return lines


def install(layout: Layout, source_dir: Path, replace: bool, clone: Move, record: Move) -> int:
    bots = find_bots(layout.target)
    if len(bots) > 1:  # no guessing, with --replace either
        return report_same_name(bots)

    shared = scan_source(source_dir)
    claude = InstallPart.prepare(layout, shared)
    parts = [claude]
    has_agy = shutil.which("agy") is not None
    if has_agy:
        agy = agy_layout(layout.target)
        parts.append(InstallPart.prepare(agy, agy_source(source_dir, shared, agy.target)))
    parts += [InstallPart.prepare(bot, orca_source(source_dir)) for bot in bots]

    conflicts = [conflict for part in parts for conflict in part.conflicts()]
    if conflicts and not replace:
        return report_conflicts(conflicts, [line for part in parts for line in part.differences()])

    commit = git_output(source_dir, "rev-parse", "HEAD")  # the source may be in the clone that moves
    migrated = migrate(layout, claude.manifest, clone, record)
    claude.layout = Layout(layout.target)

    results = [apply_install(part, commit) for part in parts]
    if not has_agy:
        emit("skipped", AGY_SKIPPED)
    if not bots:
        emit("skipped", ORCA_NO_BOT if bots_dir(layout.target).parent.is_dir() else ORCA_MISSING)
    changed = [counts for counts in results if counts is not None]
    if not changed:
        print("Migrated. Files are already up to date." if migrated else "Already up to date.")
        return EXIT_OK
    totals = {name: sum(counts[name] for counts in changed) for name in changed[0]}
    summary = ", ".join(f"{count} {name}" for name, count in totals.items() if count)
    print(f"Installed: {summary}." if summary else "Installed.")
    return EXIT_OK


def apply_install(part: InstallPart, commit: str) -> dict[str, int] | None:
    """Write one part. Returns what was done, or None when it was already up to date."""
    layout, source, manifest, plan = part.layout, part.source, part.manifest, part.plan

    # The state we are aiming for.
    final = Manifest()
    final.exists = True
    final.repo_commit = manifest.repo_commit
    for rel, data in source.items():
        if plan[rel] in ("create", "conflict-deleted"):
            # The old record may name an original that was never backed up and is gone. Keeping that would
            # make the file written now look like the original. See already_restored.
            backed_up = layout.backup(rel).is_file()
        else:
            backed_up = bool(manifest.entries.get(rel, {}).get("backup")) or plan[rel] == "conflict-foreign"
        final.entries[rel] = {
            "sha256": sha256_bytes(data),
            "backup": backed_up,
            "previous": None,
        }
    writes = [rel for rel in source if plan[rel] not in ("keep", "adopt")]
    final.created_dirs = sorted(set(manifest.created_dirs) | set(missing_dirs(layout, writes)))

    changing = [rel for rel, action in plan.items() if action not in ("keep", "forget")]
    unchanged = (
        manifest.exists
        and manifest.status == "complete"
        and not changing
        and {r: e["sha256"] for r, e in manifest.entries.items()}
        == {r: e["sha256"] for r, e in final.entries.items()}
    )
    if unchanged or (not manifest.exists and not source):
        return None

    # Journal first: an interrupted run can be finished by running again. The content of a conflict is not
    # recorded as ours: until it is backed up or set aside, the next run must still see a conflict.
    journal = Manifest()
    journal.exists = True
    journal.status = "applying"
    journal.repo_commit = manifest.repo_commit
    journal.created_dirs = final.created_dirs
    for rel, entry in final.entries.items():
        path = layout.file(rel)
        ours = path.is_file() and not plan[rel].startswith("conflict-")
        previous = sha256_file(path) if ours else None
        journal.entries[rel] = {**entry, "previous": previous}
    for rel, action in plan.items():
        if action in ("delete", "restore", "conflict-modified") and rel not in source:
            journal.entries[rel] = dict(manifest.entries[rel])
    journal.save(layout.manifest)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    counts = {"created": 0, "updated": 0, "adopted": 0, "deleted": 0}

    for rel in sorted(plan):
        action = plan[rel]
        path = layout.file(rel)
        if rel in source:
            if action == "keep":
                continue
            if action == "adopt":
                emit("adopted", layout.show(rel))
                counts["adopted"] += 1
                continue
            if action == "conflict-foreign":
                backup = layout.backup(rel)
                if backup.exists() and backup.read_bytes() != path.read_bytes():
                    # The install record was lost. The backup stays the first original.
                    set_aside(layout, rel, stamp)
                else:
                    if not backup.exists():
                        back_up(path, backup)
                    emit("backup", f"{layout.show(rel)} -> {layout.show(backup)}")
            elif action == "conflict-modified":
                set_aside(layout, rel, stamp)
            path.parent.mkdir(parents=True, exist_ok=True)
            write_atomic(path, source[rel])
            if action in ("create", "conflict-deleted"):
                emit("created", layout.show(rel))
                counts["created"] += 1
            else:
                emit("updated", layout.show(rel))
                counts["updated"] += 1
        else:
            if action == "forget":
                continue
            if action == "restore":
                restore_backup(layout, rel)
                continue
            if action == "conflict-modified":
                set_aside(layout, rel, stamp)
            else:
                path.unlink()
            emit("deleted", layout.show(rel))
            counts["deleted"] += 1
            restore_backup(layout, rel)

    final.created_dirs = prune_dirs(layout, final.created_dirs)
    final.repo_commit = commit
    final.save(layout.manifest)

    return counts


# ----------------------------------------------------------------- remove


def check_removal(layout: Layout, manifest: Manifest, plan: dict[str, str]) -> None:
    """Stop when something is in the way of a backup to restore, or of the folders this run cleans up."""
    restored = [rel for rel in manifest.entries if layout.backup(rel).exists()]
    # Files that are still there after the removal; any other installed file is out of the way by then.
    staying = {*restored, *(rel for rel, action in plan.items() if action == "gone")}
    for rel in restored:
        if layout.file(rel).is_dir():
            raise DeployError(f"a directory is in the way of a file: {layout.show(rel)}")
        check_folders(layout, rel, staying, manifest)
    # The names below backups/ and discarded/ only stand for any file in those folders.
    for path in (layout.backups / "file", layout.discarded / "file"):
        check_folders(layout, layout.rel(path), staying, manifest)


@dataclass
class RemovePart:
    """One installed part that will be removed, planned but not yet touched."""

    layout: Layout
    manifest: Manifest
    plan: dict[str, str]

    @classmethod
    def prepare(cls, layout: Layout, manifest: Manifest) -> "RemovePart":
        plan: dict[str, str] = {}
        for rel, entry in manifest.entries.items():
            path = layout.file(rel)
            if not path.is_file():
                plan[rel] = "gone"
            elif replaceable(layout, manifest, rel, sha256_file(path)):
                plan[rel] = "delete"
            elif already_restored(layout, entry, rel):
                plan[rel] = "gone"
            else:
                plan[rel] = "conflict-modified"
        check_removal(layout, manifest, plan)
        return cls(layout, manifest, plan)

    def conflicts(self) -> list[tuple[str, str]]:
        return [
            (self.layout.show(rel), MODIFIED)
            for rel, action in sorted(self.plan.items())
            if action.startswith("conflict-")
        ]


def remove(layout: Layout, replace: bool) -> int:
    # Only the install records decide what is removed: agy may already be uninstalled, a bot renamed.
    parts = []
    for candidate in (layout, agy_layout(layout.target), *recorded_bots(layout.target)):
        manifest = Manifest.load(candidate.manifest)
        if manifest.exists:
            parts.append(RemovePart.prepare(candidate, manifest))
    if not parts:
        print("Nothing to remove.")
        return EXIT_OK

    conflicts = [conflict for part in parts for conflict in part.conflicts()]
    if conflicts and not replace:
        return report_conflicts(conflicts)

    results = [(part.layout, *apply_remove(part)) for part in parts]
    removed = sum(count for _, count, *_ in results)
    print(f"Removed {removed} {'file' if removed == 1 else 'files'}.")
    for part_layout, _, kept_discarded, kept_backups in results:
        if kept_discarded:
            print(f"Modified files were kept in {part_layout.show(part_layout.discarded)}.")
        if kept_backups:
            print(f"Originals that were not restored were kept in {part_layout.show(part_layout.backups)}.")
    return EXIT_OK


def clean_backups(layout: Layout) -> bool:
    """Delete backups/ without the originals still in it. Returns whether there are any."""
    if not layout.backups.exists():
        return False
    files = [path for path in layout.backups.rglob("*") if not path.is_dir()]
    # An interrupted copy is not an original: that one is still in its place.
    kept = [path for path in files if not path.name.endswith(TMP_SUFFIX)]
    if not kept:
        shutil.rmtree(layout.backups)
        return False
    for path in files:
        if path not in kept:
            path.unlink()
    return True


def apply_remove(part: RemovePart) -> tuple[int, bool, bool]:
    """Remove one part. Returns the number of files, and whether modified files and originals were kept."""
    layout, manifest, plan = part.layout, part.manifest, part.plan
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    removed = 0
    for rel in sorted(plan):
        action = plan[rel]
        if action == "conflict-modified":
            set_aside(layout, rel, stamp)
        elif action == "delete":
            layout.file(rel).unlink()
        if action != "gone":
            emit("deleted", layout.show(rel))
            removed += 1
        restore_backup(layout, rel)

    prune_dirs(layout, manifest.created_dirs)
    layout.manifest.unlink(missing_ok=True)
    kept_backups = clean_backups(layout)
    kept_discarded = layout.discarded.exists() and any(layout.discarded.rglob("*"))
    if layout.discarded.exists() and not kept_discarded:
        shutil.rmtree(layout.discarded)
    if layout.state.is_dir() and not any(layout.state.iterdir()):
        layout.state.rmdir()
    if "." in manifest.created_dirs and layout.target.is_dir() and not any(layout.target.iterdir()):
        layout.target.rmdir()
    return removed, kept_discarded, kept_backups


# ------------------------------------------------------------------- main


def main(argv: list[str] | None = None, source: Path | None = None, target: Path | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    replace = "--replace" in args
    rest = [a for a in args if a != "--replace"]
    if rest not in ([], ["remove"]) or args.count("--replace") > 1:
        print(USAGE, file=sys.stderr)
        return EXIT_FAILURE

    source = source or Path(__file__).resolve().parent.parent / "claude"
    target = target or Path.home() / ".claude"
    try:
        clone, record = find_moves(target)
        both = [move for move in (clone, record) if move.conflict]
        if both:
            return report_both_names(both)
        layout = Layout(target, OLD_STATE_DIR if record.pending else STATE_DIR)
        if rest == ["remove"]:
            return remove(layout, replace)
        return install(layout, source, replace, clone, record)
    except (DeployError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_FAILURE


if __name__ == "__main__":
    # A console that cannot show a character gets it escaped instead of an error.
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
