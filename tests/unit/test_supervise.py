"""Unit tests for orca/project-supervisor/skills/sdd-watch/scripts/supervise.py.

The contract is specs/022-bot-supervision/contracts/cli.md and data-model.md. The fixtures `bot` and `make_bot` are at
the end of conftest.py: git and uv are real, gh, orca and the clock are not.
"""

from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import START_TIME, SUPERVISE_PY

# --------------------------------------------------------------------- helpers

UNTIL = "2030-01-01T00:00:00Z"

# Every command except handover, with all its required options, so that none of them is a usage error.
AFTER_HANDOVER = [
    ("status",),
    ("docs",),
    ("sync",),
    ("dispatch", "--step", "1", "--session", "s1"),
    ("deliver", "--spec", "001-alpha"),
    ("deliver", "--docs"),
    ("judge", "--spec", "001-alpha", "--item", "platforms", "--value", "pass", "--why", "read"),
    ("confirm", "--spec", "001-alpha", "--condition", "secrets", "--text", "yes"),
    ("gate", "--spec", "001-alpha"),
    ("merge", "--spec", "001-alpha"),
    ("ask", "--kind", "decision", "--spec", "001-alpha", "--background", "which", "--option", "a", "--option", "b",
     "--recommended", "1", "--scope", "technical"),
    ("answer", "--question", "1", "--text", "a"),
    ("adopt", "--question", "1", "--why", "late"),
    ("intervene", "--spec", "001-alpha", "--stage", "implement", "--problem", "p", "--option", "a", "--option", "b",
     "--action", "a", "--why", "w", "--scope", "technical"),
    ("wait", "--until", UNTIL, "--reason", "usage"),
    ("report", "--hourly"),
    ("report", "--final"),
    ("stop", "--reason", "enough"),
]


def project_key(source: Path) -> str:
    folder = source.resolve()
    return f"{folder.name}-{hashlib.sha256(str(folder).encode('utf-8')).hexdigest()[:8]}"


def record_bytes(bot) -> bytes:
    return bot.record_file().read_bytes()


def wait(bot, reason: str, **options) -> dict:
    """Write an event without needing the clone."""
    return bot.ok("wait", "--until", UNTIL, "--reason", reason, **options)["event"]


def check_lines(data: bytes) -> list[dict]:
    """The events of a record that is complete: compact JSON, one per line, ending in "\\n"."""
    assert data.endswith(b"\n") and b"\r" not in data
    events = []
    for line in data.decode("utf-8").split("\n")[:-1]:
        event = json.loads(line)
        compact = {json.dumps(event, ensure_ascii=ascii_only, separators=(",", ":")) for ascii_only in (True, False)}
        assert line in compact
        events.append(event)
    return events


# ---------------------------------------------- output and exit codes (cli.md)

def test_usage_errors_print_one_json_and_exit_1(bot, capsys):
    project = str(bot.source)
    cases = [
        [],
        ["--project", project],
        ["no-such-command", "--project", project],
        ["handover"],
        ["status"],
        ["status", "--project", project, "--no-such-option"],
        ["status", "--project"],
        ["wait", "--project", project, "--until", UNTIL, "--reason"],
    ]
    for args in cases:
        out = io.BytesIO()
        code = bot.module.main(args, stdout=out)
        result = json.loads(out.getvalue().decode("utf-8"))
        assert (code, result["reason"]) == (1, "usage"), args
        assert result["error"], args
    assert capsys.readouterr().out == ""


def test_commands_need_a_handed_over_project(bot):
    def all_refused():
        for command in AFTER_HANDOVER:
            result = bot.run(*command)
            assert (result.code, result.out.get("reason")) == (3, "not-handed-over"), command
            assert result.out["error"], command

    all_refused()
    assert not list(bot.records.glob("*.jsonl"))
    bot.ok("handover")
    bot.ok("stop", "--reason", "enough")
    stopped = record_bytes(bot)
    all_refused()
    assert record_bytes(bot) == stopped


