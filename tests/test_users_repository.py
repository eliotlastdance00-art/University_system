"""UsersRepository.assign_role turns a duplicate-key error into a 409."""

import asyncio

import pytest
from aiomysql import IntegrityError

from app.users.exceptions import RoleAlreadyAssignedError
from app.users.repository import UsersRepository


class FakeCursor:
    def __init__(self, error):
        self.error = error

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def execute(self, sql, params):
        if self.error:
            raise self.error


class FakeConn:
    def __init__(self, error=None):
        self.error = error

    def cursor(self, *args):
        return FakeCursor(self.error)


def test_duplicate_role_becomes_role_already_assigned():
    duplicate = IntegrityError(1062, "Duplicate entry '7-7' for key 'uq_user_roles_user_role'")
    repo = UsersRepository(FakeConn(duplicate))
    with pytest.raises(RoleAlreadyAssignedError):
        asyncio.run(repo.assign_role(7, 7))


def test_other_integrity_errors_are_not_hidden():
    missing_fk = IntegrityError(1452, "Cannot add or update a child row")
    repo = UsersRepository(FakeConn(missing_fk))
    with pytest.raises(IntegrityError):
        asyncio.run(repo.assign_role(999999, 7))


def test_insert_without_error_passes():
    asyncio.run(UsersRepository(FakeConn()).assign_role(7, 7))
