"""The files of the agy plugin and the rules it shares with Claude (spec 017, research R1 and R2)."""

from __future__ import annotations

import json
import re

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
