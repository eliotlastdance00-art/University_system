"""The DB transaction must be committed before the response is sent (issue #43).

FastAPI runs the exit code of a `yield` dependency with the default scope
only after the response was sent, so `get_db`'s COMMIT came too late: the
next request read stale data, and a failed COMMIT still answered 200.
`Depends(get_db, scope="function")` closes it before the response.
"""

from fastapi.routing import APIRoute

from app.core.database import get_db
from app.main import app


def _db_dependencies(dependant):
    for dep in dependant.dependencies:
        if dep.call is get_db:
            yield dep
        yield from _db_dependencies(dep)


def _api_routes(routes):
    # app.routes holds FastAPI's private _IncludedRouter wrappers; walk into
    # them. test_some_routes_use_the_db fails if this stops finding routes.
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        elif hasattr(route, "original_router"):
            yield from _api_routes(route.original_router.routes)


def _routes_using_db():
    for route in _api_routes(app.routes):
        deps = list(_db_dependencies(route.dependant))
        if deps:
            yield route, deps


def test_some_routes_use_the_db():
    assert len(list(_routes_using_db())) > 50


def test_db_transaction_closes_before_the_response():
    late = sorted(
        f"{sorted(route.methods)[0]} {route.path}"
        for route, deps in _routes_using_db()
        if any(dep.scope != "function" for dep in deps)
    )
    assert late == []
