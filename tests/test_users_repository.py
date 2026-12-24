"""UsersRepository.assign_role turns a duplicate-key error into a 409."""

import asyncio

import pytest
from aiomysql import IntegrityError

from app.users.exceptions import RoleAlreadyAssignedError
from app.users.repository import UsersRepository


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def execute(self, sql, params):
        self.conn.executed.append((sql, params))
        if self.conn.error:
            raise self.conn.error


class FakeConn:
    def __init__(self, error=None):
        self.error = error
        self.executed = []

    def cursor(self, *args):
        return FakeCursor(self)


def test_duplicate_role_becomes_role_already_assigned():
    duplicate = IntegrityError(1062, "Duplicate entry '7-7' for key 'uq_user_roles_user_role'")
    repo = UsersRepository(FakeConn(duplicate))
    with pytest.raises(RoleAlreadyAssignedError):
        asyncio.run(repo.assign_role(7, 7))


def test_other_integrity_errors_are_not_hidden():
    missing_fk = IntegrityError(1452, "Cannot add or update a child row")
    repo = UsersRepository(FakeConn(missing_fk))
    with pytest.raises(IntegrityError) as caught:
        asyncio.run(repo.assign_role(999999, 7))
    assert caught.value is missing_fk


def test_insert_runs_with_user_and_role():
    conn = FakeConn()
    asyncio.run(UsersRepository(conn).assign_role(7, 6))
    assert conn.executed == [
        ("INSERT INTO user_roles(user_id,role_id) VALUES (%s,%s)", (7, 6))
    ]
