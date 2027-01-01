# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Keep agy workers from pushing: a PreToolUse hook that denies commands containing a git push.

Reads the tool call as JSON from stdin and answers with JSON on stdout, always with exit code 0:
a "deny" decision when a worker tries to push, otherwise {} (agy's own permission check decides).
A worker is an agy started with AGENT_SETTINGS_WORKER=1, or a subagent of any agy conversation.

This is not the only check: agy lets the call through when a hook fails or times out, and a push
inside a script, a git alias or a command built from variables is not seen here. Whoever
dispatched the worker still has to verify that nothing was pushed.
"""

from __future__ import annotations

import json
import os
import re
import sys

# Descriptions of the call, not part of what is executed.
DESCRIPTIONS = {"toolSummary", "toolAction"}

REASON = (
    "A worker must not push. When the work is done, commit your work and report back; "
    "do not look for another way to push. If a push is needed, it is done by whoever dispatched you, "
    "or the main agent. If the command only mentions a push in its text, reword the text and try again."
)
REASON_UNREADABLE = "The push guard could not read its input, so this call was not checked. " + REASON

# A timeout lets the push through, so the parts below never backtrack: possessive quantifiers for single
# characters and atomic groups for the rest (possessive groups are unreliable before Python 3.11.5).

# Between words: spaces, quotes, line continuations, and commas after a quote (argument lists).
SEP = r"""(?>(?: [\s"'`^\\]++ | (?<=["']), )+)"""

# Between an option and its value: may close the option's quote, but leaves the value's opening quote.
GAP = r"""(?> \\?["'],\s*+ | (?:\\?["'])?+ [\s`^\\]++ )"""

# The end of a command word.
END = r"(?![\w.-])"

# One argument, with its quotes, escapes and $(...). "\ " is an escaped space, except before "push",
# where it is more likely the end of a Windows path. A comma between two quotes separates arguments.
VALUE = rf"""(?>(?:
    "[^"]*+"
    | '[^']*+'
    | \$\([^()]*+\)
    | \$
    | \\\s(?!push{END})
    | \\(?=\S)
    | (?<!["']),
    | ,(?!\\?["'])
    | [^\s"'\\,$]++
)+)"""


def options(with_value: str) -> str:
    """Zero or more options; the ones in with_value take the next argument as their value."""
    return rf"""(?>(?:
        {SEP}
        (?:
            (?:{with_value}) (?: ={VALUE}? | {GAP}{VALUE} )
            | -[\w-]++ (?: ={VALUE}? )?
        )
    )*)"""


GIT_OPTIONS = options("-C|-c|--git-dir|--work-tree|--namespace|--super-prefix|--config-env|--attr-source")
SUBTREE_OPTIONS = options("-P|--prefix|-m|--message|-b|--branch|--annotate|--onto")

PUSH = re.compile(
    rf"""
    (?<![\w.-]) git (?:\.(?:exe|cmd))?
    {GIT_OPTIONS} {SEP}
    (?: push | send-pack | subtree {SUBTREE_OPTIONS} {SEP} push )
    {END}
    """,
    re.IGNORECASE | re.VERBOSE,
)


def has_push(args: dict) -> bool:
    """Check every text in the arguments, at any depth, except the descriptions."""
    pending: list = [args]
    while pending:
        value = pending.pop()
        if isinstance(value, str):
            if PUSH.search(value):
                return True
        elif isinstance(value, dict):
            pending.extend(item for key, item in value.items() if key not in DESCRIPTIONS)
        elif isinstance(value, list):
            pending.extend(value)
    return False


def is_subagent(data: dict) -> bool:
    """The main agent's conversation is the root conversation; a subagent has its own."""
    own, root = data.get("conversationId"), data.get("rootConversationId")
    return isinstance(own, str) and isinstance(root, str) and bool(own and root) and own != root


def deny(reason: str) -> dict:
    return {"decision": "deny", "reason": reason}


def decide(stdin: bytes, known_worker: bool) -> dict:
    try:
        data = json.loads(stdin.decode("utf-8"))
        args = data["toolCall"]["args"]
        if not isinstance(args, dict):
            raise TypeError("toolCall.args is not an object")
    except Exception:  # including RecursionError: whatever is wrong, a known worker must not get through
        return deny(REASON_UNREADABLE) if known_worker else {}
    if (known_worker or is_subagent(data)) and has_push(args):
        return deny(REASON)
    return {}


def main() -> int:
    known_worker = os.environ.get("AGENT_SETTINGS_WORKER") == "1"
    # json.dumps writes ASCII only, so the encoding of the Windows console does not matter.
    print(json.dumps(decide(sys.stdin.buffer.read(), known_worker)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
