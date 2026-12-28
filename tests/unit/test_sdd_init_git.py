"""sdd-init creating the git repository and its initial commit.

Contracts: specs/013-sdd-init-git/contracts/cli.md and data-model.md. git is the
real one; only the official tool and the version lookup are replaced.
"""

from __future__ import annotations

import json

import pytest

RECORD = ".specify/sdd-init.json"

# ================================================================== record


def plain_record(sdd_init, **changes):
    entry = sdd_init.Entry(".specify/templates/a.md", "a" * 64, "speckit")
    return sdd_init.Record("complete", "1.2.3", [entry], [".specify"], **changes)


def test_repository_created_is_written_after_created_dirs_and_read_back(sdd_init, tmp_path):
    sdd_init.write_record(tmp_path, plain_record(sdd_init, repository_created=True))

    data = json.loads((tmp_path / RECORD).read_bytes().decode("utf-8"))
    assert data["schema"] == 1
    assert data["repository_created"] is True
    assert list(data)[-2:] == ["created_dirs", "repository_created"]
    assert sdd_init.load_record(tmp_path).repository_created is True


@pytest.mark.parametrize("value", [None, False])
def test_a_record_without_the_field_is_rewritten_with_the_same_bytes(sdd_init, tmp_path, value):
    sdd_init.write_record(tmp_path, plain_record(sdd_init))
    before = (tmp_path / RECORD).read_bytes()
    assert b"repository_created" not in before
    if value is False:
        data = json.loads(before)
        data["repository_created"] = False
        (tmp_path / RECORD).write_bytes(json.dumps(data).encode("utf-8"))

    record = sdd_init.load_record(tmp_path)
    sdd_init.write_record(tmp_path, record)

    assert record.repository_created is False
    assert (tmp_path / RECORD).read_bytes() == before


@pytest.mark.parametrize("value", ["true", 1, 0, None, []])
def test_a_repository_created_that_is_not_a_boolean_is_unreadable(sdd_init, tmp_path, value):
    sdd_init.write_record(tmp_path, plain_record(sdd_init))
    data = json.loads((tmp_path / RECORD).read_bytes())
    data["repository_created"] = value
    (tmp_path / RECORD).write_bytes(json.dumps(data).encode("utf-8"))

    with pytest.raises(sdd_init.InvalidRecord) as caught:
        sdd_init.load_record(tmp_path)

    assert caught.value.kind == "unreadable"
