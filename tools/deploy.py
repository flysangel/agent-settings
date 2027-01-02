# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Install or update the settings of this repo for Claude, agy and the Orca bot. There are no options.

    claude/                   -> ~/.claude
    agy/plugins/ and claude/  -> ~/.gemini/config/plugins, when agy is on PATH
    orca/project-supervisor/  -> ~/.orca/bots/<folder>, the bot whose bot.json has the name "Project Supervisor"

Each place has an install record, .agent-settings/manifest.json. A file in the record belongs to this tool: it
is overwritten, or deleted once the repo drops it, even when it was modified since (those are marked in the
output; git has the old content). Anything else in the way is a conflict: nothing is written to that place, and
the other places are still installed.

Usage:
    uv run tools/deploy.py

Exit codes: 0 success, 1 failure, 2 conflicts in at least one place.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_CONFLICT = 2

MANIFEST = ".agent-settings/manifest.json"  # the install record, in each place
TMP_SUFFIX = ".agent-settings-tmp"
IGNORED_NAMES = {".gitkeep", "__pycache__"}  # files or folders, at any depth

AGY_PLUGIN = "plugins/agent-settings"  # in agy's folder
AGY_SKIPPED = "agy (no agy command on PATH; install agy, then run this again)"

ORCA_BOT = "Project Supervisor"  # the name of the bot in Orca; its folder name is chosen by Orca
ORCA_MISSING = f'orca (Orca not found; install Orca and create the bot "{ORCA_BOT}", then run this again)'
ORCA_NO_BOT = f'orca (no bot named "{ORCA_BOT}"; create it in Orca, then run this again)'


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def emit(action: str, text: str) -> None:
    print(f"{action:<9} {text}")


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + TMP_SUFFIX)
    tmp.write_bytes(data)
    os.replace(tmp, path)


# ---------------------------------------------------------------- sources


def scan_source(source: Path) -> dict[str, bytes]:
    """Return every deployable file under source, keyed by POSIX relative path."""
    if not source.is_dir():
        # Never an empty result: that would read as "the repo dropped every file".
        raise FileNotFoundError(f"deploy source not found: {source}")
    files: dict[str, bytes] = {}
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        if path.is_file() and IGNORED_NAMES.isdisjoint(rel.parts):
            files[rel.as_posix()] = path.read_bytes()
    return files


def agy_skill(data: bytes, folder: str) -> bytes:
    """A SKILL.md as agy needs it; folder is where the skill is installed.

    agy hides a skill that only the maintainer may start, and does not expand ${CLAUDE_SKILL_DIR}.
    Nothing else changes, line endings included.
    """
    lines = data.split(b"\n")
    fences = [number for number, line in enumerate(lines) if line.rstrip(b"\r") == b"---"]
    end = fences[1] if len(fences) > 1 else 0
    head = [line for line in lines[:end] if line.rstrip(b"\r") != b"disable-model-invocation: true"]
    return b"\n".join(head + lines[end:]).replace(b"${CLAUDE_SKILL_DIR}", folder.encode("utf-8"))


def agy_source(source: Path, shared: dict[str, bytes], target: Path) -> dict[str, bytes]:
    """The files for agy, keyed by their path in agy's folder (target).

    source is the claude/ folder and shared its files: agy gets the same preferences and skills.
    """
    files = {f"plugins/{rel}": data for rel, data in scan_source(source.parent / "agy" / "plugins").items()}
    files[f"{AGY_PLUGIN}/rules/AGENTS.md"] = shared["CLAUDE.md"]
    for rel, data in shared.items():
        parts = rel.split("/")
        if parts[0] != "skills":
            continue
        if len(parts) == 3 and parts[2] == "SKILL.md":
            data = agy_skill(data, (target.absolute() / AGY_PLUGIN / rel).parent.as_posix())
        files[f"{AGY_PLUGIN}/{rel}"] = data
    return files


