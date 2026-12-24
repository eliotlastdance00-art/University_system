"""Ownership checks (issue #35).

A teacher may act only on lessons and sections they teach; an admin on all.
A student may read only their own attendance.
"""

import asyncio

import pytest

from app.academic.attendance.exceptions import (
    AttendanceNotFoundError,
    NotLessonOwnerError,
    NotOwnAttendanceError,
)
from app.academic.attendance.schemas import AttendanceBulkCreate, AttendanceUpdate
from app.academic.attendance.service import AttendanceService
from app.academic.sections.exceptions import NotSectionTeacherError
from app.academic.sections.service import SectionService

ADMIN = {"id": 5540, "sub": "5540", "role": "admin"}
DEAN = {"id": 5, "sub": "5", "role": "dean"}
OWNER = {"id": 42, "sub": "42", "role": "teacher"}
OTHER_TEACHER = {"id": 41, "sub": "41", "role": "teacher"}
STUDENT = {"id": 441, "sub": "441", "role": "student"}

LESSON, ATTENDANCE, STUDENT_IN_LESSON = 3, 7, 613


class FakeAttendanceRepo:
    """Lesson 3 belongs to teacher 42; attendance 7 is in lesson 3."""

    async def is_lesson_owner(self, lesson_id, user_id):
        return lesson_id == LESSON and user_id == OWNER["id"]

    async def get_lesson_id(self, attendance_id):
        return LESSON if attendance_id == ATTENDANCE else None

    async def get_students_by_lesson(self, lesson_id):
        return [{"student_id": STUDENT_IN_LESSON}]

    async def get_by_lesson(self, lesson_id):
        return [{"id": ATTENDANCE, "lesson_id": lesson_id}]

    async def get_lesson_stats(self, lesson_id):
        return {"total": 1}

    async def bulk_create(self, lesson_id, records):
        return records

    async def update(self, id, status):
        return {"id": id, "status": status}

    async def get_by_student(self, student_id):
        return [{"student_id": student_id}]

    async def get_student_stats(self, student_id):
        return {"total": 1}


def attendance_service():
    service = AttendanceService(conn=None)
    service.repo = FakeAttendanceRepo()
    return service


BULK = AttendanceBulkCreate(records=[{"student_id": STUDENT_IN_LESSON, "status": "absent"}])
UPDATE = AttendanceUpdate(status="absent")

LESSON_CALLS = {
    "get_students": lambda s, u: s.get_students(LESSON, u),
    "bulk_create": lambda s, u: s.bulk_create(LESSON, BULK, u),
    "get_by_lesson": lambda s, u: s.get_by_lesson(LESSON, u),
    "get_lesson_stats": lambda s, u: s.get_lesson_stats(LESSON, u),
    "update": lambda s, u: s.update(ATTENDANCE, UPDATE, u),
}


@pytest.mark.parametrize("call", LESSON_CALLS.values(), ids=LESSON_CALLS.keys())
def test_other_teacher_is_refused(call):
    with pytest.raises(NotLessonOwnerError):
        asyncio.run(call(attendance_service(), OTHER_TEACHER))


@pytest.mark.parametrize("call", LESSON_CALLS.values(), ids=LESSON_CALLS.keys())
@pytest.mark.parametrize("user", [OWNER, ADMIN], ids=["owner", "admin"])
def test_owner_and_admin_are_allowed(call, user):
    assert asyncio.run(call(attendance_service(), user))


def test_update_of_missing_attendance_is_404_before_ownership():
    with pytest.raises(AttendanceNotFoundError):
        asyncio.run(attendance_service().update(999, UPDATE, OTHER_TEACHER))


STUDENT_CALLS = {
    "get_by_student": lambda s, sid, u: s.get_by_student(sid, u),
    "get_student_stats": lambda s, sid, u: s.get_student_stats(sid, u),
}


@pytest.mark.parametrize("call", STUDENT_CALLS.values(), ids=STUDENT_CALLS.keys())
def test_student_cannot_read_another_student(call):
    with pytest.raises(NotOwnAttendanceError):
        asyncio.run(call(attendance_service(), 442, STUDENT))


@pytest.mark.parametrize("call", STUDENT_CALLS.values(), ids=STUDENT_CALLS.keys())
@pytest.mark.parametrize(("student_id", "user"), [(441, STUDENT), (442, ADMIN)], ids=["own", "admin"])
def test_student_reads_own_and_admin_reads_any(call, student_id, user):
    assert asyncio.run(call(attendance_service(), student_id, user))


# ── Section students ──

class FakeSectionRepo:
    """Teacher 41 teaches section 1 only."""

    async def get_section_by_id(self, id):
        return {"id": id}

    async def teaches_section(self, user_id, section_id):
        return user_id == 41 and section_id == 1

    async def get_section_students(self, id):
        return [{"id": 441}]


def section_service():
    service = SectionService(conn=None)
    service.repo = FakeSectionRepo()
    return service


def test_teacher_cannot_list_students_of_a_section_they_do_not_teach():
    with pytest.raises(NotSectionTeacherError):
        asyncio.run(section_service().get_section_student(11, OTHER_TEACHER))


@pytest.mark.parametrize(
    ("section_id", "user"),
    [(1, OTHER_TEACHER), (11, ADMIN), (11, DEAN)],
    ids=["own-section", "admin", "dean"],
)
def test_section_students_allowed(section_id, user):
    assert asyncio.run(section_service().get_section_student(section_id, user))


# ── The real repository queries (cursor-level fake) ──

from app.academic.attendance.repository import AttendanceRepository  # noqa: E402
from app.academic.sections.repository import SectionRepository  # noqa: E402


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def execute(self, sql, params):
        self.conn.executed.append((" ".join(sql.split()), params))

    async def fetchone(self):
        return self.conn.row


class FakeConn:
    def __init__(self, row):
        self.row = row
        self.executed = []

    def cursor(self, *args):
        return FakeCursor(self)


@pytest.mark.parametrize(("row", "expected"), [((3,), 3), (None, None)])
def test_get_lesson_id_query(row, expected):
    conn = FakeConn(row)
    assert asyncio.run(AttendanceRepository(conn).get_lesson_id(7)) == expected
    assert conn.executed == [("SELECT lesson_id FROM attendance WHERE id = %s", (7,))]


@pytest.mark.parametrize(("row", "expected"), [((1,), True), (None, False)])
def test_teaches_section_query(row, expected):
    conn = FakeConn(row)
    assert asyncio.run(SectionRepository(conn).teaches_section(41, 11)) is expected
    assert conn.executed == [(
        "SELECT 1 FROM subject_assignments WHERE user_id = %s AND section_id = %s LIMIT 1",
        (41, 11),
    )]
