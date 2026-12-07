"""The text test of the compliance dashboard (screen standard)."""

import pytest

from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems
from tests.web.test_dashboard import COMPLIANCE, EXAMINER, PAGE, marked  # noqa: F401 - `marked` is a fixture


@pytest.mark.parametrize("user", [COMPLIANCE, EXAMINER])
@pytest.mark.parametrize("show", ["problems", "all"])
def test_the_dashboard_passes_the_text_test(marked, user, show):  # noqa: F811
    sign_in(marked, user)
    page = marked.get(PAGE, params={"show": show})
    assert page.status_code == 200, page.text
    assert screen_problems(page.text) == []
