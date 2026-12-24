from typing import Annotated, Any

from aiomysql import Connection
from fastapi import APIRouter, Depends, status

from app.academic.grades.schemas import GradeCreate, GradeResponse, GradeUpdate
from app.academic.grades.service import GradeService
from app.core.database import get_db
from app.core.dependencies import (
    admin_or_teacher,
    get_current_user,
)

router = APIRouter()


DbConnection = Annotated[Connection, Depends(get_db)]

# Ownership refusal raised by GradeService (issue #39).
FORBIDDEN: dict[int | str, dict[str, Any]] = {
    403: {
        "description": "UNAUTHORIZED_GRADE_ACCESS: a teacher who does not teach this "
        "subject in the student's section, or a student asking for another "
        "student's grades."
    }
}


@router.post("/", response_model=GradeResponse, status_code=status.HTTP_201_CREATED, responses=FORBIDDEN)
async def create_grade(
    data: GradeCreate,
    current_user: Annotated[dict, Depends(admin_or_teacher)],
    db: DbConnection,
):
    service = GradeService(db)
    return await service.create_grade(data, current_user)


@router.get("/{grade_id}", response_model=GradeResponse, responses=FORBIDDEN)
async def get_grade(
    grade_id: int,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: DbConnection,
):
    service = GradeService(db)
    return await service.get_grade(grade_id, current_user)


@router.put("/{grade_id}", response_model=GradeResponse, responses=FORBIDDEN)
async def update_grade(
    grade_id: int,
    data: GradeUpdate,
    current_user: Annotated[dict, Depends(admin_or_teacher)],
    db: DbConnection,
):
    service = GradeService(db)
    return await service.update_grade(grade_id, data, current_user)


@router.delete("/{grade_id}", status_code=status.HTTP_204_NO_CONTENT, responses=FORBIDDEN)
async def delete_grade(
    grade_id: int,
    current_user: Annotated[dict, Depends(admin_or_teacher)],
    db: DbConnection,
):
    service = GradeService(db)
    await service.delete_grade(grade_id, current_user)


@router.get("/student/{student_id}", response_model=list[GradeResponse], responses=FORBIDDEN)
async def get_grades_for_student(
    student_id: int,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: DbConnection,
):
    service = GradeService(db)
    return await service.get_grades_for_student(student_id, current_user)
