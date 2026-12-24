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


def all_dependency_calls(dependant):
    for dep in dependant.dependencies:
        yield dep.call
        yield from all_dependency_calls(dep)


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
    assert teacher_required in set(all_dependency_calls(route.dependant))
