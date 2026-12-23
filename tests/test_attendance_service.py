"""AttendanceService.bulk_create only accepts students of the lesson's section."""

import asyncio

import pytest

from app.academic.attendance.exceptions import StudentsNotInLessonError
from app.academic.attendance.schemas import AttendanceBulkCreate
from app.academic.attendance.service import AttendanceService

TEACHER = {"sub": "41", "role": "teacher", "id": 41}


class FakeRepo:
    def __init__(self, roster):
        self.roster = roster
        self.saved = None

    async def is_lesson_owner(self, lesson_id, user_id):
        return True

    async def get_students_by_lesson(self, lesson_id):
        return [{"student_id": sid} for sid in self.roster]

    async def bulk_create(self, lesson_id, records):
        self.saved = records
        return records


def make_service(roster):
    service = AttendanceService(conn=None)
    service.repo = FakeRepo(roster)
    return service


def body(*ids):
    return AttendanceBulkCreate(records=[{"student_id": i, "status": "present"} for i in ids])


def test_saves_when_all_students_are_in_the_section():
    service = make_service({441, 442})

    asyncio.run(service.bulk_create(1, body(441, 442), TEACHER))

    assert [r["user_id"] for r in service.repo.saved] == [441, 442]


def test_rejects_students_of_other_sections_and_saves_nothing():
    service = make_service({441, 442})

    with pytest.raises(StudentsNotInLessonError, match="3, 4000"):
        asyncio.run(service.bulk_create(1, body(441, 4000, 3), TEACHER))

    assert service.repo.saved is None
