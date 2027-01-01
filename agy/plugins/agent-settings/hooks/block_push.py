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
from collections.abc import Iterator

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


def compiled(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE | re.VERBOSE)


def option(with_value: str) -> re.Pattern[str]:
    """One option; the ones in with_value take the next argument as their value."""
    return compiled(
        rf"""
        {SEP}
        (?>
            (?:{with_value}) (?: ={VALUE}? | {GAP}{VALUE} )
            | -[\w-]++ (?: ={VALUE}? )?
        )
        """
    )


GIT = compiled(r"(?<![\w.-]) git (?:\.(?:exe|cmd))?")
GIT_OPTION = option("-C|-c|--git-dir|--work-tree|--namespace|--super-prefix|--config-env|--attr-source")
GIT_PUSH = compiled(rf"{SEP} (?: push | send-pack ) {END}")
SUBTREE = compiled(rf"{SEP} subtree")
SUBTREE_OPTION = option("-P|--prefix|-m|--message|-b|--branch|--annotate|--onto")
SUBTREE_PUSH = compiled(rf"{SEP} push {END}")


def skip_options(pattern: re.Pattern[str], text: str, position: int, seen: set[int]) -> int | None:
    """The end of the options at position, or None when an earlier call already went through here.

    What follows a position does not depend on how it was reached. Without seen, every "git" in a long text would
    go through all the options after it again.
    """
    while position not in seen:
        seen.add(position)
        match = pattern.match(text, position)
        if match is None:
            return position
        position = match.end()
    return None


def reading_has_push(text: str) -> bool:
    """git, its options, then push, send-pack or subtree push."""
    seen: set[int] = set()
    seen_subtree: set[int] = set()
    for git in GIT.finditer(text):
        end = skip_options(GIT_OPTION, text, git.end(), seen)
        if end is None:
            continue
        if GIT_PUSH.match(text, end):
            return True
        if subtree := SUBTREE.match(text, end):
            end = skip_options(SUBTREE_OPTION, text, subtree.end(), seen_subtree)
            if end is not None and SUBTREE_PUSH.match(text, end):
                return True
    return False


# These patterns cannot follow nesting, so the text is also checked in simplified readings. Each reading is checked before it
# is simplified further, so a push inside the removed part is still seen. The limits keep the time short.
INNERMOST_PARENTHESES = re.compile(r"\$?\([^()]*+\)")
ESCAPED = re.compile(r"""\\(["\\])""")
# Quotes that VALUE cannot follow: $'...' with its escapes, `...`, and \' outside quotes ('it'\''s').
# A "$" inside a word, as in 'x$', does not open $'...'. An escaped backtick belongs to a nested shell.
SHELL_QUOTES = compiled(
    r"""
    (?<![^\s=]) \$' (?> (?: [^'\\]++ | \\[\s\S] )* ) '
    | (?<!\\) ` (?> (?: [^`\\]++ | \\[\s\S] )* ) `
    | \\` [^`]*+ `
    | \\'
    """
)
MAX_PARENTHESES = 10
MAX_ESCAPES = 3


def readings(text: str) -> Iterator[str]:
    """The text itself, then without its $(...), innermost first; then the same without SHELL_QUOTES.

    "$" stands for the removed part. The text with its quotes comes first because they can be misread: \\' also ends
    a Windows path in single quotes, and a backtick is an escape in PowerShell.
    """
    without_quotes, count = SHELL_QUOTES.subn("$", text)
    for reading in (text, without_quotes) if count else (text,):
        yield reading
        for _ in range(MAX_PARENTHESES):
            reading, removed = INNERMOST_PARENTHESES.subn("$", reading)
            if not removed:
                break
            yield reading


def text_has_push(text: str) -> bool:
    """Shells disagree on \\" inside double quotes: it ends a Windows path, or it is a quote in the value. Check both,
    then do the same for the text a nested shell would get (bash -c "...")."""
    for _ in range(MAX_ESCAPES):
        if any(reading_has_push(reading) for reading in readings(text)):
            return True
        without_escapes, count = ESCAPED.subn("$", text)
        if not count:
            return False
        if any(reading_has_push(reading) for reading in readings(without_escapes)):
            return True
        text = ESCAPED.sub(r"\1", text)
    return False


def has_push(args: dict) -> bool:
    """Check every text in the arguments, at any depth, except the descriptions."""
    pending: list = [args]
    while pending:
        value = pending.pop()
        if isinstance(value, str):
            if text_has_push(value):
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
