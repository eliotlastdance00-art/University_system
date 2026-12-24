from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbConnection
from app.core.dependencies import admin_required, get_current_user

from .schemas import Academic_yearCreate, Academic_yearResponse, Academic_yearUpdate
from .service import AcademicYearService

router = APIRouter()

AdminUser = Annotated[dict, Depends(admin_required)]
CurrentUser = Annotated[dict, Depends(get_current_user)]


@router.post("/", response_model=Academic_yearResponse)
async def create_academic_year(
    current_user: AdminUser,
    data: Academic_yearCreate, conn: DbConnection
):
    service = AcademicYearService(conn)
    return await service.create(data)


@router.put("/{id}", response_model=Academic_yearResponse)
async def update_academic_year(
    current_user: AdminUser,
    id: int, data: Academic_yearUpdate, conn: DbConnection
):
    service = AcademicYearService(conn)
    data.id = id
    return await service.update(data)


@router.get("/", response_model=list[Academic_yearResponse])
async def get_all_academic_years(current_user: CurrentUser, conn: DbConnection):
    service = AcademicYearService(conn)
    return await service.get_all()
