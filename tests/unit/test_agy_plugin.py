"""The agy plugin: its files, the rules it shares with Claude, and the push guard (spec 017).

The guard's contract is specs/017-agy-settings/contracts/push-guard.md.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time

import pytest

from conftest import REPO_ROOT

PLUGIN = REPO_ROOT / "agy" / "plugins" / "agent-settings"
SHARED_RULES = REPO_ROOT / "claude" / "CLAUDE.md"


def test_plugin_json_describes_the_plugin():
    manifest = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "agent-settings"
    assert manifest["version"]
    assert manifest["description"]


def test_the_rules_are_not_stored_twice():
    # deploy.py creates rules/AGENTS.md from claude/CLAUDE.md.
    assert not (PLUGIN / "rules" / "AGENTS.md").exists()


def test_the_shared_rules_are_within_the_limits_of_agy():
    data = SHARED_RULES.read_bytes()
    # The size limit of one agy rule file.
    assert len(data) < 24_000
    # agy would expand @[label](path).
    assert re.search(r"@\[[^\]]*\]\([^)]*\)", data.decode("utf-8")) is None


# ------------------------------------------------------- US2: the push guard

WORKER = "1"
MAIN_AGENT = {"conversationId": "main", "rootConversationId": "main"}
SUBAGENT = {"conversationId": "child", "rootConversationId": "main"}


def guard_handler() -> dict:
    hooks = json.loads((PLUGIN / "hooks.json").read_text(encoding="utf-8"))
    return hooks["agent-settings-push-guard"]["PreToolUse"][0]["hooks"][0]


def payload(command: str, ids: dict = MAIN_AGENT, tool: str = "run_command", key: str = "CommandLine", **args) -> bytes:
    """What agy sends to a PreToolUse hook."""
    data = {
        "toolCall": {"id": "1", "name": tool, "args": {key: command, "Cwd": "/work", **args}},
        "stepIdx": 3,
        "hookEventName": "PreToolUse",
        "lastUserInput": "please git push",
        **ids,
    }
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


def run_guard(stdin: bytes, worker: str | None = None) -> dict:
    """Run the command of hooks.json the way agy does: the platform's shell, in the plugin's folder."""
    env = {name: value for name, value in os.environ.items() if name != "AGENT_SETTINGS_WORKER"}
    if worker is not None:
        env["AGENT_SETTINGS_WORKER"] = worker
    done = subprocess.run(guard_handler()["command"], shell=True, cwd=PLUGIN, env=env, input=stdin, capture_output=True)
    assert done.returncode == 0, done.stderr
    output = json.loads(done.stdout.decode("ascii"))
    # Never "allow": that would skip agy's own permission check.
    assert output == {} or (set(output) == {"decision", "reason"} and output["decision"] == "deny")
    return output


def test_hooks_json_matches_the_contract():
    assert json.loads((PLUGIN / "hooks.json").read_text(encoding="utf-8")) == {
        "agent-settings-push-guard": {
            "PreToolUse": [
                {
                    "matcher": "run_command|send_command_input",
                    "hooks": [
                        {"type": "command", "command": "uv run --quiet hooks/block_push.py", "timeout": 30}
                    ],
                }
            ]
        }
    }


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git push origin HEAD",
        "git.exe push",
        "GIT PUSH",
        "/usr/bin/git push",
        '& "C:\\Program Files\\Git\\cmd\\git.exe" push',
        "git -C path push",
        'git -C "my path" push',
        "git -c a=b push",
        "git -c push.default=current push",
        "git --git-dir x push",
        "git --git-dir=x --no-pager push",
        "cd x && git push",
        "git status\ngit push",
        "git \\\n  push",
        'bash -c "git push"',
        'bash -c "git -C \\"my path\\" push"',
        'git -C "C:\\my path\\" push origin "main"',
        'git -c "x.y=\\"a b\\"" push',
        'git -C "$(dirname "$PWD/a b")" push',
        "git -C $(dirname $(echo $PWD/x)) push",
        'bash -c "git -c \\"x.y=\\\\\\"a b\\\\\\"\\" push"',
        "git -C 'it'\\''s x' push",
        "git -C it\\'s push",
        "git -C $'it\\'s x' push",
        'git -C "`basename "$PWD/a b"`" push',
        'bash -c "git -C \\`basename \\"$PWD/a b\\"\\` push"',
        "grep 'x$' a; git -C 'it'\\''s x' push",
        "git -C 'C:\\my path\\' push origin 'main'",
        'git -C "`git push`" status',
        'git -C "$(git push)" status',
        'powershell -Command "git push"',
        "git send-pack origin main",
        "git subtree push --prefix=docs origin docs",
        "git subtree --prefix docs push origin docs",
        'git commit -m "explain git push"',
        "echo 推送; git push",
    ],
)
def test_a_worker_cannot_push(command):
    assert run_guard(payload(command), WORKER)["decision"] == "deny"


@pytest.mark.parametrize(
    "command",
    [
        "git stash push",
        "git --no-pager stash push",
        "git status",
        'git commit -m "push later"',
        "git -c push.default=current status",
        "git log origin/main..HEAD",
        'git -c "x.y=\\"a b\\"" status',
        'git -C "$(dirname "$PWD/a b")" stash push',
        "git -C 'it'\\''s x' stash push",
        "git -C $'it\\'s x' status",
        'git -C "`basename "$PWD/a b"`" stash push',
        "legit push",
        "./publish.sh",
    ],
)
def test_other_commands_of_a_worker_are_not_blocked(command):
    assert run_guard(payload(command), WORKER) == {}


@pytest.mark.parametrize(
    "worker, ids, denied",
    [
        ("1", MAIN_AGENT, True),
        ("1", SUBAGENT, True),
        ("1", {}, True),
        (None, SUBAGENT, True),
        ("0", SUBAGENT, True),
        (None, MAIN_AGENT, False),
        ("", MAIN_AGENT, False),
        ("0", MAIN_AGENT, False),
        (None, {}, False),
        (None, {"conversationId": "child"}, False),
        (None, {"rootConversationId": "main"}, False),
        (None, {"conversationId": "child", "rootConversationId": ""}, False),
    ],
)
def test_only_workers_are_blocked(worker, ids, denied):
    assert bool(run_guard(payload("git push", ids), worker)) is denied


def test_input_sent_to_a_running_command_is_checked():
    assert run_guard(payload("git push\n", tool="send_command_input", key="Input"), WORKER)["decision"] == "deny"


def test_descriptions_of_the_call_are_not_checked():
    assert run_guard(payload("git status", toolSummary="before git push", toolAction="git push"), WORKER) == {}


@pytest.mark.parametrize(
    "stdin",
    [b"", b"{not json", b"\xff\xfe", b"[]", b"{}", b'{"toolCall": null}', b'{"toolCall": {"args": "git push"}}'],
)
def test_unreadable_input_is_denied_only_for_a_known_worker(stdin):
    assert run_guard(stdin, WORKER)["decision"] == "deny"
    assert run_guard(stdin) == {}


def test_the_reason_explains_what_to_do_without_repeating_the_command():
    reason = run_guard(payload("git push https://user:hidden-value@example.invalid/x.git"), WORKER)["reason"]

    for part in (
        "A worker must not push",
        "commit your work and report back",
        "do not look for another way",
        "whoever dispatched you, or the main agent",
        "only mentions a push in its text, reword",
    ):
        assert part in reason
    assert "hidden-value" not in reason
    assert "example.invalid" not in reason


@pytest.mark.parametrize(
    "text",
    [
        'git -C "-C ' * 5000 + "git -c \\" * 5000,
        'git -C "\\"' * 5000,
        'git -C "$(' * 5000 + ')"' * 5000,
        "git -C 'it'\\''s x' " * 5000,
        "git -C $'\\' " * 5001,
        "git -C `\\`" * 5000,
        "git -C \\` \\\\` " * 5000,
    ],
    ids=[
        "options",
        "escaped-quotes",
        "nested-substitutions",
        "escaped-single-quotes",
        "ansi-c-quotes",
        "escaped-backticks",
        "backslashes-and-backticks",
    ],
)
def test_a_long_command_is_checked_quickly(text):
    # A hook that runs out of time does not block anything.
    started = time.monotonic()
    assert run_guard(payload(text + "; git push"), WORKER)["decision"] == "deny"
    assert run_guard(payload(text + "; git status"), WORKER) == {}
    assert time.monotonic() - started < guard_handler()["timeout"]
