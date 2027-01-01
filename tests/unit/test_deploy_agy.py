"""Unit tests for the agy part of tools/deploy.py (spec 017)."""

from __future__ import annotations

import json

from conftest import DEFAULT_AGY_SOURCE, DEFAULT_SOURCE, snapshot, write_tree

PREFIX = "~/.gemini/config/"
PLUGIN = "plugins/agent-settings"
RULES = f"{PLUGIN}/rules/AGENTS.md"
SKIPPED = "skipped   agy (no agy command on PATH; install agy, then run this again)"
UP_TO_DATE = "Already up to date."

# Every file deployed to agy, relative to the target folder. The rules are the shared preferences.
AGY_FILES = {
    **{f"plugins/{rel}": content.encode("utf-8") for rel, content in DEFAULT_AGY_SOURCE.items()},
    RULES: DEFAULT_SOURCE["CLAUDE.md"].encode("utf-8"),
}


def agy_manifest(env) -> dict:
    path = env.agy_state / "manifest.json"
    assert path.is_file(), "agy has no install record"
    return json.loads(path.read_text(encoding="utf-8"))


def deployed_to_agy(env) -> dict:
    """The files below the agy target, without folders and the install record."""
    return {
        rel: content
        for rel, content in snapshot(env.agy_target).items()
        if not rel.endswith("/") and not rel.startswith(".agent-settings/")
    }


def install_both(env) -> None:
    env.install_agy()
    code, out = env.run()
    assert code == 0, out
    assert deployed_to_agy(env) == AGY_FILES


# ------------------------------------------------------- US1: install and update


def test_install_deploys_both_parts(env):
    env.install_agy()

    code, out = env.run()

    assert code == 0
    for rel, content in DEFAULT_SOURCE.items():
        assert (env.target / rel).read_bytes() == content.encode("utf-8")
    assert deployed_to_agy(env) == AGY_FILES
    assert (env.agy_target / RULES).read_bytes() == (env.source / "CLAUDE.md").read_bytes()
    record = agy_manifest(env)
    assert record["status"] == "complete"
    assert sorted(e["path"] for e in record["entries"]) == sorted(AGY_FILES)
    claude_record = json.loads((env.state / "manifest.json").read_text(encoding="utf-8"))
    assert sorted(e["path"] for e in claude_record["entries"]) == sorted(DEFAULT_SOURCE)


def test_output_has_the_agy_prefix_and_one_summary(env):
    env.install_agy()

    code, out = env.run()

    assert code == 0
    created = sorted(line.split()[1] for line in env.lines(out, "created"))
    assert created == sorted([*DEFAULT_SOURCE, *(PREFIX + rel for rel in AGY_FILES)])
    assert env.lines(out, "skipped") == []
    total = len(DEFAULT_SOURCE) + len(AGY_FILES)
    assert env.lines(out, "Installed:") == [f"Installed: {total} created."]
    assert out.splitlines()[-1] == f"Installed: {total} created."
    assert str(env.home) not in out
    assert "\\" not in out


def test_changed_preferences_update_both_parts(env):
    install_both(env)
    write_tree(env.source, {"CLAUDE.md": "# Changed 偏好\r\n"})

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == ["updated   CLAUDE.md", f"updated   {PREFIX}{RULES}", "Installed: 2 updated."]
    expected = "# Changed 偏好\r\n".encode("utf-8")
    assert (env.target / "CLAUDE.md").read_bytes() == expected
    assert deployed_to_agy(env) == {**AGY_FILES, RULES: expected}


def test_repeated_runs_change_nothing(env):
    install_both(env)
    before = snapshot(env.home, with_mtime=True)

    for _ in range(3):
        code, out = env.run()
        assert code == 0
        assert out.splitlines() == [UP_TO_DATE]

    assert snapshot(env.home, with_mtime=True) == before


def test_existing_agy_files_are_left_alone(env):
    existing = {
        ".gemini/GEMINI.md": "my rules\n",
        ".gemini/config/hooks.json": '{"mine": {}}\n',
        ".gemini/config/AGENTS.md": "my agents\n",
        ".gemini/config/config.json": '{"mine": true}\n',
        ".gemini/config/plugins/other/plugin.json": '{"name": "other"}\n',
        ".gemini/config/plugins/other/rules/AGENTS.md": "other rules\n",
    }
    write_tree(env.home, existing)

    def existing_now() -> dict:
        files = snapshot(env.home, with_mtime=True)
        return {rel: files.get(rel) for rel in existing}

    before = existing_now()
    env.install_agy()

    code, out = env.run()

    assert code == 0, out
    assert (env.agy_target / RULES).is_file()
    assert existing_now() == before

    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})
    write_tree(env.agy_source, {"agent-settings/hooks.json": '{"changed": {}}\n'})
    code, out = env.run()

    assert code == 0, out
    assert (env.agy_target / RULES).read_bytes() == b"# Changed\n"
    assert (env.agy_target / PLUGIN / "hooks.json").read_bytes() == b'{"changed": {}}\n'
    assert existing_now() == before


