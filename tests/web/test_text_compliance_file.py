"""The text test of the compliance file page (screen standard, part 3)."""

import pytest

from tests.reports.test_compliance_file import book_a_home_loan, deny_a_loan
from tests.web.screen_text import screen_problems
from tests.web.test_compliance_file import page_of


@pytest.mark.parametrize("make", [book_a_home_loan, deny_a_loan])
def test_the_compliance_file_has_clear_text(tmp_path, make):
    db_path, application_id = make(tmp_path / "los.sqlite3")
    page = page_of(db_path, application_id, "compliance")
    assert page.status_code == 200, page.text
    assert screen_problems(page.text) == []
