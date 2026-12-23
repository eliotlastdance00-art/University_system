"""Versioned SQL migration runner.

Migrations are plain SQL files in ``database/migrations`` named
``NNN_short_name.sql`` (for example ``003_add_semesters.sql``). They run in
version order, and every applied version is recorded in the
``schema_migrations`` table together with a SHA-256 checksum of the file.

Usage::

    python -m app.core.migrate status          # show applied / pending
    python -m app.core.migrate up              # apply every pending migration
    python -m app.core.migrate baseline 002    # record 001..002 as applied
                                               # without running them

``baseline`` is for a database that already has the schema (the live
database the baseline was dumped from): it records the versions so that
``up`` only runs what comes after them.

Rules:
- Never edit a migration that has been applied anywhere: add a new one.
  ``up`` refuses to run when an applied file's checksum has changed.
- MySQL commits DDL statements implicitly, so a migration that fails
  halfway is not rolled back. Keep each migration small.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DIR = Path(__file__).resolve().parents[2] / "database" / "migrations"
FILENAME_RE = re.compile(r"^(?P<version>\d{3})_(?P<name>[a-z0-9_]+)\.sql$")
LOCK_NAME = "schema_migrations"
LOCK_TIMEOUT_SECONDS = 30

CREATE_TABLE_SQL = """
CREATE TABLE schema_migrations (
    version    VARCHAR(20)  NOT NULL,
    name       VARCHAR(200) NOT NULL,
    checksum   CHAR(64)     NOT NULL,
    applied_at TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
"""


class MigrationError(Exception):
    """Raised when migrations cannot be planned or applied safely."""


@dataclass(frozen=True)
class Migration:
    version: str
    name: str
    path: Path
    checksum: str


def discover(directory: Path) -> list[Migration]:
    """Return the migration files in ``directory``, sorted by version."""
    if not directory.is_dir():
        raise MigrationError(f"Migrations directory not found: {directory}")

    migrations: dict[str, Migration] = {}
    for path in sorted(directory.glob("*.sql")):
        match = FILENAME_RE.match(path.name)
        if not match:
            raise MigrationError(
                f"Bad migration file name '{path.name}': expected NNN_name.sql"
            )
        version = match["version"]
        if version in migrations:
            raise MigrationError(
                f"Duplicate version {version}: {migrations[version].path.name} "
                f"and {path.name}"
            )
        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        migrations[version] = Migration(version, match["name"], path, checksum)

    return [migrations[v] for v in sorted(migrations)]


def pending(
    migrations: list[Migration], applied: dict[str, str], *, strict: bool = True
) -> list[Migration]:
    """Return the migrations still to run.

    ``applied`` maps version -> checksum as stored in ``schema_migrations``.
    With ``strict`` (used by ``up`` and ``baseline``) it raises when the
    history on disk no longer matches the database:
    - an applied file was edited afterwards,
    - an applied file is missing from the directory,
    - a pending file has a lower version than an applied one (out of order).
    """
    todo = [m for m in migrations if m.version not in applied]
    if not strict:
        return todo

    on_disk = {m.version for m in migrations}
    problems = []

    changed = [
        m.path.name
        for m in migrations
        if m.version in applied and applied[m.version] != m.checksum
    ]
    if changed:
        problems.append(
            "edited after they ran: " + ", ".join(changed)
            + " (restore them and put the change in a new migration)"
        )

    missing = sorted(set(applied) - on_disk)
    if missing:
        problems.append("applied but missing from the directory: " + ", ".join(missing))

    if applied:
        latest = max(applied)
        late = [m.path.name for m in todo if m.version < latest]
        if late:
            problems.append(
                f"older than the latest applied version {latest}: " + ", ".join(late)
                + " (give them a version above it)"
            )

    if problems:
        raise MigrationError("Migration history mismatch: " + "; ".join(problems))
    return todo


def up_to(migrations: list[Migration], version: str) -> list[Migration]:
    """Return the migrations with a version <= ``version``."""
    if version not in {m.version for m in migrations}:
        raise MigrationError(f"No migration with version {version}")
    return [m for m in migrations if m.version <= version]


# ── Database side ────────────────────────────────────────────────────────────


async def _connect():
    import aiomysql
    from pymysql.constants import CLIENT

    from app.core.config import settings

    return await aiomysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        db=settings.DB_NAME,
        autocommit=True,
        client_flag=CLIENT.MULTI_STATEMENTS,
    )


async def _applied(cur, *, create: bool) -> dict[str, str]:
    """Read applied versions. Creates the table only when ``create`` is set,
    so that ``status`` never writes to the database."""
    await cur.execute("SHOW TABLES LIKE 'schema_migrations'")
    if not await cur.fetchone():
        if not create:
            return {}
        await cur.execute(CREATE_TABLE_SQL)
    await cur.execute("SELECT version, checksum FROM schema_migrations")
    return {version: checksum for version, checksum in await cur.fetchall()}


async def _record(cur, migration: Migration) -> None:
    await cur.execute(
        "INSERT INTO schema_migrations (version, name, checksum) VALUES (%s, %s, %s)",
        (migration.version, migration.name, migration.checksum),
    )


async def _run_sql(cur, sql: str) -> None:
    await cur.execute(sql)
    while await cur.nextset():
        pass


async def run(command: str, directory: Path, version: str | None = None) -> int:
    migrations = discover(directory)
    conn = await _connect()
    try:
        async with conn.cursor() as cur:
            await cur.execute("SELECT GET_LOCK(%s, %s)", (LOCK_NAME, LOCK_TIMEOUT_SECONDS))
            (locked,) = await cur.fetchone()
            if locked != 1:
                raise MigrationError("Another migration run holds the lock")
            try:
                applied = await _applied(cur, create=command != "status")
                todo = pending(migrations, applied, strict=command != "status")

                if command == "status":
                    for m in migrations:
                        state = "applied" if m.version in applied else "pending"
                        print(f"{m.version}  {state:8}  {m.path.name}")
                    unknown = sorted(set(applied) - {m.version for m in migrations})
                    for v in unknown:
                        print(f"{v}  applied   (file missing)")
                    return 0

                if command == "baseline":
                    targets = [m for m in up_to(migrations, version) if m in todo]
                    for m in targets:
                        await _record(cur, m)
                        print(f"baselined {m.path.name}")
                    print(f"{len(targets)} migration(s) recorded without running")
                    return 0

                for m in todo:
                    print(f"applying {m.path.name} ...", flush=True)
                    await _run_sql(cur, m.path.read_text(encoding="utf-8"))
                    await _record(cur, m)
                print(f"{len(todo)} migration(s) applied")
                return 0
            finally:
                await cur.execute("SELECT RELEASE_LOCK(%s)", (LOCK_NAME,))
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.core.migrate")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="show applied and pending migrations")
    sub.add_parser("up", help="apply pending migrations")
    base = sub.add_parser("baseline", help="record migrations as applied without running them")
    base.add_argument("version", help="last version to record, e.g. 002")
    parser.add_argument(
        "--dir",
        type=Path,
        default=Path(os.environ.get("MIGRATIONS_DIR", DEFAULT_DIR)),
        help="migrations directory (default: database/migrations)",
    )
    args = parser.parse_args(argv)

    try:
        return asyncio.run(run(args.command, args.dir, getattr(args, "version", None)))
    except MigrationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