def find_bots(home: Path) -> list[Path]:
    """The folders of the bots named ORCA_BOT. A folder without a usable bot.json does not count."""
    found = []
    for path in sorted((home / ".orca" / "bots").glob("*/bot.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("name") == ORCA_BOT:
            found.append(path.parent)
    return found


# --------------------------------------------------------- install record


def load_record(target: Path) -> dict[str, str]:
    """What this tool installed: path -> SHA-256 of the content it last wrote. Empty when that is not certain."""
    path = target / MANIFEST
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        # Earlier versions listed files before replacing them, so an unfinished record proves nothing.
        if raw.get("status", "complete") != "complete":
            return {}
        return {str(item["path"]): str(item["sha256"]) for item in raw["entries"]}
    except (ValueError, KeyError, TypeError, AttributeError):
        return {}


def save_record(target: Path, record: dict[str, str]) -> None:
    entries = [{"path": rel, "sha256": record[rel]} for rel in sorted(record)]
    write_atomic(target / MANIFEST, (json.dumps({"entries": entries}, indent=2) + "\n").encode("utf-8"))


# ---------------------------------------------------------------- install


def find_conflicts(target: Path, source: dict[str, bytes], record: dict[str, str]) -> set[Path]:
    """Everything in the way that this tool did not install."""
    conflicts = set()
    for rel in {*source, *record}:
        path = target / rel
        # In the record, only a regular file is ours: not a folder or a broken link that took its place.
        if os.path.lexists(path) and not (rel in record and path.is_file()):
            conflicts.add(path)
    if (target / MANIFEST).is_dir():
        conflicts.add(target / MANIFEST)
    dropped = {target / rel for rel in record if rel not in source}  # deleted before anything is written
    for rel in (*source, MANIFEST):
        folder = (target / rel).parent
        while not folder.is_dir():  # up to the first folder that exists, which may be above the target
            if os.path.lexists(folder) and folder not in dropped:
                conflicts.add(folder)
            folder = folder.parent
    return conflicts


def remove_empty_folders(path: Path, target: Path) -> None:
    """Remove the folders above path that are empty now, up to the target."""
    for folder in path.parents:
        if folder == target:
            return
        if folder.is_dir():
            if folder.is_symlink() or any(folder.iterdir()):
                return
            folder.rmdir()


def install(target: Path, source: dict[str, bytes], home: Path) -> Counter | None:
    """Install or update one place. Returns what was done, or None when conflicts stopped it.

    The record is saved after every file, so an interrupted run is finished by running again.
    """

    def show(path: Path) -> str:
        return f"~/{path.relative_to(home).as_posix()}"

    record = load_record(target)
    conflicts = find_conflicts(target, source, record)
    if conflicts:
        for shown in sorted(map(show, conflicts)):
            emit("conflict", f"{shown} (not installed by this tool)")
        print(f"Nothing was written to {show(target)}. Move or delete these files, then run this again.")
        return None

    done: Counter = Counter()

    def report(action: str, path: Path, modified: bool) -> None:
        emit(action, show(path) + (" (modified since install)" if modified else ""))
        done[action] += 1

    # Deleting comes first: a file may have become a folder with the same name.
    for rel in sorted(set(record) - set(source)):
        path = target / rel
        if path.is_file():
            modified = sha256_bytes(path.read_bytes()) != record[rel]
            path.unlink()
            report("deleted", path, modified)
        remove_empty_folders(path, target)
        del record[rel]
        save_record(target, record)

    for rel, data in sorted(source.items()):
        path = target / rel
        wanted = sha256_bytes(data)
        current = sha256_bytes(path.read_bytes()) if path.is_file() else None
        if current != wanted:
            write_atomic(path, data)
            if current is None:
                report("created", path, False)
            else:
                report("updated", path, current != record[rel])
        if record.get(rel) != wanted:
            record[rel] = wanted
            save_record(target, record)
    return done


def install_all(source: Path, target: Path) -> int:
    home = target.parent
    agy_target = home / ".gemini" / "config"
    # Every source is read before anything is written.
    shared = scan_source(source)
    for_agy = agy_source(source, shared, agy_target)
    for_bot = scan_source(source.parent / "orca" / "project-supervisor")

    results = [install(target, shared, home)]

    if shutil.which("agy"):
        results.append(install(agy_target, for_agy, home))
    else:
        emit("skipped", AGY_SKIPPED)

    bots = find_bots(home)
    if len(bots) > 1:
        for bot in bots:
            emit("conflict", f'~/.orca/bots/{bot.name} (more than one bot named "{ORCA_BOT}")')
        print("Nothing was written to these bots. Keep only one bot with this name, then run this again.")
        results.append(None)
    elif bots:
        results.append(install(bots[0], for_bot, home))
    else:
        emit("skipped", ORCA_NO_BOT if (home / ".orca").is_dir() else ORCA_MISSING)

    totals = sum((done for done in results if done), Counter())
    if totals:
        summary = ", ".join(f"{totals[name]} {name}" for name in ("created", "updated", "deleted") if totals[name])
        print(f"Installed: {summary}.")
    elif None not in results:
        print("Already up to date.")
    return EXIT_CONFLICT if None in results else EXIT_OK


def main(argv: list[str] | None = None, source: Path | None = None, target: Path | None = None) -> int:
    if sys.argv[1:] if argv is None else argv:
        print("usage: deploy.py", file=sys.stderr)
        return EXIT_FAILURE
    source = source or Path(__file__).resolve().parent.parent / "claude"
    target = target or Path.home() / ".claude"
    try:
        return install_all(source, target)
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_FAILURE


if __name__ == "__main__":
    # A console that cannot show a character gets it escaped instead of an error.
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
