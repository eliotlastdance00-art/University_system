
from aiomysql import DictCursor

from app.academic.grades.schemas import GradeCreate


class GradeRepository:
    def __init__(self, conn):
        self.conn = conn

    async def create(self, data: GradeCreate, created_by: int) -> int:
        async with self.conn.cursor() as cur:
            await cur.execute(
                """
                INSERT INTO grades (student_id, subject_id, assignment_id, score, max_score, weight, comment, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    data.student_id,
                    data.subject_id,
                    data.assignment_id,
                    data.score,
                    data.max_score,
                    data.weight,
                    data.comment,
                    created_by,
                ),
            )
            return cur.lastrowid

    async def update(self, grade_id: int, updates: dict):
        if not updates:
            return
        fields = []
        values = []
        for k, v in updates.items():
            fields.append(f"{k} = %s")
            values.append(v)
        values.append(grade_id)

        async with self.conn.cursor() as cur:
            await cur.execute(
                f"UPDATE grades SET {', '.join(fields)} WHERE id = %s", values
            )

    async def delete(self, grade_id: int):
        async with self.conn.cursor() as cur:
            await cur.execute("DELETE FROM grades WHERE id = %s", (grade_id,))

    async def get_by_id(self, grade_id: int):
        async with self.conn.cursor(DictCursor) as cur:
            await cur.execute("SELECT * FROM grades WHERE id = %s", (grade_id,))
            return await cur.fetchone()

    async def get_by_student(self, student_id: int):
        async with self.conn.cursor(DictCursor) as cur:
            await cur.execute(
                "SELECT * FROM grades WHERE student_id = %s", (student_id,)
            )
            return await cur.fetchall()

    async def teaches_student_subject(
        self, teacher_id: int, student_id: int, subject_id: int
    ) -> bool:
        """True when the teacher teaches this subject in the section of this student account."""
        async with self.conn.cursor() as cur:
            await cur.execute(
                """
                SELECT 1
                FROM subject_assignments sa
                JOIN user_profiles up ON up.section_id = sa.section_id
                JOIN user_roles ur ON ur.user_id = up.user_id
                JOIN roles r ON r.id = ur.role_id AND r.name = 'student'
                WHERE sa.user_id = %s AND up.user_id = %s AND sa.subject_id = %s
                LIMIT 1
                """,
                (teacher_id, student_id, subject_id),
            )
            return await cur.fetchone() is not None

    async def get_by_student_for_teacher(self, student_id: int, teacher_id: int):
        """The student's grades, only for subjects the teacher teaches in the student's section."""
        async with self.conn.cursor(DictCursor) as cur:
            await cur.execute(
                """
                SELECT g.*
                FROM grades g
                WHERE g.student_id = %s
                  AND EXISTS (
                      SELECT 1
                      FROM subject_assignments sa
                      JOIN user_profiles up ON up.section_id = sa.section_id
                      JOIN user_roles ur ON ur.user_id = up.user_id
                      JOIN roles r ON r.id = ur.role_id AND r.name = 'student'
                      WHERE sa.user_id = %s
                        AND sa.subject_id = g.subject_id
                        AND up.user_id = g.student_id
                  )
                """,
                (student_id, teacher_id),
            )
            return await cur.fetchall()
