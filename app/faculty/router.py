from typing import Annotated

from aiomysql import Connection
from fastapi import APIRouter, Depends

from app.core.database import get_db
from app.core.dependencies import admin_or_dean, admin_required, get_current_user, get_user_id
from app.faculty.service import FacultyService

from .schemas import FacultyCreate, FacultyResponse, FacultyUpdate

router = APIRouter()

CurrentUser = Annotated[dict, Depends(admin_or_dean)]
AdminUser = Annotated[dict, Depends(admin_required)]
SignedInUser = Annotated[dict, Depends(get_current_user)]
DbConnection = Annotated[Connection, Depends(get_db)]


@router.post(
    "/",
    response_model=FacultyResponse,
    summary="Faculty create",
    description="Admin or dean required",
)
async def create_faculty(
    data: FacultyCreate,
    current_user: CurrentUser,
    conn: DbConnection,
) -> FacultyResponse:
    service = FacultyService(conn)
    return await service.create_faculty(data, actor_id=get_user_id(current_user))


@router.get(
    "/",
    response_model=list[FacultyResponse],
    summary="Call all faculties",
    description="Admin required just",
)
async def get_all_faculties(
    current_user: AdminUser,
    conn: DbConnection,
) -> list[dict]:
    service = FacultyService(conn)
    return await service.get_all_faculty()


@router.get(
    "/{id}",
    response_model=FacultyResponse,
    summary="Call id faculties",
    description="Admin required just",
)
async def get_faculty(
    id: int,
    current_user: AdminUser,
    conn: DbConnection,
) -> dict:
    service = FacultyService(conn)
    return await service.get_faculty_id(id)


@router.put(
    "/{id}",
    response_model=dict,
    summary="Update faculties id",
    description="Admin required just",
)
async def update_faculty(
    id: int,
    data: FacultyUpdate,
    current_user: AdminUser,
    conn: DbConnection,
) -> dict:
    service = FacultyService(conn)
    return await service.update_faculty(id, data, actor_id=get_user_id(current_user))


@router.delete(
    "/{id}",
    response_model=dict,
    summary="Delete faculties",
    description="Admin required just",
)
async def delete_faculty(
    id: int,
    current_user: AdminUser,
    conn: DbConnection,
) -> dict:
    service = FacultyService(conn)
    return await service.delete_faculty(id, actor_id=get_user_id(current_user))


@router.get("/{id}/departments", response_model=list[dict])
async def get_faculty_department(
    id: int,
    current_user: SignedInUser,
    conn: DbConnection,
) -> list[dict]:
    service = FacultyService(conn)
    return await service.get_faculty_department(id)