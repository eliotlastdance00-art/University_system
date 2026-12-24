"""Grade ownership (issue #39).

A teacher may create, change, delete and read only grades of a subject they
teach in the student's section; admin may do everything; other staff read
everything; a student reads only their own grades.
"""

import asyncio

import pytest

from app.academic.grades.exceptions import GradeNotFoundError, UnauthorizedGradeAccessError
from app.academic.grades.schemas import GradeCreate, GradeUpdate
from app.academic.grades.service import GradeService

ADMIN = {"id": 5540, "sub": "5540", "role": "admin"}
DEAN = {"id": 5, "sub": "5", "role": "dean"}
OWNER = {"id": 42, "sub": "42", "role": "teacher"}          # teaches subject 6 in student 613's section
OTHER_TEACHER = {"id": 41, "sub": "41", "role": "teacher"}
STUDENT = {"id": 613, "sub": "613", "role": "student"}
OTHER_STUDENT = {"id": 441, "sub": "441", "role": "student"}

GRADE = {"id": 3, "student_id": 613, "subject_id": 6, "score": 80, "max_score": 100}


class FakeGradeRepo:
    async def teaches_student_subject(self, teacher_id, student_id, subject_id):
        return (teacher_id, student_id, subject_id) == (42, 613, 6)

    async def create(self, data, created_by):
        return 3

    async def get_by_id(self, grade_id):
        return dict(GRADE) if grade_id == 3 else None

    async def update(self, grade_id, updates):
        pass

    async def delete(self, grade_id):
        pass

    async def get_by_student(self, student_id):
        if student_id != 613:
            return []
        return [dict(GRADE), {**GRADE, "id": 4, "subject_id": 9}]

    async def get_by_student_for_teacher(self, student_id, teacher_id):
        return [dict(GRADE)] if (student_id, teacher_id) == (613, 42) else []


class NoAudit:
    async def log(self, **kwargs):
        pass


def service():
    s = GradeService(conn=None)
    s.grade_repo = FakeGradeRepo()
    s.audit = NoAudit()
    return s


WRITES = {
    "create": lambda s, u: s.create_grade(GradeCreate(student_id=613, subject_id=6, score=70), u),
    "update": lambda s, u: s.update_grade(3, GradeUpdate(score=85), u),
    "delete": lambda s, u: s.delete_grade(3, u),
}


@pytest.mark.parametrize("call", WRITES.values(), ids=WRITES.keys())
def test_other_teacher_cannot_write(call):
    with pytest.raises(UnauthorizedGradeAccessError):
        asyncio.run(call(service(), OTHER_TEACHER))


@pytest.mark.parametrize("call", WRITES.values(), ids=WRITES.keys())
@pytest.mark.parametrize("user", [OWNER, ADMIN], ids=["owner", "admin"])
def test_owner_and_admin_can_write(call, user):
    asyncio.run(call(service(), user))


def test_missing_grade_is_404_before_ownership():
    with pytest.raises(GradeNotFoundError):
        asyncio.run(service().update_grade(999, GradeUpdate(score=1), OTHER_TEACHER))


@pytest.mark.parametrize("user", [OTHER_TEACHER, OTHER_STUDENT], ids=["other-teacher", "other-student"])
def test_get_grade_refused(user):
    with pytest.raises(UnauthorizedGradeAccessError):
        asyncio.run(service().get_grade(3, user))


@pytest.mark.parametrize("user", [OWNER, STUDENT, ADMIN, DEAN], ids=["owner", "own-student", "admin", "dean"])
def test_get_grade_allowed(user):
    assert asyncio.run(service().get_grade(3, user))["id"] == 3


@pytest.mark.parametrize("user", [ADMIN, DEAN, OWNER], ids=["admin", "dean", "owner-teacher"])
def test_grade_list_uses_the_requested_student(user):
    assert asyncio.run(service().get_grades_for_student(999, user)) == []


def test_student_cannot_list_another_students_grades():
    with pytest.raises(UnauthorizedGradeAccessError):
        asyncio.run(service().get_grades_for_student(613, OTHER_STUDENT))


@pytest.mark.parametrize(
    ("user", "expected_ids"),
    [
        (STUDENT, [3, 4]),        # own: all subjects
        (ADMIN, [3, 4]),
        (DEAN, [3, 4]),
        (OWNER, [3]),             # only the subject they teach
        (OTHER_TEACHER, []),
    ],
    ids=["own-student", "admin", "dean", "owner-teacher", "other-teacher"],
)
def test_grade_list_per_role(user, expected_ids):
    grades = asyncio.run(service().get_grades_for_student(613, user))
    assert [g["id"] for g in grades] == expected_ids


# ── The real ownership queries (cursor-level fake) ──

from app.academic.grades.repository import GradeRepository  # noqa: E402


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def execute(self, sql, params):
        self.conn.executed.append((" ".join(sql.split()), params))

    async def fetchone(self):
        return self.conn.result

    async def fetchall(self):
        return self.conn.result


class FakeConn:
    def __init__(self, result):
        self.result = result
        self.executed = []

    def cursor(self, *args):
        return FakeCursor(self)


@pytest.mark.parametrize(("row", "expected"), [((1,), True), (None, False)])
def test_teaches_student_subject_query(row, expected):
    conn = FakeConn(row)
    assert asyncio.run(GradeRepository(conn).teaches_student_subject(42, 613, 6)) is expected
    sql, params = conn.executed[0]
    assert "JOIN user_profiles up ON up.section_id = sa.section_id" in sql
    assert "JOIN roles r ON r.id = ur.role_id AND r.name = 'student'" in sql
    assert "WHERE sa.user_id = %s AND up.user_id = %s AND sa.subject_id = %s" in sql
    assert params == (42, 613, 6)


def test_teacher_grade_list_query():
    conn = FakeConn([{"id": 3}])
    assert asyncio.run(GradeRepository(conn).get_by_student_for_teacher(613, 42)) == [{"id": 3}]
    sql, params = conn.executed[0]
    assert "WHERE g.student_id = %s AND EXISTS" in sql
    assert "JOIN roles r ON r.id = ur.role_id AND r.name = 'student'" in sql
    assert "WHERE sa.user_id = %s AND sa.subject_id = g.subject_id AND up.user_id = g.student_id" in sql
    assert params == (613, 42)


def test_grade_routes_document_403():
    from app.academic.grades.router import router

    for route in router.routes:
        assert 403 in route.responses, route.path
