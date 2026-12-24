from typing import Annotated

from aiomysql import Connection
from fastapi import APIRouter, Depends

from app.academic.attendance.service import AttendanceService
from app.academic.timetable.service import TimetableService
from app.core.database import get_db
from app.core.dependencies import admin_dean_or_teacher, admin_or_dean, admin_required, get_current_user

from .schemas import SectionCreate, UpdateSection
from .service import SectionService

router = APIRouter()

AdminOrDeanUser = Annotated[dict, Depends(admin_or_dean)]
AdminUser = Annotated[dict, Depends(admin_required)]
CurrentUser = Annotated[dict, Depends(get_current_user)]
StaffUser = Annotated[dict, Depends(admin_dean_or_teacher)]

DbConnection = Annotated[Connection, Depends(get_db)]


@router.post("/", response_model=dict)
async def create_section(current_user: AdminUser, data: SectionCreate, conn: DbConnection):
    service = SectionService(conn)
    return await service.create_section(data)


@router.get("/", response_model=list[dict])
async def get_all_sections(
    current_user: CurrentUser,
    conn: DbConnection, skip: int = 0, limit: int = 100
):
    service = SectionService(conn)
    return await service.get_all_sections(skip, limit)


@router.get("/{id}", response_model=dict)
async def get_section_by_id(current_user: CurrentUser, id: int, conn: DbConnection):
    service = SectionService(conn)
    return await service.get_section_by_id(id)


@router.put("/{id}", response_model=dict)
async def update_section(
    current_user: AdminUser,
    id: int, data: UpdateSection, conn: DbConnection
):
    service = SectionService(conn)
    return await service.update_section(id, data)


@router.delete("/{id}", response_model=dict)
async def delete_section(current_user: AdminUser, id: int, conn: DbConnection):
    service = SectionService(conn)
    return await service.delete_section(id)


@router.get("/{id}/students", response_model=list[dict])
async def get_section_student(current_user: StaffUser, id: int, conn: DbConnection):
    service = SectionService(conn)
    return await service.get_section_student(id, current_user)


@router.get("/{id}/timetable")
async def get_section_timetable(current_user: CurrentUser, id: int, conn: DbConnection):
    ttable_service = TimetableService(conn)
    return await ttable_service.get_group(id)


@router.get("/{id}/attendance/stats", response_model=list[dict])
async def get_section_attendance_stats(current_user: AdminOrDeanUser, id: int, conn: DbConnection):
    service = AttendanceService(conn)
    return await service.get_group_stats(id)