# ------------------------------------------------------- US1: without agy


def test_without_agy_only_claude_is_installed(env):
    code, out = env.run()

    assert code == 0
    for rel, content in DEFAULT_SOURCE.items():
        assert (env.target / rel).read_bytes() == content.encode("utf-8")
    assert not (env.home / ".gemini").exists()
    assert env.lines(out, "skipped") == [SKIPPED]
    assert out.splitlines()[-1] == f"Installed: {len(DEFAULT_SOURCE)} created."


def test_repeated_runs_without_agy_still_say_it_was_skipped(env):
    assert env.run()[0] == 0
    before = snapshot(env.home, with_mtime=True)

    code, out = env.run()

    assert code == 0
    assert out.splitlines() == [SKIPPED, UP_TO_DATE]
    assert snapshot(env.home, with_mtime=True) == before


def test_agy_installed_later_is_added_by_the_next_run(env):
    assert env.run()[0] == 0
    claude = snapshot(env.target, with_mtime=True)
    env.install_agy()

    code, out = env.run()

    assert code == 0
    assert deployed_to_agy(env) == AGY_FILES
    assert sorted(line.split()[1] for line in env.lines(out, "created")) == sorted(PREFIX + rel for rel in AGY_FILES)
    assert env.lines(out, "skipped") == []
    assert out.splitlines()[-1] == f"Installed: {len(AGY_FILES)} created."
    assert snapshot(env.target, with_mtime=True) == claude


def test_deployed_files_stay_when_agy_is_gone(env):
    install_both(env)
    before = snapshot(env.agy_target, with_mtime=True)
    env.uninstall_agy()
    write_tree(env.source, {"CLAUDE.md": "# Changed\n"})
    (env.agy_source / "agent-settings" / "hooks.json").unlink()

    code, out = env.run()

    assert code == 0
    assert out.splitlines()[-1] == "Installed: 1 updated."
    assert env.lines(out, "skipped") == [SKIPPED]
    assert env.lines(out, "updated") == ["updated   CLAUDE.md"]
    assert env.lines(out, "deleted") == []
    assert snapshot(env.agy_target, with_mtime=True) == before


# ------------------------------------------------------- US1: interrupted and invalid


def test_interrupted_agy_part_is_completed(env):
    install_both(env)
    write_tree(env.source, {"CLAUDE.md": "# v2\n"})
    write_tree(env.agy_source, {"agent-settings/plugin.json": '{"name": "v2"}\n'})
    # Claude is complete; agy stopped after the journal and its first file were written.
    env.uninstall_agy()
    assert env.run()[0] == 0
    env.install_agy()
    changed = {f"{PLUGIN}/plugin.json": b'{"name": "v2"}\n', RULES: b"# v2\n"}
    data = agy_manifest(env)
    data["status"] = "applying"
    for entry in data["entries"]:
        if entry["path"] in changed:
            entry["previous"] = entry["sha256"]
            entry["sha256"] = env.deploy.sha256_bytes(changed[entry["path"]])
    (env.agy_state / "manifest.json").write_bytes(json.dumps(data).encode("utf-8"))
    write_tree(env.agy_target, {f"{PLUGIN}/plugin.json": changed[f"{PLUGIN}/plugin.json"]})
    claude = snapshot(env.target, with_mtime=True)

    code, out = env.run()

    assert code == 0
    assert env.lines(out, "conflict") == []
    assert deployed_to_agy(env) == {**AGY_FILES, **changed}
    record = agy_manifest(env)
    assert record["status"] == "complete"
    assert all("previous" not in e for e in record["entries"])
    assert snapshot(env.target, with_mtime=True) == claude
    assert env.run()[1].splitlines() == [UP_TO_DATE]


def test_rules_in_the_agy_source_stop_the_install(env):
    # The rules come from the shared preferences; a second source for the same file is an error.
    write_tree(env.agy_source, {"agent-settings/rules/AGENTS.md": "a second source\n"})
    env.install_agy()

    code, _ = env.run()

    assert code == 1
    assert snapshot(env.home) == {}
