from typing import Annotated

from aiomysql import Connection
from fastapi import APIRouter, Depends

from app.academic.assignments.schemas import (
    AssignmentCreate,
    AssignmentDetailResponse,
    AssignmentUpdate,
    TeacherScheduleResponse,
)
from app.academic.assignments.service import AssignmentService
from app.core.database import get_db
from app.core.dependencies import (
    admin_or_student,
    admin_required,
    get_user_id,
    teacher_required,
)

router = APIRouter()

AdminUser = Annotated[dict, Depends(admin_required)]
TeacherUser = Annotated[dict, Depends(teacher_required)]
AdminOrStudent = Annotated[dict, Depends(admin_or_student)]
DbConnection = Annotated[Connection, Depends(get_db)]


# ─── ADMIN ──────────────────────────────────────────────────


@router.post(
    "",
    response_model=AssignmentDetailResponse,
    summary="New assignment",
    description="Admin creates a new assignment",
)
async def create_assignment(
    data: AssignmentCreate,
    current_user: AdminUser,
    conn: DbConnection,
) -> dict:
    service = AssignmentService(conn)
    return await service.create(data)


@router.get(
    "",
    response_model=list[AssignmentDetailResponse],
    summary="All assignments",
    description="Admin sees all assignments",
)
async def get_all_assignments(current_user: AdminUser, conn: DbConnection):
    service = AssignmentService(conn)
    return await service.get_all()


# ─── TEACHER ────────────────────────────────────────────────
# These routes must stay above "/{id}": FastAPI matches routes in
# declaration order, so "/{id}" would otherwise capture "/my" and answer
# 422 (id is not an int) or 403 (admin only).


@router.get(
    "/my",
    response_model=list[AssignmentDetailResponse],
    summary="Get my assignments",
    description="Get all assignments for the current teacher",
)
async def get_my_assignments(current_user: TeacherUser, conn: DbConnection):
    service = AssignmentService(conn)
    return await service.get_by_teacher(get_user_id(current_user))


@router.get(
    "/my/semester/{semester}",
    response_model=list[AssignmentDetailResponse],
    summary="Get my assignments for a specific semester",
    description="Get all assignments for the current teacher in a specific semester",
)
async def get_my_assignments_by_semester(
    semester: str,
    current_user: TeacherUser,
    conn: DbConnection,
):
    service = AssignmentService(conn)
    return await service.get_by_teacher_semester(
        user_id=get_user_id(current_user), semester=semester
    )


@router.get(
    "/my/schedule",
    response_model=list[TeacherScheduleResponse],
    summary="Get my schedule",
    description="Get all classes and time slots for the current teacher",
)
async def get_my_schedule(current_user: TeacherUser, conn: DbConnection):
    service = AssignmentService(conn)
    return await service.get_teacher_schedule(get_user_id(current_user))


# ─── ADMIN: single assignment ──────────────────────────────


@router.get(
    "/{id}",
    response_model=AssignmentDetailResponse,
    summary="Get assignment by ID",
    description="Get assignment by ID",
)
async def get_assignment(
    id: int,
    current_user: AdminUser,
    conn: DbConnection,
):
    service = AssignmentService(conn)
    return await service.get_by_id(id)


@router.put(
    "/{id}",
    response_model=AssignmentDetailResponse,
    summary="Change assignment",
    description="Admin changes an assignment",
)
async def update_assignment(
    id: int,
    data: AssignmentUpdate,
    current_user: AdminUser,
    conn: DbConnection,
):
    service = AssignmentService(conn)
    return await service.update(id, data)


@router.delete(
    "/{id}", summary="Delete assignment", description="Admin deletes an assignment"
)
async def delete_assignment(
    id: int,
    current_user: AdminUser,
    conn: DbConnection,
):
    service = AssignmentService(conn)
    return await service.delete(id)


@router.get(
    "/semester/{semester}",
    response_model=list[AssignmentDetailResponse],
    summary="Get assignments by semester",
    description="Get all assignments for a specific semester",
)
async def get_by_semester(
    semester: str,
    current_user: AdminUser,
    conn: DbConnection,
):
    service = AssignmentService(conn)
    return await service.get_by_semester(semester)


@router.get(
    "/group/{section_id}",
    response_model=list[AssignmentDetailResponse],
    summary="Get assignments by group",
    description="Get all assignments for a specific group — accessible by admin or student",
)
async def get_by_group(
    section_id: int,
    current_user: AdminOrStudent,
    conn: DbConnection,
):
    service = AssignmentService(conn)
    return await service.get_by_group(section_id)
