"""Route order regression tests for app/academic/assignments/router.py.

FastAPI picks the first route whose path matches. "/{id}" used to be declared
before "/my", so GET /assignments/my never reached the teacher endpoint.
"""

import pytest
from starlette.routing import Match

from app.academic.assignments.router import router


def first_match(path, method="GET"):
    scope = {"type": "http", "path": path, "method": method}
    for route in router.routes:
        match, _ = route.matches(scope)
        if match == Match.FULL:
            return route.endpoint.__name__
    return None


@pytest.mark.parametrize(
    ("path", "endpoint"),
    [
        ("/my", "get_my_assignments"),
        ("/my/schedule", "get_my_schedule"),
        ("/my/semester/1", "get_my_assignments_by_semester"),
        ("/5", "get_assignment"),
        ("/semester/1", "get_by_semester"),
    ],
)
def test_paths_reach_the_right_endpoint(path, endpoint):
    assert first_match(path) == endpoint


def test_group_schedule_groups_slots_per_assignment():
    from datetime import timedelta

    from app.academic.assignments.service import group_schedule

    base = {"subject_name": "Chemistry", "section_number": 111, "semester": "1"}
    rows = [
        {**base, "assignment_id": 1, "timetable_id": 10, "day": "monday",
         "start_time": timedelta(hours=9), "end_time": timedelta(hours=10, minutes=20),
         "room": "C103"},
        {**base, "assignment_id": 1, "timetable_id": 11, "day": "tuesday",
         "start_time": timedelta(hours=12, minutes=20),
         "end_time": timedelta(hours=13, minutes=40), "room": "C103"},
        {**base, "assignment_id": 2, "timetable_id": None, "day": None,
         "start_time": None, "end_time": None, "room": None},
    ]

    result = group_schedule(rows)

    assert [r["assignment_id"] for r in result] == [1, 2]
    assert result[0]["timetable"][1]["start_time"] == "12:20"
    assert result[0]["timetable"][0]["end_time"] == "10:20"
    assert result[1]["timetable"] == []