def test_missing_deployed_skills_is_a_dependency_error(bot):
    skills = Path(os.environ["HOME"]) / ".claude" / "skills"
    for name in ("sdd-grill", "sdd-drive"):
        away = skills.parent / f"{name}-away"
        (skills / name).rename(away)
        result = bot.run("handover")
        assert (result.code, result.out.get("reason")) == (3, "dependency"), name
        assert not list(bot.records.glob("*.jsonl"))
        away.rename(skills / name)
    bot.ok("handover")


# --------------------------------------------- project key (data-model.md §1)

def test_the_record_is_named_after_the_main_work_tree(bot):
    key = project_key(bot.source)
    assert bot.ok("handover")["project"] == key
    assert bot.record_file() == bot.records / f"{key}.jsonl"

    # A linked work tree is the same project.
    linked = bot.tmp / "linked"
    bot.git("worktree", "add", "--quiet", "-b", "other", str(linked), cwd=bot.source)
    wait(bot, "from the linked work tree", project=linked)
    assert bot.record_file() == bot.records / f"{key}.jsonl"
    assert [e["type"] for e in bot.events()] == ["handover", "wait"]


# ---------------------------------------------- writing events (data-model.md §3)

def test_events_are_appended_with_increasing_ids(bot):
    commit = bot.git("rev-parse", "HEAD", cwd=bot.source)
    bot.ok("handover")
    first = record_bytes(bot)
    assert check_lines(first) == [{
        "v": 1, "id": 1, "at": "2020-09-13T12:26:40Z", "type": "handover",
        "source": str(bot.source.resolve()), "workspace": str(bot.workspace.resolve()),
        "commit": commit, "specs": ["001-alpha"],
    }]

    bot.time = START_TIME + 75
    seen = first
    steps = [
        ("wait", lambda: wait(bot, "usage resets")),
        ("question", lambda: bot.ask()),
        ("stop", lambda: bot.ok("stop", "--reason", "finished for today")),
    ]
    for number, (kind, step) in enumerate(steps, start=2):
        step()
        now = record_bytes(bot)
        assert now.startswith(seen) and len(now) > len(seen), kind
        events = check_lines(now)
        assert [e["id"] for e in events] == list(range(1, number + 1))
        assert (events[-1]["v"], events[-1]["type"], events[-1]["at"]) == (1, kind, "2020-09-13T12:27:55Z")
        seen = now

    # Handing over again keeps the earlier events and counts on.
    bot.ok("handover")
    assert record_bytes(bot).startswith(seen)
    assert [(e["id"], e["type"]) for e in check_lines(record_bytes(bot))][-1] == (5, "handover")


# ------------------------------------- damaged records (data-model.md §3)

def test_an_incomplete_last_line_is_ignored_and_cut_off(bot):
    bot.ok("handover")
    complete = record_bytes(bot)
    stop = b'{"v":1,"id":2,"at":"2020-09-13T12:26:40Z","type":"stop","reason":"x"}'
    tails = [
        stop,  # valid JSON, but without its newline it was never written: still supervised
        b'{"v":1,"id":2,"ty',
        b'{"v":1,"reason":"\xe4',  # cut inside a character
    ]
    for tail in tails:
        bot.record_file().write_bytes(complete + tail)
        bot.ok("status")
        assert record_bytes(bot) == complete + tail, tail  # reading changes nothing
        assert wait(bot, "after the crash")["id"] == 2
        data = record_bytes(bot)
        assert data.startswith(complete), tail
        assert [e["type"] for e in check_lines(data)] == ["handover", "wait"], tail


