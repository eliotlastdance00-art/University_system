"""Response model contracts.

Each sample row has the exact keys and value types the repository query
returns from MySQL (captured from a copy of the live database on
2026-12-23). If a SQL alias or a schema field changes so that they no longer
match, FastAPI answers 500 (ResponseValidationError); these tests catch that
without a database.
"""

from datetime import date

import pytest

from app.academic.attendance.schemas import AttendanceResponse, LessonStudentResponse
from app.academic.lessons.schemas import LessonResponse
from app.academic.timetable.schemas import GroupResponse, TimetableDetailResponse

ATTENDANCE_ROW = {
    "id": 2,
    "lesson_id": 1,
    "student_id": 442,
    "student_name": "Bibi Jumaýew",
    "status": "absent",
}

LESSON_STUDENT_ROW = {
    "student_id": 442,
    "student_name": "Bibi Jumaýew",
    "status": "absent",
    "attendance_id": None,
}

TEACHER_TIMETABLE_ROW = {
    "id": 1,
    "assignment_id": 1,
    "teacher_id": 41,
    "subject_id": 1,
    "section_id": 1,
    "day": "monday",
    "start_time": "09:00:00",
    "end_time": "10:20:00",
    "room": "C103",
    "room_id": 40,
    "semester": "1",
    "teacher_name": "Jora Gurbanow",
    "subject_name": "General Chemistry",
    "section_number": 111,
}

GROUP_DAY_ROW = {
    "assignment_id": 1,
    "day": "monday",
    "start_time": "09:00:00",
    "end_time": "10:20:00",
    "room": "C103",
    "teacher_name": "Jora Gurbanow",
    "section_number": 111,
}

LESSON_ROW = {
    "id": 1,
    "timetable_id": 1,
    "date": date(2026, 12, 21),
    "status": "completed",
    "note": None,
    "subject_name": "General Chemistry",
    "section_number": 111,
    "teacher_name": "Jora Gurbanow",
}


@pytest.mark.parametrize(
    ("model", "row"),
    [
        (AttendanceResponse, ATTENDANCE_ROW),
        (LessonStudentResponse, LESSON_STUDENT_ROW),
        (TimetableDetailResponse, TEACHER_TIMETABLE_ROW),
        (GroupResponse, GROUP_DAY_ROW),
        (LessonResponse, LESSON_ROW),
    ],
)
def test_repository_row_matches_response_model(model, row):
    # Same field names both ways: a field dropped from the model (Pydantic
    # would silently ignore the extra key) or missing from the row fails.
    assert set(model.model_fields) == set(row)
    model.model_validate(row)


@pytest.mark.parametrize("status", ["completed", "cancelled", "postponed"])
def test_lesson_status_covers_db_enum(status):
    # lessons.status is ENUM('completed','cancelled','postponed') in MySQL.
    LessonResponse.model_validate({**LESSON_ROW, "status": status})
