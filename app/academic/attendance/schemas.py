from enum import Enum

from pydantic import BaseModel

# ─── ENUM ───────────────────────────────────────────────────


class AttendanceStatusEnum(str, Enum):
    present = "present"
    absent = "absent"


# ─── SINGLE RECORD ──────────────────────────────────────────


class AttendanceRecord(BaseModel):
    student_id: int
    status: AttendanceStatusEnum


# ─── BULK CREATE ────────────────────────────────────────────


class AttendanceBulkCreate(BaseModel):
    records: list[AttendanceRecord]


# ─── UPDATE ─────────────────────────────────────────────────


class AttendanceUpdate(BaseModel):
    status: AttendanceStatusEnum


# ─── RESPONSE ───────────────────────────────────────────────


class AttendanceResponse(BaseModel):
    id: int
    lesson_id: int
    student_id: int
    student_name: str
    status: AttendanceStatusEnum

    class Config:
        from_attributes = True


class LessonStudentResponse(BaseModel):
    """One student of the lesson's section, with the mark if one exists."""

    student_id: int
    student_name: str
    status: AttendanceStatusEnum
    attendance_id: int | None = None


# ─── STATS ──────────────────────────────────────────────────


class AttendanceStatsResponse(BaseModel):
    total: int | None
    present: int | None
    absent: int | None
    percentage: float | None
