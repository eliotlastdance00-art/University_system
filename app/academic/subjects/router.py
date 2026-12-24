from typing import Annotated

from aiomysql import Connection
from fastapi import APIRouter, Depends

from app.core.database import get_db
from app.core.dependencies import admin_required, get_current_user

from .schemas import SubjectCreate, SubjectResponse, SubjectUpdate
from .service import SubjectService

router = APIRouter()

AdminUser = Annotated[dict, Depends(admin_required)]
CurrentUser = Annotated[dict, Depends(get_current_user)]

DbConnection = Annotated[Connection, Depends(get_db)]


@router.post("/", response_model=SubjectResponse)
async def post_subject(current_user: AdminUser, data: SubjectCreate, conn: DbConnection) -> SubjectResponse:
    service = SubjectService(conn)
    return await service.create_subject(data)


@router.get("/", response_model=list[SubjectResponse])
async def get_all_subjects(current_user: CurrentUser, conn: DbConnection):
    service = SubjectService(conn)
    return await service.get_all_subject()


@router.get("/faculty/{faculty_id}", response_model=list[SubjectResponse])
async def get_faculty_subjects(current_user: CurrentUser, faculty_id: int, conn: DbConnection):
    service = SubjectService(conn)
    return await service.get_subject_faculty_all(faculty_id)


# Department boýunça
@router.get("/department/{department_id}", response_model=list[SubjectResponse])
async def get_department_subjects(current_user: CurrentUser, department_id: int, conn: DbConnection):
    service = SubjectService(conn)
    return await service.get_subject_department_all(department_id)


# ID boýunça
@router.get("/{id}", response_model=dict)
async def get_subject(current_user: CurrentUser, id: int, conn: DbConnection) -> dict:
    service = SubjectService(conn)
    return await service.get_subject_id(id)


# Üýtget
@router.put("/{id}", response_model=dict)
async def update_subject(current_user: AdminUser, id: int, data: SubjectUpdate, conn: DbConnection):
    service = SubjectService(conn)
    return await service.update_subject(data, id)
