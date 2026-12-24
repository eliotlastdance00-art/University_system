from typing import Annotated

from aiomysql import Connection
from fastapi import APIRouter, Depends

from app.core.database import get_db
from app.core.dependencies import admin_required, get_current_user

from .schemas import ChCreate, ChUpdate
from .service import CohortService

router = APIRouter()

AdminUser = Annotated[dict, Depends(admin_required)]
CurrentUser = Annotated[dict, Depends(get_current_user)]


DbConnection = Annotated[Connection, Depends(get_db)]


@router.post("")
async def create(current_user: AdminUser, data: ChCreate, conn: DbConnection):
    service = CohortService(conn)
    return await service.create(data)


@router.get("")
async def get_all(current_user: CurrentUser, conn: DbConnection):
    service = CohortService(conn)
    return await service.get_all()


@router.get("/{id}")
async def get_by_id(current_user: CurrentUser, id: int, conn: DbConnection):
    service = CohortService(conn)
    return await service.get_by_id(id)


@router.put("/{id}")
async def update(current_user: AdminUser, id: int, data: ChUpdate, conn: DbConnection):
    service = CohortService(conn)
    return await service.update(id, data)


@router.delete("/{id}")
async def delete(current_user: AdminUser, id: int, conn: DbConnection):
    service = CohortService(conn)
    return await service.delete(id)


@router.get("/{id}/sections", response_model=list[dict])
async def get_cohort_section(current_user: CurrentUser, id: int, conn: DbConnection):
    service = CohortService(conn)
    return await service.get_cohort_section(id)
