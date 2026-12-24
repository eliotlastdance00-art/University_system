from app.academic.grades.exceptions import (
    GradeNotFoundError,
    InvalidGradeValueError,
    UnauthorizedGradeAccessError,
)
from app.academic.grades.repository import GradeRepository
from app.academic.grades.schemas import GradeCreate, GradeUpdate
from app.core.audit_log import AuditAction, AuditLogger
from app.core.dependencies import get_user_id
from app.core.logger import logger


class GradeService:
    def __init__(self, conn):
        self.conn = conn
        self.grade_repo = GradeRepository(conn)
        # Shared audit writer: json.dumps(default=str) handles the Decimal
        # and datetime values of grade rows (issue #37).
        self.audit = AuditLogger(conn)

    # ─── Ownership (issue #39) ──────────────────────────────

    async def _check_write_access(self, student_id: int, subject_id: int, current_user: dict):
        """Admin: every grade. Teacher: only a subject they teach in the student's section."""
        if current_user.get("role") == "admin":
            return
        if not await self.grade_repo.teaches_student_subject(
            get_user_id(current_user), student_id, subject_id
        ):
            raise UnauthorizedGradeAccessError()

    async def _check_read_access(self, grade: dict, current_user: dict):
        """Student: own grades. Teacher: as for writes. Other staff: every grade."""
        role = current_user.get("role")
        if role == "student":
            if get_user_id(current_user) != grade["student_id"]:
                raise UnauthorizedGradeAccessError()
        elif role == "teacher":
            await self._check_write_access(grade["student_id"], grade["subject_id"], current_user)

    async def _get_existing(self, grade_id: int) -> dict:
        grade = await self.grade_repo.get_by_id(grade_id)
        if not grade:
            raise GradeNotFoundError(f"Grade with id {grade_id} not found")
        return grade

    async def create_grade(self, data: GradeCreate, current_user: dict):
        if data.score > data.max_score or data.score < 0:
            raise InvalidGradeValueError("Score must be between 0 and max_score")
        await self._check_write_access(data.student_id, data.subject_id, current_user)

        try:
            # Transaction is managed by get_db dependency. We execute both queries.
            # If one fails, the Exception is propagated, caught by get_db, and rollback is performed.
            grade_id = await self.grade_repo.create(data, get_user_id(current_user))
            new_grade = await self.grade_repo.get_by_id(grade_id)

            await self.audit.log(
                actor_id=get_user_id(current_user),
                action=AuditAction.CREATE,
                entity_name="grades",
                entity_id=grade_id,
                old_value=None,
                new_value=new_grade,
            )

            logger.info(
                "Grade created successfully",
                extra={
                    "extra_context": {
                        "grade_id": grade_id,
                        "actor_id": get_user_id(current_user),
                    }
                },
            )

            return new_grade
        except Exception as e:
            logger.error(f"Failed to create grade: {e!s}")
            raise

    async def update_grade(self, grade_id: int, data: GradeUpdate, current_user: dict):
        old_grade = await self._get_existing(grade_id)
        await self._check_write_access(old_grade["student_id"], old_grade["subject_id"], current_user)

        updates = data.model_dump(exclude_unset=True)
        if updates:
            score = updates.get("score", old_grade["score"])
            max_score = updates.get("max_score", old_grade["max_score"])
            if score > max_score or score < 0:
                raise InvalidGradeValueError("Score must be between 0 and max_score")

            try:
                await self.grade_repo.update(grade_id, updates)
                new_grade = await self.grade_repo.get_by_id(grade_id)

                await self.audit.log(
                    actor_id=get_user_id(current_user),
                    action=AuditAction.UPDATE,
                    entity_name="grades",
                    entity_id=grade_id,
                    old_value=old_grade,
                    new_value=new_grade,
                )

                logger.info(
                    "Grade updated successfully",
                    extra={
                        "extra_context": {
                            "grade_id": grade_id,
                            "actor_id": get_user_id(current_user),
                        }
                    },
                )

                return new_grade
            except Exception as e:
                logger.error(f"Failed to update grade: {e!s}")
                raise
        return old_grade

    async def delete_grade(self, grade_id: int, current_user: dict):
        old_grade = await self._get_existing(grade_id)
        await self._check_write_access(old_grade["student_id"], old_grade["subject_id"], current_user)

        try:
            await self.grade_repo.delete(grade_id)

            await self.audit.log(
                actor_id=get_user_id(current_user),
                action=AuditAction.DELETE,
                entity_name="grades",
                entity_id=grade_id,
                old_value=old_grade,
                new_value=None,
            )

            logger.info(
                "Grade deleted successfully",
                extra={
                    "extra_context": {
                        "grade_id": grade_id,
                        "actor_id": get_user_id(current_user),
                    }
                },
            )
        except Exception as e:
            logger.error(f"Failed to delete grade: {e!s}")
            raise

    async def get_grade(self, grade_id: int, current_user: dict):
        grade = await self._get_existing(grade_id)
        await self._check_read_access(grade, current_user)
        return grade

    async def get_grades_for_student(self, student_id: int, current_user: dict):
        role = current_user.get("role")
        if role == "student" and get_user_id(current_user) != student_id:
            raise UnauthorizedGradeAccessError()
        if role == "teacher":
            return await self.grade_repo.get_by_student_for_teacher(
                student_id, get_user_id(current_user)
            )
        return await self.grade_repo.get_by_student(student_id)
