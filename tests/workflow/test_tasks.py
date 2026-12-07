"""Tasks: one open task for each kind and reference (021)."""

from datetime import timedelta

import pytest

from los.errors import FactError
from los.workflow.tasks import close_task, close_tasks, open_task, tasks_of

pytestmark = pytest.mark.spec("021")

APP = "APP1"


@pytest.fixture
def app_rt(rt):
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, rt.clock.now().isoformat())
    )
    return rt


def test_open_task_does_not_double(app_rt):
    first = open_task(app_rt, APP, "re_evaluate", "Run the rule again", spec_id="F-4", ref="AR-03")
    second = open_task(app_rt, APP, "re_evaluate", "Run the rule again", spec_id="F-4", ref="AR-03")
    assert first == second
    assert len(tasks_of(app_rt, APP)) == 1
    other = open_task(app_rt, APP, "re_evaluate", "Run another rule", ref="AR-05")
    assert other != first
    assert len(tasks_of(app_rt, APP)) == 2


def test_close_task_and_reopen(app_rt):
    first = open_task(app_rt, APP, "k", "T", ref="r", due_at=app_rt.clock.now() + timedelta(days=1))
    close_task(app_rt, first, by="u2")
    assert tasks_of(app_rt, APP) == []
    (done,) = tasks_of(app_rt, APP, status="done")
    assert done.closed_by == "u2"
    assert done.closed_at == app_rt.clock.now()
    assert done.due_at == app_rt.clock.now() + timedelta(days=1)
    assert open_task(app_rt, APP, "k", "T", ref="r") != first


def test_close_tasks_by_kind_and_ref(app_rt):
    open_task(app_rt, APP, "k", "A", ref="r1")
    open_task(app_rt, APP, "k", "B", ref="r2")
    assert close_tasks(app_rt, APP, "k", "r1") == 1
    assert [t.ref for t in tasks_of(app_rt, APP)] == ["r2"]
    assert len(tasks_of(app_rt, APP, status=None)) == 2


def test_unknown_application_is_an_error(app_rt):
    with pytest.raises(FactError):
        open_task(app_rt, "none", "k", "T")
