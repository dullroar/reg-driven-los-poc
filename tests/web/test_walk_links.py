"""Links that the job aid walks did not find."""

import pytest

from .conftest import sign_in

APP = "/applications/s01-app-1"


@pytest.mark.parametrize("user", ["u-exam", "u-comp"])
def test_the_application_page_links_to_the_compliance_file(client, user):
    sign_in(client, user)
    page = client.get(APP).text
    assert f'href="{APP}/compliance-file"' in page
    assert 'href="/e/application/s01-app-1"' in page
    assert 'href="/reports"' in page