def test_a_damaged_record_stops_every_command_and_stays_as_it_is(bot):
    bot.ok("handover")
    good = record_bytes(bot)
    first = json.loads(good.decode("utf-8"))

    def line(**changes) -> bytes:
        event = {"v": 1, "id": 2, "at": first["at"], "type": "stop", "reason": "x", **changes}
        return json.dumps({k: v for k, v in event.items() if v is not None}).encode("utf-8") + b"\n"

    damaged = {
        "not JSON": good + b"not json\n",
        "not an object": good + b"[1, 2]\n",
        "wrong v": good + line(v=2),
        "unknown type": good + line(type="mystery"),
        "missing id": good + line(id=None),
        "the same id twice": good + line(id=1),
        "ids going down": good + line(id=3, type="wait", until=UNTIL) + line(id=2),
        "not UTF-8": good + line().replace(b'"x"', b'"\xff"'),
        "damage before a good line": b"not json\n" + good,
    }
    commands = [
        ("status",),
        ("gate", "--spec", "001-alpha"),
        ("handover",),
        ("wait", "--until", UNTIL, "--reason", "usage"),
        ("stop", "--reason", "enough"),
    ]
    path = bot.record_file()
    for name, data in damaged.items():
        path.write_bytes(data)
        for command in commands:
            result = bot.run(*command)
            assert (result.code, result.out.get("reason")) == (3, "records-unreadable"), (name, command)
            assert path.read_bytes() == data, (name, command)


# ------------------------------------------- secret and private text (§3)

def test_free_text_with_a_secret_or_private_data_is_refused_whole(bot):
    bot.ok("handover")
    before = record_bytes(bot)
    values = {
        "secret": ["ghp_" + "a" * 30],
        "private": [
            "jane.doe" + "@" + "mail-host.org",
            "/" + "home" + "/someone/x",
            "C:" + "\\" + "Users" + "\\x",
            str(bot.source.resolve()),
        ],
    }
    for reason, found in values.items():
        for value in found:
            text = f"see {value} for this"
            commands = [
                ("wait", "--until", UNTIL, "--reason", text),
                ("stop", "--reason", text),
                ("ask", "--kind", "decision", "--spec", "001-alpha", "--background", text, "--option", "a",
                 "--option", "b", "--recommended", "1", "--scope", "technical"),
                ("ask", "--kind", "decision", "--spec", "001-alpha", "--background", "which", "--option", "a",
                 "--option", text, "--recommended", "1", "--scope", "technical"),
            ]
            for command in commands:
                result = bot.run(*command)
                assert (result.code, result.out.get("reason")) == (1, reason), (value, command[0])
                printed = json.dumps(result.out, ensure_ascii=False)
                assert value not in printed and json.dumps(value)[1:-1] not in printed, (value, command[0])
                assert record_bytes(bot) == before, (value, command[0])


# ------------------------------------------------------------------- the lock

# Holds an OS lock on the first byte of the file until its stdin closes.
LOCK_HOLDER = r"""
import os, sys
handle = open(sys.argv[1], "a+b")
if os.name == "nt":
    import msvcrt
    handle.seek(0)
    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
else:
    import fcntl
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
print("locked", flush=True)
sys.stdin.readline()
"""


@contextlib.contextmanager
def hold_lock(path: Path):
    holder = subprocess.Popen([sys.executable, "-c", LOCK_HOLDER, str(path)], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE)
    try:
        assert holder.stdout.readline().strip() == b"locked"
        yield
    finally:
        holder.communicate(timeout=30)


def test_writing_is_busy_while_another_process_holds_the_lock(bot):
    bot.ok("handover")
    before = record_bytes(bot)
    with hold_lock(bot.record_file().with_suffix(".lock")):
        bot.refused("busy", "wait", "--until", UNTIL, "--reason", "usage")
        bot.refused("busy", "stop", "--reason", "enough")
        assert bot.run("ask", "--kind", "decision", "--spec", "001-alpha", "--background", "which", "--option", "a",
                       "--option", "b", "--recommended", "1", "--scope", "technical").out["reason"] == "busy"
        # Reading takes no lock.
        bot.ok("status")
        assert bot.run("gate", "--spec", "001-alpha").out.get("reason") != "busy"
        assert record_bytes(bot) == before
    assert wait(bot, "usage")["id"] == 2


# ------------------------------------------------------------- the script itself

def test_the_script_declares_no_dependencies_and_imports_only_the_standard_library():
    source = SUPERVISE_PY.read_text(encoding="utf-8")
    assert "# dependencies = []" in source.splitlines()
    imported = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, f"relative import in line {node.lineno}"
            imported.add(node.module.split(".")[0])
    assert imported - sys.stdlib_module_names - {"__future__"} == set()
