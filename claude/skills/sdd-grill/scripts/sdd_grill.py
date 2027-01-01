# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Keep the progress of an sdd-grill discussion and check what was generated from it.

Usage:
    uv run sdd_grill.py check --agent claude|agy
                                    prerequisites, project state, saved progress and what changed
    uv run sdd_grill.py save [--draft]
                                    validate the full progress and save it; it is read from stdin, or with
                                    --draft from .specify/sdd-grill/draft.json, which is always deleted
    uv run sdd_grill.py plan-input  write the technical content of each generated spec to its plan-input.md
    uv run sdd_grill.py verify      check the generated constitution and specs against the summary
    uv run sdd_grill.py focus       point .specify/feature.json at the first spec of this batch
    uv run sdd_grill.py clear       remove the saved progress

Run it from the root of the target project. Output is one JSON object on stdout.
Nothing is loaded or run when this file is imported.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

EXIT_OK = 0
EXIT_FAILED = 1
# 2 is reserved (it means "conflict" for the deploy tool); 4 is not used (no network).
EXIT_NO_SPECKIT = 3

COMMANDS = ("check", "save", "plan-input", "verify", "focus", "clear")
USAGE = "usage: sdd_grill.py check --agent claude|agy | save [--draft]|plan-input|verify|focus|clear"

OWN_DIR = ".specify/sdd-grill"
PROGRESS_NAME = "progress.json"
GITIGNORE_NAME = ".gitignore"
DRAFT_NAME = "draft.json"  # the input of save --draft; never read or shown by any other command
OWN_FILES = (GITIGNORE_NAME, PROGRESS_NAME, DRAFT_NAME)
OWN_GITIGNORE = "# Created by sdd-grill. Local discussion progress; never committed.\n*\n"

CONSTITUTION_PATH = ".specify/memory/constitution.md"
SPECS_DIR = "specs"


# ------------------------------------------------------------------ hashing


