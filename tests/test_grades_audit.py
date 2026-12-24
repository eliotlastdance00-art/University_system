"""Grade writes must not fail while writing the audit log (issue #37).

aiomysql returns DECIMAL columns as decimal.Decimal; the grades module's own
audit writer passed them to json.dumps, so every create/update/delete of a
grade answered 500.
"""

import asyncio
import json
from datetime import datetime
from decimal import Decimal

from app.academic.grades.schemas import GradeCreate, GradeUpdate
from app.academic.grades.service import GradeService

TEACHER = {"id": 42, "sub": "42", "role": "teacher"}


def row(score="80.00"):
    """A grade row as aiomysql's DictCursor returns it."""
    return {
        "id": 1, "student_id": 613, "subject_id": 6, "assignment_id": None,
        "score": Decimal(score), "max_score": Decimal("100.00"), "weight": Decimal("1.00"),
        "comment": None, "created_by": 42,
        "created_at": datetime(2026, 12, 24, 12, 0), "updated_at": datetime(2026, 12, 24, 12, 0),
    }


class FakeGradeRepo:
    def __init__(self):
        self.current = row()

    async def teaches_student_subject(self, teacher_id, student_id, subject_id):
        return True  # ownership is tested in test_grades_ownership.py

    async def create(self, data, created_by):
        return 1

    async def get_by_id(self, grade_id):
        return self.current

    async def update(self, grade_id, updates):
        self.current = row(str(updates["score"]))

    async def delete(self, grade_id):
        self.current = None


class AuditCursor:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def execute(self, sql, params):
        self.conn.audit_rows.append(params)


class AuditConn:
    def __init__(self):
        self.audit_rows = []

    def cursor(self, *args):
        return AuditCursor(self)


def service():
    conn = AuditConn()
    s = GradeService(conn)
    s.grade_repo = FakeGradeRepo()
    return s, conn


def stored_json(conn):
    """old_value and new_value of the last audit row, parsed back."""
    params = conn.audit_rows[-1]
    return [json.loads(v) if v else None for v in params[4:6]]


def test_create_writes_audit_with_decimal_score():
    s, conn = service()
    created = asyncio.run(s.create_grade(GradeCreate(student_id=613, subject_id=6, score=80), TEACHER))
    assert created["id"] == 1
    old, new = stored_json(conn)
    assert old is None and new["score"] == "80.00"
    assert conn.audit_rows[-1][1] == "create"


def test_update_writes_old_and_new_values():
    s, conn = service()
    asyncio.run(s.update_grade(1, GradeUpdate(score=85), TEACHER))
    old, new = stored_json(conn)
    assert (old["score"], new["score"]) == ("80.00", "85.0")


def test_delete_writes_old_value():
    s, conn = service()
    asyncio.run(s.delete_grade(1, TEACHER))
    old, new = stored_json(conn)
    assert old["score"] == "80.00" and new is None
