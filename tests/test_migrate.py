"""Unit tests for the migration planner (no database needed)."""

import pytest

from app.core.migrate import DEFAULT_DIR, MigrationError, discover, pending, up_to


def write(directory, name, body="SELECT 1;"):
    (directory / name).write_text(body, encoding="utf-8")


def test_discover_sorts_by_version(tmp_path):
    write(tmp_path, "002_second.sql")
    write(tmp_path, "001_first.sql")

    found = discover(tmp_path)

    assert [m.version for m in found] == ["001", "002"]
    assert [m.name for m in found] == ["first", "second"]


def test_discover_rejects_bad_name(tmp_path):
    write(tmp_path, "1_missing_padding.sql")

    with pytest.raises(MigrationError, match="Bad migration file name"):
        discover(tmp_path)


def test_discover_rejects_duplicate_version(tmp_path):
    write(tmp_path, "001_a.sql")
    write(tmp_path, "001_b.sql")

    with pytest.raises(MigrationError, match="Duplicate version 001"):
        discover(tmp_path)


def test_discover_missing_directory(tmp_path):
    with pytest.raises(MigrationError, match="not found"):
        discover(tmp_path / "nope")


def test_pending_skips_applied(tmp_path):
    write(tmp_path, "001_a.sql")
    write(tmp_path, "002_b.sql")
    found = discover(tmp_path)

    todo = pending(found, {"001": found[0].checksum})

    assert [m.version for m in todo] == ["002"]


def test_pending_refuses_edited_applied_file(tmp_path):
    write(tmp_path, "001_a.sql", "SELECT 1;")
    original = discover(tmp_path)[0].checksum
    write(tmp_path, "001_a.sql", "SELECT 2;")

    with pytest.raises(MigrationError, match="edited after they ran"):
        pending(discover(tmp_path), {"001": original})


def test_up_to_limits_versions(tmp_path):
    for name in ("001_a.sql", "002_b.sql", "003_c.sql"):
        write(tmp_path, name)

    assert [m.version for m in up_to(discover(tmp_path), "002")] == ["001", "002"]


def test_up_to_unknown_version(tmp_path):
    write(tmp_path, "001_a.sql")

    with pytest.raises(MigrationError, match="No migration with version 009"):
        up_to(discover(tmp_path), "009")


def test_repo_migrations_are_valid():
    """The real database/migrations folder must always parse."""
    found = discover(DEFAULT_DIR)

    assert [m.version for m in found][:2] == ["001", "002"]


def test_pending_refuses_missing_applied_file(tmp_path):
    write(tmp_path, "002_b.sql")

    with pytest.raises(MigrationError, match="missing from the directory: 001"):
        pending(discover(tmp_path), {"001": "x"})


def test_pending_refuses_out_of_order_file(tmp_path):
    write(tmp_path, "001_a.sql")
    write(tmp_path, "002_b.sql")
    write(tmp_path, "003_c.sql")
    found = discover(tmp_path)
    applied = {m.version: m.checksum for m in found if m.version != "002"}

    with pytest.raises(MigrationError, match="older than the latest applied version 003"):
        pending(found, applied)


def test_pending_not_strict_only_lists(tmp_path):
    write(tmp_path, "002_b.sql")

    assert [m.version for m in pending(discover(tmp_path), {"001": "x"}, strict=False)] == ["002"]
