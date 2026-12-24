from typing import Annotated

from aiomysql import Connection
from fastapi import APIRouter, Depends

from app.core.database import get_db
from app.core.dependencies import admin_required, get_current_user

from .schemas import ProgramCreate, ProgramUpdate
from .service import ProgramService

router = APIRouter()

AdminUser = Annotated[dict, Depends(admin_required)]
CurrentUser = Annotated[dict, Depends(get_current_user)]

DbConnection = Annotated[Connection, Depends(get_db)]


@router.post("/")
async def create(current_user: AdminUser, data: ProgramCreate, conn: DbConnection):
    service = ProgramService(conn)
    return await service.create(data)


@router.put("/{id}")
async def update(current_user: AdminUser, id: int, data: ProgramUpdate, conn: DbConnection):
    service = ProgramService(conn)
    return await service.update(id, data)


@router.get("/")
async def get_all_program(current_user: CurrentUser, conn: DbConnection):
    service = ProgramService(conn)
    return await service.get_all_program()


@router.delete("/{id}")
async def delete(current_user: AdminUser, id: int, conn: DbConnection):
    service = ProgramService(conn)
    return await service.delete(id)


@router.get("/{id}")
async def get_by_id(current_user: CurrentUser, id: int, conn: DbConnection):
    service = ProgramService(conn)
    return await service.get_by_id_program(id)


@router.get("/{id}/cohorts")
async def get_program_cohort(current_user: CurrentUser, id: int, conn: DbConnection):
    service = ProgramService(conn)
    return await service.get_program_cohort(id)