def normalize_newlines(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def content_hash(data: bytes) -> str:
    """SHA-256 of the content with CRLF and CR turned into LF, so both platforms agree."""
    return hashlib.sha256(normalize_newlines(data)).hexdigest()


def file_hash(path: Path) -> str | None:
    return content_hash(path.read_bytes()) if path.is_file() else None


def spec_folders(root: Path) -> list[str]:
    """Names of the folders directly under specs/ that hold a spec.md, sorted by name."""
    specs = root / SPECS_DIR
    if not specs.is_dir():
        return []
    return sorted(p.name for p in specs.iterdir() if p.is_dir() and (p / "spec.md").is_file())


def git_head(root: Path) -> str | None:
    """The commit HEAD points at; None outside a git repository, without commits, or without git."""
    try:
        done = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except OSError:
        return None
    head = done.stdout.strip()
    return head if done.returncode == 0 and head else None


def fingerprint(root: Path) -> dict:
    """What the decisions rest on: the constitution, every spec.md, and git's HEAD."""
    return {
        "constitution": file_hash(root / CONSTITUTION_PATH),
        "specs": {
            f"{SPECS_DIR}/{name}/spec.md": content_hash((root / SPECS_DIR / name / "spec.md").read_bytes())
            for name in spec_folders(root)
        },
        "head": git_head(root),
    }


# ---------------------------------------------------------------- own folder


def own_folder_state(folder: Path) -> str:
    """"absent", "ok", or "conflict" when the folder holds anything sdd-grill did not create."""
    if not folder.exists() and not folder.is_symlink():
        return "absent"
    if not folder.is_dir() or folder.is_symlink():
        return "conflict"
    for entry in folder.iterdir():
        if entry.name not in OWN_FILES or not entry.is_file() or entry.is_symlink():
            return "conflict"
    gitignore = folder / GITIGNORE_NAME
    if gitignore.exists() and normalize_newlines(gitignore.read_bytes()) != OWN_GITIGNORE.encode("utf-8"):
        return "conflict"
    return "ok"


def atomic_write(path: Path, data: bytes) -> None:
    """Write to a temporary file in the same folder, then replace path with it."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def ensure_own_folder(folder: Path) -> None:
    """Create the folder and the .gitignore that keeps it (itself included) out of git."""
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / GITIGNORE_NAME).exists():
        atomic_write(folder / GITIGNORE_NAME, OWN_GITIGNORE.encode("utf-8"))


def remove_own_files(folder: Path) -> bool:
    """Remove sdd-grill's own files, and the folder once it is empty. True when a file was removed.

    The caller checks own_folder_state first; nothing else in the folder is touched.
    """
    removed = False
    for name in OWN_FILES:
        path = folder / name
        if path.is_file():
            path.unlink()
            removed = True
    if folder.is_dir() and not any(folder.iterdir()):
        folder.rmdir()
    return removed


def take_draft(folder: Path) -> tuple[str, bytes]:
    """("taken" | "missing" | "conflict", the bytes of draft.json). A draft that is taken is deleted at once.

    It is deleted before anything is checked, so that a refused one (it may hold a secret) never stays on disk.
    A link or a folder in its place, or in place of our folder, is neither read nor removed.
    """
    if not folder.exists() and not folder.is_symlink():
        return "missing", b""
    if folder.is_symlink() or not folder.is_dir():
        return "conflict", b""
    path = folder / DRAFT_NAME
    if path.is_symlink() or (path.exists() and not path.is_file()):
        return "conflict", b""
    if not path.exists():
        return "missing", b""
    try:
        data = path.read_bytes()
    finally:
        path.unlink()
    return "taken", data


# ------------------------------------------------------------------- secrets

# Deliberately conservative (research.md R8): a safety net, not a replacement for the skill's instructions.
# sdd-rebuild loads this very list (it keeps no copy); tests/unit/test_sdd_secret_patterns.py checks what it finds.
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"(?<![A-Za-z0-9])ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"(?<![A-Za-z0-9])xox[abpr]-[A-Za-z0-9-]{10,}"),
    re.compile(r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}"),
    # A URL with a user and a password. The scheme is the whole run of scheme characters before "://" and holds a
    # letter; starting only where that run starts scans a long run once, not once per character.
    re.compile(r"(?<![A-Za-z0-9+.-])[0-9+.-]*[A-Za-z][A-Za-z0-9+.-]*://[^\s/:@]+:[^\s/@]+@"),
    re.compile(r"(?i)(?<![A-Za-z])(password|secret|token|api[_-]?key)\s*[=:]\s*\S"),
]


def looks_like_secret(text: str) -> bool:
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def find_secret(value, path: str = "") -> str | None:
    """The path of the first string that looks like a secret, or None. The value itself is never returned.

    A field name that looks like a secret is reported at the path of the object that holds it, never in the path.
    """
    if isinstance(value, str):
        return path if looks_like_secret(value) else None
    if isinstance(value, dict):
        for key, item in value.items():
            if looks_like_secret(str(key)):
                return path or "(top level)"
            found = find_secret(item, f"{path}.{key}" if path else str(key))
            if found is not None:
                return found
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found = find_secret(item, f"{path}[{index}]")
            if found is not None:
                return found
    return None


# ---------------------------------------------------------------- plan input

# specs/<name>/plan-input.md: the technical content handed to the plan of one spec. sdd-rebuild and sdd-drive load
# these very functions, so that all three scripts read the file the same way. An item is {"constraint", "text"};
# a problem is {"code": "not-regular" | "encoding" | "line" | "secret", "line": number or None}.
PLAN_INPUT_NAME = "plan-input.md"
PLAN_INPUT_HEADER = """\
<!-- Created by sdd-grill or sdd-rebuild; you may edit it. One item per line: "- [constraint] ..." must be followed by
the plan, "- [not-a-constraint] ..." is only for its reference. Never write secret values here. -->

# Plan input

"""
PLAN_ITEM = re.compile(r"[-*][ \t]+\[(not-a-)?constraint\][ \t]+(.*)", re.IGNORECASE | re.ASCII)
PLAN_LABEL = re.compile(r"[-*][ \t]+\[(not-a-)?constraint\]", re.IGNORECASE | re.ASCII)
PLAN_PROBLEMS = {
    "not-regular": "is not a regular file",
    "encoding": "is not UTF-8",
    "line": "has a line that is not an item",
    "secret": "holds something that looks like a secret",
}


def plan_label(item: dict) -> str:
    return "constraint" if item["constraint"] else "not-a-constraint"


def plan_item_hash(item: dict) -> str:
    text = f"{plan_label(item)}\n{item['text']}"
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def ordered_plan_items(items: list[dict]) -> list[dict]:
    """The items as they are written: constraints first, otherwise in the given order, each one once."""
    result: list[dict] = []
    for constraint in (True, False):
        for item in items:
            entry = {"constraint": constraint, "text": item["text"]}
            if item["constraint"] is constraint and entry not in result:
                result.append(entry)
    return result


def render_plan_input(items: list[dict]) -> str:
    return PLAN_INPUT_HEADER + "".join(f"- [{plan_label(i)}] {i['text']}\n" for i in ordered_plan_items(items))


def after_comments(line: str) -> str | None:
    """What follows the comments a line starts with, without surrounding spaces; None when one stays open."""
    while line.startswith("<!--"):
        _, closed, line = line.partition("-->")
        if not closed:
            return None
        line = line.strip()
    return line


def parse_plan_input(data: bytes) -> tuple[list[dict], dict | None]:
    """(items, None), or ([], problem). A secret anywhere, comments included, comes before a line that is no item."""
    try:
        lines = normalize_newlines(data).decode("utf-8-sig").split("\n")
    except UnicodeDecodeError:
        return [], {"code": "encoding", "line": None}
    for number, line in enumerate(lines, 1):
        if looks_like_secret(line):
            return [], {"code": "secret", "line": number}
    found: list[tuple[int, dict]] = []
    bad: int | None = None
    comment: int | None = None
    current: dict | None = None  # the item a line right below may continue
    for number, line in enumerate(lines, 1):
        if comment is not None or line.startswith("<!--"):
            current = None
            if comment is not None:
                if "-->" not in line:
                    continue
                line = line.partition("-->")[2].strip()
            rest = after_comments(line)
            comment = number if rest is None else None
            # Skipping what follows a comment on its line would lose an item without a word.
            if rest and bad is None:
                bad = number
            continue
        # An indented line with a label of its own is a misplaced item, not more text of the item above.
        if current is not None and line.startswith("  ") and line.strip() and not PLAN_LABEL.match(line.strip()):
            current["text"] += " " + line.strip()
            continue
        current = None
        if not line.strip() or line.startswith("#"):
            continue
        match = PLAN_ITEM.fullmatch(line)
        if match and match.group(2).strip():
            current = {"constraint": match.group(1) is None, "text": match.group(2).strip()}
            found.append((number, current))
        elif bad is None:
            bad = number
    # A name and its value may be on two lines of one item; only the joined text shows that.
    for number, item in found:
        if looks_like_secret(item["text"]):
            return [], {"code": "secret", "line": number}
    if bad is None:
        bad = comment
    if bad is not None:
        return [], {"code": "line", "line": bad}
    items: list[dict] = []
    for _, item in found:
        if item not in items:
            items.append(item)
    return items, None


def read_plan_input(folder: Path) -> tuple[list[dict], dict | None]:
    """The items of the plan-input.md in a spec folder, or its problem. A missing file has no items."""
    path = folder / PLAN_INPUT_NAME
    if path.is_symlink() or (path.exists() and not path.is_file()):
        return [], {"code": "not-regular", "line": None}
    if not path.exists():
        return [], None
    return parse_plan_input(path.read_bytes())


def plan_input_failures(root: Path, expected: list[tuple[str, list[dict]]]) -> list[dict]:
    """Compare (spec folder, items) pairs with the files; every spec whose file differs is one failure."""
    failures = []
    for spec_dir, wanted in expected:
        rel = f"{spec_dir}/{PLAN_INPUT_NAME}"
        items, problem = read_plan_input(root / spec_dir)
        if problem is not None:
            where = f" (line {problem['line']})" if problem["line"] is not None else ""
            detail = f"{rel} {PLAN_PROBLEMS[problem['code']]}{where}"
        elif items == ordered_plan_items(wanted):
            continue
        elif not (root / rel).exists():
            detail = f"{rel} does not exist"
        else:
            detail = f"{rel} does not hold the items of the confirmed summary"
        failures.append({"check": "plan-input", "detail": detail})
    return failures


def write_plan_inputs(root: Path, expected: list[tuple[str, list[dict]]]) -> dict:
    """Write the file of every (spec folder, items) pair that has items; when one conflicts, write none of them."""
    result: dict[str, list[str]] = {"written": [], "unchanged": [], "conflicts": []}
    pending = []
    for spec_dir, wanted in expected:
        if not wanted:
            continue
        rel = f"{spec_dir}/{PLAN_INPUT_NAME}"
        path = root / rel
        if not path.exists() and not path.is_symlink():
            pending.append((rel, render_plan_input(wanted).encode("utf-8")))
            continue
        items, problem = read_plan_input(root / spec_dir)
        same = problem is None and items == ordered_plan_items(wanted)
        result["unchanged" if same else "conflicts"].append(rel)
    if not result["conflicts"]:
        for rel, data in pending:
            atomic_write(root / rel, data)
            result["written"].append(rel)
    return result


# ------------------------------------------------- checklists and sync report

# sdd-rebuild and sdd-drive use these very functions, so that every skill counts a checklist the same way, which is
# also how speckit-implement counts it (specs/015-document-checks/data-model.md).
QUALITY_CHECKLIST = "checklists/requirements.md"
HIDDEN_ITEM = "(an item that looks like a secret is not shown)"
CHECKLIST_ITEM = re.compile(r"\s*- \[([ xX])\](.*)")
LINE_BREAK = re.compile(r"\r\n|\r|\n")

HTML_COMMENT = re.compile(r"<!--(.*?)(?:-->|\Z)", re.DOTALL)
LEADING_COMMENT = re.compile(r"\s*<!--(.*?)(?:-->|\Z)", re.DOTALL)
SYNC_REPORT_TITLE = re.compile(r"sync impact report", re.IGNORECASE)
# The version change every report has ("1.1.0 → 1.2.0"); it is still there when the title was translated.
VERSION_CHANGE = re.compile(r"(?:→|->)\s*v?(\d+\.\d+\.\d+)", re.IGNORECASE)
VERSION_NUMBER = re.compile(r"\d+\.\d+\.\d+")
# The version line of a constitution: labelled "Version" (or that in Chinese), or, in any language, with the dates of
# the ratification and the last amendment.
VERSION_LABEL = re.compile(r"[\s>*_+-]*(?:version|\u7248\u672c)[\s*_]*[:\uff1a]", re.IGNORECASE)
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def checklist_items(text: str) -> list[tuple[bool, str]]:
    """The (checked, text) of every checklist item, in order."""
    matches = (CHECKLIST_ITEM.match(line) for line in LINE_BREAK.split(text))
    return [(match.group(1) != " ", match.group(2).strip()) for match in matches if match]


def constitution_versions(text: str) -> list[str]:
    """The version on the version line of a constitution, or every version outside comments when no line is one."""
    found = [(line, versions) for line in LINE_BREAK.split(HTML_COMMENT.sub("", text))
             if (versions := VERSION_NUMBER.findall(line))]
    own = [versions[0] for line, versions in found if VERSION_LABEL.match(line) or len(ISO_DATE.findall(line)) > 1]
    return own or [version for _, versions in found for version in versions]


def has_sync_report(text: str) -> bool:
    """A constitution still holds the Sync Impact Report that speckit-constitution puts in a comment.

    Without its title, a comment at the top is the report when it changes the version to the one of the constitution
    (speckit-constitution makes both match). When that one cannot be told, any version in the text will do, and any
    version at all when the text has none: showing a comment once too often is better than committing a report.
    """
    if any(SYNC_REPORT_TITLE.search(body) for body in HTML_COMMENT.findall(text)):
        return True
    text = text.removeprefix("\ufeff")
    versions = constitution_versions(text)
    position = 0
    while match := LEADING_COMMENT.match(text, position):
        changes = VERSION_CHANGE.findall(match.group(1))
        if any(not versions or version in versions for version in changes):
            return True
        position = match.end()
    return False


def quality_of(root: Path, spec_dir: str) -> dict | None:
    """What the quality checklist of a spec says: {"total", "open": [item text]}; None when it cannot be read."""
    try:
        data = (root / spec_dir / QUALITY_CHECKLIST).read_bytes()
        items = checklist_items(normalize_newlines(data).decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError):
        return None
    return {
        "total": len(items),
        "open": [HIDDEN_ITEM if looks_like_secret(text) else text for checked, text in items if not checked],
    }


# ------------------------------------------------------------- project state

# The agent that runs the skill only needs its own speckit-* skills; the files under .specify/ serve both.
AGENT_SKILL_DIRS = {"claude": ".claude/skills", "agy": ".agents/skills"}
SPECKIT_SKILLS = ("speckit-clarify", "speckit-constitution", "speckit-specify")
SPECKIT_SHARED = (
    ".specify/scripts/bash/resolve-template.sh",
    ".specify/templates/constitution-template.md",
    ".specify/templates/spec-template.md",
)
CONSTITUTION_TEMPLATE_PATH = ".specify/templates/constitution-template.md"
TEMPLATE_MARKERS = (b"[PROJECT_NAME]", b"[PRINCIPLE_1_NAME]")
INIT_OPTIONS_PATH = ".specify/init-options.json"
NUMBERINGS = ("sequential", "timestamp")

NO_SPECKIT = "Spec Kit is not set up in this project; run /sdd-init first."
INCOMPLETE_SPECKIT = (
    "Spec Kit in this project lacks files needed to generate a constitution and specs; it may have changed incompatibly."
)
AGENT_MISSING = "Spec Kit in this project lacks the skills of this agent; run /sdd-update to add them."
SPECKIT_ERRORS = {
    "speckit-missing": NO_SPECKIT, "speckit-incomplete": INCOMPLETE_SPECKIT, "agent-missing": AGENT_MISSING,
}

TIMESTAMP_PREFIX = re.compile(r"^(\d{8}-\d{6})-")
SEQUENTIAL_PREFIX = re.compile(r"^(\d{3,})-")


def speckit_state(root: Path, agent: str) -> tuple[str, str | None, list[str]]:
    """(state, reason when it is not ok, missing paths) of Spec Kit as the given agent needs it."""
    if not (root / ".specify").is_dir():
        return "missing", "speckit-missing", []
    shared = [rel for rel in SPECKIT_SHARED if not (root / rel).is_file()]
    skills = [f"{AGENT_SKILL_DIRS[agent]}/{name}/SKILL.md" for name in SPECKIT_SKILLS]
    own = [rel for rel in skills if not (root / rel).is_file()]
    if not shared and not own:
        return "ok", None, []
    return "incomplete", "speckit-incomplete" if shared else "agent-missing", sorted(shared + own)


def constitution_state(root: Path) -> str:
    path = root / CONSTITUTION_PATH
    if not path.is_file():
        return "missing"
    content = normalize_newlines(path.read_bytes())
    template = root / CONSTITUTION_TEMPLATE_PATH
    if template.is_file() and normalize_newlines(template.read_bytes()) == content:
        return "template"
    if any(marker in content for marker in TEMPLATE_MARKERS):
        return "template"
    return "written"


def spec_number(name: str) -> str | None:
    """The number a spec folder name starts with: a timestamp, three or more digits, or None."""
    match = TIMESTAMP_PREFIX.match(name) or SEQUENTIAL_PREFIX.match(name)
    return match.group(1) if match else None


def numbering(root: Path) -> str:
    try:
        options = json.loads((root / INIT_OPTIONS_PATH).read_bytes().decode("utf-8"))
    except (OSError, ValueError):
        return "sequential"
    if isinstance(options, dict):
        for key in ("feature_numbering", "branch_numbering"):
            if options.get(key) in NUMBERINGS:
                return options[key]
    return "sequential"


def existing_specs(root: Path) -> list[dict]:
    return [{"dir": f"{SPECS_DIR}/{name}", "number": spec_number(name)} for name in spec_folders(root)]


# ------------------------------------------------------------------ progress

SCHEMA = 2
TOOL = "sdd-grill"
PHASES = ("discussing", "confirmed")
STAGES = ("principles", "features", "feature", "summary")
ACTIONS = ("create", "amend", "keep")
STATUSES = ("pending", "discussing", "decided")
SCOPES = ("project", "feature")
FEATURE_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SPEC_DIR = re.compile(r"^specs/([^/\\]+)$")

# Field order of progress.json; the last three are written by the script.
PROGRESS_FIELDS = (
    "schema", "tool", "requirement", "language", "phase", "stage", "current_feature",
    "constitution", "features", "deferred", "technical",
)
SCRIPT_FIELDS = ("saved_at", "fingerprint", "baseline")
CONSTITUTION_FIELDS = ("action", "principles", "governance")
PRINCIPLE_FIELDS = ("title", "rules", "rationale")
FEATURE_FIELDS = ("id", "title", "depends_on", "status", "decisions", "spec_dir")
DECISION_FIELDS = ("topic", "decision")
DEFERRED_FIELDS = ("item", "reason", "feature")
TECHNICAL_FIELDS = ("item", "constraint", "scope", "principle", "features")

NOT_JSON = "progress is not valid JSON: {}"
INVALID = "progress is invalid at {}: {}"
SECRET = "progress at {} looks like a secret; describe what is needed instead of recording the value"
NO_GOING_BACK = "specs were already generated from the confirmed summary; it can no longer go back to discussing"
CONFLICT = ".specify/sdd-grill/ holds files sdd-grill did not create; nothing was written"


class Invalid(Exception):
    """secret: what broke the rule looks like a secret (a field name, a repeated id); path never holds it."""

    def __init__(self, path: str, reason: str, secret: bool = False):
        super().__init__(INVALID.format(path, reason))
        self.path = path
        self.reason = reason
        self.secret = secret


def secret_text(value) -> bool:
    """A field name or a value from the input that must not be repeated in a message or a path."""
    return isinstance(value, str) and looks_like_secret(value)


def _join(path: str, key) -> str:
    if isinstance(key, int):
        return f"{path}[{key}]"
    return f"{path}.{key}" if path else key


def _object(value, path: str, fields: tuple[str, ...], optional: tuple[str, ...] = ()) -> dict:
    """value must be an object with exactly fields (plus any of optional); returns it in field order."""
    if not isinstance(value, dict):
        raise Invalid(path or "(top level)", "must be an object")
    for key in value:
        if key not in fields and key not in optional:
            if secret_text(key):
                # Named by the object that holds it: the name itself is never put in the path or the message.
                raise Invalid(path or "(top level)", "a field name here looks like a secret", secret=True)
            raise Invalid(_join(path, key), "is not a known field")
    for key in fields:
        if key not in value:
            raise Invalid(_join(path, key), "is missing")
    return {key: value[key] for key in fields}


def _text(value, path: str, nullable: bool = False) -> str | None:
    if value is None and nullable:
        return None
    if not isinstance(value, str):
        raise Invalid(path, "must be a string" + (" or null" if nullable else ""))
    if not value.strip():
        raise Invalid(path, "must not be empty")
    return value


def _line(value, path: str) -> str:
    """A text that fits on one line of plan-input.md: no line break of any kind and no space around it."""
    _text(value, path)
    if len(value.splitlines()) != 1 or value != value.strip():
        raise Invalid(path, "must be a single line without spaces around it")
    return value


def _choice(value, path: str, choices: tuple[str, ...]) -> str:
    if value not in choices or not isinstance(value, str):
        raise Invalid(path, "must be one of " + ", ".join(f'"{c}"' for c in choices))
    return value


def _array(value, path: str) -> list:
    if not isinstance(value, list):
        raise Invalid(path, "must be an array")
    return value


def _texts(value, path: str) -> list[str]:
    return [_text(item, _join(path, i)) for i, item in enumerate(_array(value, path))]


def is_spec_dir_form(value: str) -> bool:
    match = SPEC_DIR.match(value)
    return bool(match) and match.group(1) not in (".", "..")


def _technical(value, ids: list[str]) -> list[dict]:
    """The technical content: the rules that hold in every phase. Messages never repeat an item or a feature id."""
    entries = []
    seen: set[tuple[str, bool, str]] = set()
    for i, item in enumerate(_array(value, "technical")):
        path = f"technical[{i}]"
        entry = _object(item, path, TECHNICAL_FIELDS)
        text = _line(entry["item"], path + ".item")
        constraint = entry["constraint"]
        if not isinstance(constraint, bool):
            raise Invalid(path + ".constraint", "must be true or false")
        scope = entry["scope"]
        if scope is not None:
            _choice(scope, path + ".scope", SCOPES)
        if not constraint and scope != "feature":
            raise Invalid(path + ".scope", 'must be "feature" when the item is not a constraint')
        principle = _text(entry["principle"], path + ".principle", nullable=True)
        if principle is not None and scope != "project":
            raise Invalid(path + ".principle", 'must be null unless the scope is "project"')
        owners = _array(entry["features"], path + ".features")
        if owners and scope != "feature":
            raise Invalid(path + ".features", 'must be empty unless the scope is "feature"')
        for j, owner in enumerate(owners):
            owner_path = f"{path}.features[{j}]"
            if _text(owner, owner_path) not in ids:
                raise Invalid(owner_path, "must be the id of a feature")
            if owner in owners[:j]:
                raise Invalid(owner_path, "repeats a feature of this item")
            if (owner, constraint, text) in seen:
                raise Invalid(path + ".item", "repeats an earlier item of the same feature")
            seen.add((owner, constraint, text))
        entries.append(entry)
    return entries


def _technical_confirmed(entries: list[dict], constitution: dict) -> None:
    """Once confirmed, every technical item has a place to go."""
    titles = [principle["title"] for principle in constitution["principles"]]
    for i, entry in enumerate(entries):
        path = f"technical[{i}]"
        if entry["scope"] is None:
            raise Invalid(path + ".scope", 'must be set when the phase is "confirmed"')
        if entry["scope"] == "feature":
            if not entry["features"]:
                raise Invalid(path + ".features", 'must name at least one feature when the phase is "confirmed"')
            continue
        if constitution["action"] == "keep":
            raise Invalid("constitution.action", 'must not be "keep" when a technical item applies to the whole project')
        if entry["principle"] not in titles:
            raise Invalid(path + ".principle", "must be the title of a principle in constitution.principles")


def validate_progress(data, root: Path) -> dict:
    """Check the rules of data-model.md and return the progress in field order, without script fields.

    Raises Invalid with the path of the first field that breaks a rule.
    """
    progress = _object(data, "", PROGRESS_FIELDS, SCRIPT_FIELDS)
    schema = progress["schema"]
    if isinstance(schema, bool) or schema != SCHEMA or not isinstance(schema, int):
        raise Invalid("schema", f"must be {SCHEMA}")
    if progress["tool"] != TOOL:
        raise Invalid("tool", f'must be "{TOOL}"')
    _text(progress["requirement"], "requirement")
    _text(progress["language"], "language", nullable=True)
    phase = _choice(progress["phase"], "phase", PHASES)
    stage = _choice(progress["stage"], "stage", STAGES)
    _text(progress["current_feature"], "current_feature", nullable=True)

    constitution = _object(progress["constitution"], "constitution", CONSTITUTION_FIELDS)
    _choice(constitution["action"], "constitution.action", ACTIONS)
    principles = []
    for i, item in enumerate(_array(constitution["principles"], "constitution.principles")):
        path = f"constitution.principles[{i}]"
        principle = _object(item, path, PRINCIPLE_FIELDS)
        _text(principle["title"], path + ".title")
        _texts(principle["rules"], path + ".rules")
        _text(principle["rationale"], path + ".rationale", nullable=True)
        principles.append(principle)
    _texts(constitution["governance"], "constitution.governance")
    constitution["principles"] = principles
    progress["constitution"] = constitution

    features = []
    ids: list[str] = []
    for i, item in enumerate(_array(progress["features"], "features")):
        path = f"features[{i}]"
        entry = _object(item, path, FEATURE_FIELDS)
        fid = _text(entry["id"], path + ".id")
        if not FEATURE_ID.match(fid):
            raise Invalid(path + ".id", "must be lowercase letters and digits joined by single hyphens")
        if fid in ids:
            if secret_text(fid):
                raise Invalid(path + ".id", "repeats an id that looks like a secret", secret=True)
            raise Invalid(path + ".id", f'repeats the id "{fid}"')
        _text(entry["title"], path + ".title")
        later = {f.get("id") for f in progress["features"][i:] if isinstance(f, dict)}
        for j, dep in enumerate(_array(entry["depends_on"], path + ".depends_on")):
            dep_path = f"{path}.depends_on[{j}]"
            _text(dep, dep_path)
            if dep in ids:
                continue
            if dep in later:
                raise Invalid(dep_path, "must name a feature listed before this one")
            if not (is_spec_dir_form(dep) and (root / dep / "spec.md").is_file()):
                raise Invalid(dep_path, "must be the id of an earlier feature or a folder under specs/ that holds a spec.md")
        _choice(entry["status"], path + ".status", STATUSES)
        decisions = []
        for j, decision in enumerate(_array(entry["decisions"], path + ".decisions")):
            decision_path = f"{path}.decisions[{j}]"
            decision = _object(decision, decision_path, DECISION_FIELDS)
            _text(decision["topic"], decision_path + ".topic")
            _text(decision["decision"], decision_path + ".decision")
            decisions.append(decision)
        entry["decisions"] = decisions
        spec_dir = _text(entry["spec_dir"], path + ".spec_dir", nullable=True)
        if spec_dir is not None:
            if phase != "confirmed":
                raise Invalid(path + ".spec_dir", 'must be null until the phase is "confirmed"')
            if not is_spec_dir_form(spec_dir):
                raise Invalid(path + ".spec_dir", "must be a folder directly under specs/, written as specs/<name>")
        ids.append(fid)
        features.append(entry)
    progress["features"] = features

    deferred = []
    for i, item in enumerate(_array(progress["deferred"], "deferred")):
        path = f"deferred[{i}]"
        entry = _object(item, path, DEFERRED_FIELDS)
        _text(entry["item"], path + ".item")
        _text(entry["reason"], path + ".reason")
        owner = _text(entry["feature"], path + ".feature", nullable=True)
        if owner is not None and owner not in ids:
            raise Invalid(path + ".feature", "must be null or the id of a feature")
        deferred.append(entry)
    progress["deferred"] = deferred
    progress["technical"] = _technical(progress["technical"], ids)

    current = progress["current_feature"]
    if stage == "feature":
        if current not in ids:
            raise Invalid("current_feature", 'must be the id of a feature when the stage is "feature"')
    elif current is not None:
        raise Invalid("current_feature", 'must be null unless the stage is "feature"')

    if phase == "confirmed":
        if stage != "summary":
            raise Invalid("stage", 'must be "summary" when the phase is "confirmed"')
        for i, entry in enumerate(features):
            if entry["status"] != "decided":
                raise Invalid(f"features[{i}].status", 'must be "decided" when the phase is "confirmed"')
        if progress["language"] is None:
            raise Invalid("language", 'must be set when the phase is "confirmed"')
        _technical_confirmed(progress["technical"], constitution)
    return progress


# The script fields hold what the script computed from the project, never what Claude sent; save does not scan them
# for secrets, so reading does not either (a spec folder may be named like a secret, e.g. 004-sk-learn-...). They are
# held to the exact form the script writes instead, so that nothing typed by hand fits in them.
HASH = re.compile(r"[0-9a-f]{64}")
GIT_OBJECT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
SAVED_AT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
SPEC_FILE = re.compile(r"specs/([^/]+)/spec\.md")


def is_hash(value) -> bool:
    return isinstance(value, str) and HASH.fullmatch(value) is not None


def recorded_folder(name: str, text: str, folders: set[str]) -> bool:
    """A spec folder the script may have recorded: any name, but text (the name, or the path that holds it) may look
    like a secret only while the folder is in the project (check lists it then anyway); otherwise it was typed in by
    hand."""
    return name not in (".", "..") and (name in folders or not looks_like_secret(text))


def valid_spec_hashes(value, folders: set[str]) -> bool:
    """The specs of a fingerprint or baseline: {"specs/<folder>/spec.md": hash} as fingerprint() writes them."""
    if not isinstance(value, dict):
        return False
    for key, digest in value.items():
        match = SPEC_FILE.fullmatch(key) if isinstance(key, str) else None
        if match is None or not recorded_folder(match.group(1), key, folders) or not is_hash(digest):
            return False
    return True


def valid_fingerprint(value, folders: set[str], fields=("constitution", "specs", "head")) -> bool:
    """A fingerprint (or, with fields without head, a baseline's constitution and specs) as the script writes it."""
    return (
        isinstance(value, dict)
        and set(value) == set(fields)
        and (value["constitution"] is None or is_hash(value["constitution"]))
        and valid_spec_hashes(value["specs"], folders)
        and ("head" not in fields or value["head"] is None
             or (isinstance(value["head"], str) and GIT_OBJECT.fullmatch(value["head"]) is not None))
    )


def is_saved_at(value) -> bool:
    return isinstance(value, str) and SAVED_AT.fullmatch(value) is not None


def _valid_stored(data: dict, root: Path) -> bool:
    """The script fields of a stored progress have the exact form the script writes."""
    folders = set(spec_folders(root))
    baseline = data.get("baseline")
    return (
        is_saved_at(data.get("saved_at"))
        and valid_fingerprint(data.get("fingerprint"), folders)
        and (baseline is None or valid_fingerprint(baseline, folders, ("constitution", "specs")))
    )


def load_progress(root: Path, folder: str = OWN_DIR) -> tuple[str, dict | None]:
    """("none" | "present" | "unreadable" | "conflict", the stored progress when present)."""
    own = root / folder
    state = own_folder_state(own)
    if state == "conflict":
        return "conflict", None
    path = own / PROGRESS_NAME
    if not path.is_file():
        return "none", None
    try:
        data = json.loads(path.read_bytes().decode("utf-8"))
        validate_progress(data, root)
    except (OSError, ValueError, Invalid):
        return "unreadable", None
    if not _valid_stored(data, root):
        return "unreadable", None
    # Edited by hand to hold something that looks like a secret: never shown (check prints saved), never used. Only
    # the fields save scans are scanned here, so that whatever save wrote reads back; the script fields have their
    # exact form instead (_valid_stored).
    if find_secret({key: data[key] for key in PROGRESS_FIELDS}) is not None:
        return "unreadable", None
    return "present", data


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ commands


def command_check(io: "Io") -> int:
    root = io.root
    speckit, reason, missing = speckit_state(root, io.agent)
    progress, saved = load_progress(root)
    changed: list[str] = []
    if saved is not None:
        now = fingerprint(root)
        then = saved["fingerprint"]
        for key in ("constitution", "specs"):
            if now[key] != then[key]:
                changed.append(key)
        # Without git (or outside a repository) there is no HEAD to compare.
        if now["head"] is not None and now["head"] != then["head"]:
            changed.append("head")
    result = {
        "speckit": speckit,
        "missing": missing,
        "constitution": constitution_state(root),
        "numbering": numbering(root),
        "specs": existing_specs(root),
        "progress": progress,
        "changed": changed,
        "saved": saved,
    }
    if reason is not None:
        return io.fail(SPECKIT_ERRORS[reason], EXIT_NO_SPECKIT, reason=reason, **result)
    return io.emit(result)


def command_plan_input(io: "Io") -> int:
    root = io.root
    progress = confirmed_progress(root)
    if progress is None:
        return io.fail(NOTHING_TO_WRITE)
    baseline = progress["baseline"] or {"specs": {}}
    folders = [entry["spec_dir"] for entry in progress["features"]]
    expected: list[tuple[str, list[dict]]] = []
    for entry in progress["features"]:
        items = plan_items(progress["technical"], entry["id"])
        if not items:
            continue
        spec_dir = entry["spec_dir"]
        if spec_dir is None or not (root / spec_dir / "spec.md").is_file():
            return io.fail(NO_SPEC_YET.format(entry["id"]))
        # The folder of a spec this batch did not generate, or that two features record, is never written to.
        if f"{spec_dir}/spec.md" in baseline["specs"] or folders.count(spec_dir) > 1:
            return io.fail(NOT_OWN_SPEC.format(entry["id"], spec_dir))
        expected.append((spec_dir, items))
    result = write_plan_inputs(root, expected)
    if result["conflicts"]:
        return io.fail(PLAN_INPUT_CONFLICT, conflicts=result["conflicts"])
    return io.emit({"written": result["written"], "unchanged": result["unchanged"]})


def command_verify(io: "Io") -> int:
    progress = confirmed_progress(io.root)
    if progress is None:
        return io.fail(NOTHING_TO_VERIFY)
    result = verify_generated(io.root, progress)
    if not result["ok"]:
        return io.fail(MISMATCH, **result)
    return io.emit(result)


def command_focus(io: "Io") -> int:
    root = io.root
    progress = confirmed_progress(root)
    if progress is None:
        return io.fail(NOTHING_TO_POINT_AT)
    result = verify_generated(root, progress)
    if not result["ok"]:
        return io.fail(FOCUS_MISMATCH, failures=result["failures"])
    path = root / FEATURE_JSON_PATH
    if (path.exists() or path.is_symlink()) and not path.is_file():
        return io.fail(NOT_REGULAR)
    previous = read_feature_directory(path) if path.is_file() else None
    if not progress["features"]:
        # A summary that only changes the constitution generates no spec; there is nothing to point at.
        return io.emit({"feature_directory": None, "previous": previous, "changed": False})
    target = progress["features"][0]["spec_dir"]
    changed = previous != target
    if changed:
        atomic_write(path, dumps({"feature_directory": target}))
    return io.emit({"feature_directory": target, "previous": previous, "changed": changed})


def command_clear(io: "Io") -> int:
    own = io.root / OWN_DIR
    state = own_folder_state(own)
    if state == "conflict":
        return io.fail(CONFLICT)
    if state == "absent":
        return io.emit({"cleared": False})
    return io.emit({"cleared": remove_own_files(own)})


def read_stdin_json(io: "Io"):
    raw = io.stdin.read()
    try:
        return json.loads(raw.decode("utf-8-sig") if isinstance(raw, bytes) else raw)
    except UnicodeDecodeError:
        raise ValueError("the input is not UTF-8") from None


def command_save(io: "Io") -> int:
    root = io.root
    if io.draft:
        state, content = take_draft(root / OWN_DIR)
        if state != "taken":
            return io.fail(CONFLICT if state == "conflict" else NO_DRAFT)
        io.stdin = BytesIO(content)
    try:
        data = read_stdin_json(io)
    except ValueError as error:
        return io.fail(NOT_JSON.format(error))
    try:
        progress = validate_progress(data, root)
    except Invalid as error:
        if error.secret:
            return io.fail(SECRET.format(error.path))
        if looks_like_secret(str(error)):
            # A last net for a message that would repeat something looking like a secret all the same.
            return io.fail(SECRET.format("(not shown)" if looks_like_secret(error.path) else error.path))
        return io.fail(str(error))

    previous_state, previous = load_progress(root)
    if (
        progress["phase"] == "discussing"
        and previous is not None
        and previous["phase"] == "confirmed"
        and any(f.get("spec_dir") for f in previous["features"])
    ):
        return io.fail(NO_GOING_BACK)
    secret = find_secret(progress)
    if secret is not None:
        return io.fail(SECRET.format(secret))
    own = root / OWN_DIR
    if own_folder_state(own) == "conflict":
        return io.fail(CONFLICT)

    print_ = fingerprint(root)
    recorded = False
    baseline = None
    if progress["phase"] == "confirmed":
        if previous is not None and previous["phase"] == "confirmed" and previous.get("baseline") is not None:
            baseline = previous["baseline"]
        else:
            baseline = {"constitution": print_["constitution"], "specs": print_["specs"]}
            recorded = True
    progress["saved_at"] = utc_now()
    progress["fingerprint"] = print_
    progress["baseline"] = baseline

    ensure_own_folder(own)
    atomic_write(own / PROGRESS_NAME, dumps(progress))
    return io.emit({"saved": f"{OWN_DIR}/{PROGRESS_NAME}", "phase": progress["phase"], "baseline": recorded})


# ---------------------------------------------------------------- verification

FEATURE_JSON_PATH = ".specify/feature.json"
NOTHING_TO_WRITE = "there is no confirmed summary to write plan-input.md from"
NO_SPEC_YET = 'feature "{}" has technical content but no generated spec yet; nothing was written'
NO_DRAFT = f"there is no draft at {OWN_DIR}/{DRAFT_NAME}; nothing was written"
NOT_OWN_SPEC = 'feature "{}" records {}, which is not a new spec of its own; nothing was written'
PLAN_INPUT_CONFLICT = "a plan-input.md already exists and does not hold the confirmed items; nothing was written"
NOTHING_TO_VERIFY = "there is no confirmed summary to verify"
NOTHING_TO_POINT_AT = "there is no confirmed summary to point at"
MISMATCH = "the generated documents do not match the confirmed summary"
FOCUS_MISMATCH = MISMATCH + "; .specify/feature.json was not changed"
NOT_REGULAR = ".specify/feature.json is not a regular file; nothing was written"


def _sort_key(number: str | None, mode: str):
    """A comparable key for a spec number, or None when it cannot be compared in this numbering mode."""
    if number is None:
        return None
    if mode == "sequential":
        return int(number) if number.isdigit() else None
    return number


def plan_items(technical: list[dict], feature: str) -> list[dict]:
    """The items the summary hands to the plan of one feature, in the order they are written."""
    return ordered_plan_items(
        [{"constraint": entry["constraint"], "text": entry["item"]} for entry in technical if feature in entry["features"]]
    )


def verify_generated(root: Path, progress: dict) -> dict:
    """Check the generated documents against the confirmed progress; every failure is listed, in a fixed order.

    sdd-rebuild calls this with a structure of its own that has no "technical"; plan-input.md is then not checked here.
    """
    baseline = progress["baseline"] or {"constitution": None, "specs": {}}
    features = progress["features"]
    action = progress["constitution"]["action"]
    mode = numbering(root)
    failures: list[dict] = []

    def fail(check: str, detail: str) -> None:
        failures.append({"check": check, "detail": detail})

    for rel, recorded in baseline["specs"].items():
        current = file_hash(root / rel)
        if current is None:
            fail("existing-spec-changed", f"{rel} existed before the documents were generated and is gone now")
        elif current != recorded:
            fail("existing-spec-changed", f"{rel} existed before the documents were generated and has changed")

    constitution_now = file_hash(root / CONSTITUTION_PATH)
    if action == "keep" and constitution_now != baseline["constitution"]:
        fail("constitution-changed", f"{CONSTITUTION_PATH} was to be kept as it was, but it has changed")
    if action == "create" and constitution_state(root) != "written":
        fail("constitution-not-written", f"{CONSTITUTION_PATH} is still missing or an unfilled template")
    if action == "amend" and (constitution_now is None or constitution_now == baseline["constitution"]):
        fail("constitution-not-written", f"{CONSTITUTION_PATH} was to be amended, but it has not changed")
    written = action in ("create", "amend") and not any(f["check"] == "constitution-not-written" for f in failures)
    if written and has_sync_report((root / CONSTITUTION_PATH).read_bytes().decode("utf-8", "replace")):
        fail("sync-report", f"{CONSTITUTION_PATH} still holds the sync report; show it, then remove that comment")

    for entry in features:
        spec_dir = entry["spec_dir"]
        if spec_dir is None:
            fail("spec-missing", f'feature "{entry["id"]}" has no spec folder recorded yet')
        elif not (root / spec_dir / "spec.md").is_file():
            fail("spec-missing", f'feature "{entry["id"]}" records {spec_dir}, but {spec_dir}/spec.md does not exist')

    seen: set[str] = set()
    for entry in features:
        spec_dir = entry["spec_dir"]
        if spec_dir is None:
            continue
        if f"{spec_dir}/spec.md" in baseline["specs"]:
            fail("spec-not-new", f'feature "{entry["id"]}" records {spec_dir}, which existed before this batch')
        elif spec_dir in seen:
            fail("spec-not-new", f'feature "{entry["id"]}" records {spec_dir}, which another feature records too')
        seen.add(spec_dir)

    baseline_keys = [
        _sort_key(spec_number(rel.split("/")[1]), mode) for rel in baseline["specs"] if rel.count("/") == 2
    ]
    baseline_keys = [key for key in baseline_keys if key is not None]
    highest = max(baseline_keys) if baseline_keys else None
    keys: dict[str, object] = {}
    previous = None
    for entry in features:
        spec_dir = entry["spec_dir"]
        if spec_dir is None:
            continue
        key = _sort_key(spec_number(spec_dir.split("/", 1)[1]), mode)
        keys[entry["id"]] = key
        if key is None:
            fail("order", f"the number of {spec_dir} cannot be read in {mode} numbering")
            continue
        if previous is not None and not key > previous[0]:
            fail("order", f"{spec_dir} is not numbered after {previous[1]}, which comes before it in the summary")
        elif highest is not None and not key > highest:
            fail("order", f"{spec_dir} is not numbered after the specs that existed before this batch")
        previous = (key, spec_dir)

    dirs = {entry["id"]: entry["spec_dir"] for entry in features}
    for entry in features:
        own = keys.get(entry["id"])
        if own is None:
            continue
        for dep in entry["depends_on"]:
            if dep in dirs:
                target, target_key = dirs[dep], keys.get(dep)
                if target is None:
                    continue
            else:
                target = dep
                target_key = _sort_key(spec_number(dep.split("/", 1)[-1]), mode)
                if target_key is None and f"{dep}/spec.md" in baseline["specs"]:
                    continue  # an existing spec without a number came before this batch anyway
            if target_key is None or not target_key < own:
                fail("dependency-order", f'{entry["spec_dir"]} depends on {target}, which is not numbered before it')

    technical = progress.get("technical")
    if technical is not None:
        # A feature without its spec.md is already a failure above.
        failures.extend(plan_input_failures(root, [
            (entry["spec_dir"], plan_items(technical, entry["id"]))
            for entry in features
            if entry["spec_dir"] is not None and (root / entry["spec_dir"] / "spec.md").is_file()
        ]))

    recorded_dirs = {entry["spec_dir"] for entry in features if entry["spec_dir"]}
    unexpected = [
        f"{SPECS_DIR}/{name}"
        for name in spec_folders(root)
        if f"{SPECS_DIR}/{name}/spec.md" not in baseline["specs"] and f"{SPECS_DIR}/{name}" not in recorded_dirs
    ]
    return {
        "ok": not failures,
        "failures": failures,
        "constitution": constitution_state(root),
        "specs": [
            {
                "feature": entry["id"],
                "dir": entry["spec_dir"],
                "depends_on": [dirs.get(dep) or dep for dep in entry["depends_on"]],
                "plan_input": plan_items(technical or [], entry["id"]),
                "quality": None if entry["spec_dir"] is None else quality_of(root, entry["spec_dir"]),
            }
            for entry in features
        ],
        "unexpected": unexpected,
    }


def confirmed_progress(root: Path) -> dict | None:
    state, progress = load_progress(root)
    if state != "present" or progress["phase"] != "confirmed":
        return None
    return progress


def read_feature_directory(path: Path) -> str | None:
    """The valid feature_directory of .specify/feature.json, or None."""
    try:
        data = json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(data, dict) and isinstance(data.get("feature_directory"), str):
        return data["feature_directory"]
    return None


def dumps(data: dict) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


class Io:
    def __init__(self, root: Path, stdin, stdout, stderr):
        self.root = root
        self.stdin = stdin
        self.stdout = stdout
        self.stderr = stderr
        self.agent: str | None = None  # set by check --agent
        self.draft = False  # set by save --draft

    def emit(self, data: dict, code: int = EXIT_OK) -> int:
        self.stdout.write(dumps(data))
        if "error" in data:
            self.stderr.write((data["error"] + "\n").encode("utf-8"))
        return code

    def fail(self, message: str, code: int = EXIT_FAILED, **fields) -> int:
        return self.emit({**fields, "error": message}, code)


def main(argv: list[str] | None = None, root: Path | None = None, stdin=None, stdout=None, stderr=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    io = Io(
        Path(root) if root is not None else Path.cwd(),
        stdin if stdin is not None else sys.stdin.buffer,
        stdout if stdout is not None else sys.stdout.buffer,
        stderr if stderr is not None else sys.stderr.buffer,
    )
    if argv[:1] == ["check"]:
        # check is the only command with an option, and it requires it.
        rest = argv[1:]
        if len(rest) == 1 and rest[0].startswith("--agent="):
            rest = ["--agent", rest[0].removeprefix("--agent=")]
        if len(rest) != 2 or rest[0] != "--agent" or rest[1] not in AGENT_SKILL_DIRS:
            return io.fail(USAGE)
        io.agent = rest[1]
    elif argv == ["save", "--draft"]:
        io.draft = True
    elif len(argv) != 1 or argv[0] not in COMMANDS:
        return io.fail(USAGE)
    try:
        return HANDLERS[argv[0]](io)
    except OSError as error:
        return io.fail(f"{argv[0]} failed: {error.strerror or error}")


HANDLERS = {
    "check": command_check, "save": command_save, "plan-input": command_plan_input, "verify": command_verify,
    "focus": command_focus, "clear": command_clear,
}


if __name__ == "__main__":
    sys.exit(main())
