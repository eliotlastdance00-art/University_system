"""The signed-in user must come from the token, never from the request body.

`Teacher = Annotated[dict, (teacher_required)]` (no `Depends`) made FastAPI
read `current_user` as a JSON body: anyone without a token could start a
lesson as any teacher, and a real teacher with a token got 422.
"""

import pytest
from fastapi.routing import APIRoute

from app.academic.lessons.router import router as lessons_router
from app.core.dependencies import teacher_required
from app.main import app


def body_schemas():
    """(operation, JSON body schema) for every endpoint, from the public OpenAPI spec."""
    spec = app.openapi()
    components = spec["components"]["schemas"]
    for path, operations in spec["paths"].items():
        for method, op in operations.items():
            schema = (
                op.get("requestBody", {})
                .get("content", {})
                .get("application/json", {})
                .get("schema")
            )
            if schema is None:
                continue
            if "$ref" in schema:
                schema = components[schema["$ref"].split("/")[-1]]
            yield f"{method.upper()} {path}", schema


def test_openapi_lists_endpoints():
    assert len(app.openapi()["paths"]) > 50


@pytest.mark.parametrize(("operation", "schema"), list(body_schemas()), ids=lambda v: v if isinstance(v, str) else "")
def test_current_user_is_never_a_body_field(operation, schema):
    assert "current_user" not in schema.get("properties", {})
    assert schema.get("title") != "Current User"


@pytest.mark.parametrize(
    "endpoint",
    ["start_lesson", "cancel_lesson", "get_my_history", "get_my_stats"],
)
def test_lesson_teacher_endpoints_require_teacher(endpoint):
    route = next(
        r for r in lessons_router.routes
        if isinstance(r, APIRoute) and r.endpoint.__name__ == endpoint
    )
    # The parameter that the endpoint reads as the user must itself be the
    # teacher_required dependency: a body field or an extra unused
    # dependency next to it would not pass.
    user_deps = [d for d in route.dependant.dependencies if d.name == "current_user"]
    assert [d.call for d in user_deps] == [teacher_required]


# ── Every endpoint needs a token, except the ones used before signing in ──

PUBLIC = {
    ("GET", "/"),
    ("POST", "/University_system/v1/auth/login"),
    ("POST", "/University_system/v1/auth/verify-otp"),
    ("POST", "/University_system/v1/auth/refresh"),
    ("POST", "/University_system/v1/auth/logout"),
}


def operations():
    for path, ops in app.openapi()["paths"].items():
        for method, op in ops.items():
            yield (method.upper(), path), op


@pytest.mark.parametrize(
    ("key", "op"),
    [(k, op) for k, op in operations() if k not in PUBLIC],
    ids=lambda v: " ".join(v) if isinstance(v, tuple) else "",
)
def test_endpoint_requires_token(key, op):
    assert op.get("security"), f"{key} has no auth"


def test_public_list_is_exact():
    keys = {k for k, _ in operations()}
    assert PUBLIC <= keys


# ── Which role each academic-structure endpoint needs (issue #33) ──
# Admin changes the structure; dean and other signed-in users only read it.

from app.academic.academic_years.router import router as years_router  # noqa: E402
from app.academic.cohorts.router import router as cohorts_router  # noqa: E402
from app.academic.programs.router import router as programs_router  # noqa: E402
from app.academic.sections.router import router as sections_router  # noqa: E402
from app.academic.subjects.router import router as subjects_router  # noqa: E402
from app.core.dependencies import (  # noqa: E402
    admin_dean_or_teacher,
    admin_or_dean,
    admin_required,
    get_current_user,
)
from app.faculty.router import router as faculty_router  # noqa: E402
from app.users.router import router as users_router  # noqa: E402

ROUTERS = {
    "years": years_router,
    "cohorts": cohorts_router,
    "programs": programs_router,
    "sections": sections_router,
    "subjects": subjects_router,
    "faculty": faculty_router,
    "users": users_router,
}

EXPECTED_ROLE = {
    "years": {
        "create_academic_year": admin_required,
        "update_academic_year": admin_required,
        "get_all_academic_years": get_current_user,
    },
    "cohorts": {
        "create": admin_required,
        "update": admin_required,
        "delete": admin_required,
        "get_all": get_current_user,
        "get_by_id": get_current_user,
        "get_cohort_section": get_current_user,
    },
    "programs": {
        "create": admin_required,
        "update": admin_required,
        "delete": admin_required,
        "get_all_program": get_current_user,
        "get_by_id": get_current_user,
        "get_program_cohort": get_current_user,
    },
    "sections": {
        "create_section": admin_required,
        "update_section": admin_required,
        "delete_section": admin_required,
        "get_all_sections": get_current_user,
        "get_section_by_id": get_current_user,
        "get_section_timetable": get_current_user,
        "get_section_student": admin_dean_or_teacher,
        "get_section_attendance_stats": admin_or_dean,
    },
    "subjects": {
        "post_subject": admin_required,
        "update_subject": admin_required,
        "get_all_subjects": get_current_user,
        "get_faculty_subjects": get_current_user,
        "get_department_subjects": get_current_user,
        "get_subject": get_current_user,
    },
    "faculty": {"get_faculty_department": get_current_user},
    "users": {"create_user": admin_required},
}


@pytest.mark.parametrize(
    ("router", "endpoint", "dependency"),
    [(ROUTERS[r], e, d) for r, m in EXPECTED_ROLE.items() for e, d in m.items()],
    ids=lambda v: v if isinstance(v, str) else getattr(v, "__name__", ""),
)
def test_structure_endpoint_role(router, endpoint, dependency):
    route = next(
        r for r in router.routes
        if isinstance(r, APIRoute) and r.endpoint.__name__ == endpoint
    )
    user_deps = [d for d in route.dependant.dependencies if d.name == "current_user"]
    assert [d.call for d in user_deps] == [dependency]
