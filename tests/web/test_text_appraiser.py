"""The pages of the appraiser desk follow the screen standard: clear text and no link to Error 403."""

import re

from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems
from tests.web.test_appraiser import APPRAISER, BASE, FORM, order


def check_page(client, url: str, status: int = 200) -> str:
    page = client.get(url)
    assert page.status_code == status, (url, page.text)
    assert screen_problems(page.text) == [], url
    # The links of the page itself. The links of the frame are the same on each page and are not part of the desk.
    main = page.text.split("<main", 1)[1].split("</main>", 1)[0]
    for link in re.findall(r'<a [^>]*href="(/[^"#]*)', main):
        assert client.get(link).status_code != 403, (url, link)
    return page.text


def test_the_valuation_page_of_the_application_has_clear_text(client, user_with):
    sign_in(client, user_with("loan_officer"))
    assert screen_problems(client.get(BASE).text) == []  # no evaluator and no order
    valuation_id = order(client)
    for role in ("loan_officer", "customer_service_rep", "underwriter", "examiner"):
        sign_in(client, user_with(role))
        assert screen_problems(client.get(BASE).text) == [], role
    sign_in(client, APPRAISER)
    assert client.post(f"/appraiser/{valuation_id}", data=FORM).status_code == 303
    for role in ("loan_officer", "underwriter"):
        sign_in(client, user_with(role))
        assert screen_problems(client.get(BASE).text) == [], role


def test_each_page_of_the_desk_has_clear_text(client):
    sign_in(client, APPRAISER)
    check_page(client, "/appraiser")  # no order
    valuation_id = order(client)
    sign_in(client, APPRAISER)
    check_page(client, "/appraiser")
    check_page(client, f"/appraiser/{valuation_id}")
    refused = client.post(f"/appraiser/{valuation_id}", data={"valuation_kind": "appraisal", "value": "lots"})
    assert refused.status_code == 422
    assert screen_problems(refused.text) == []
    refused = client.post(f"/appraiser/{valuation_id}", data={"valuation_kind": "appraisal"})
    assert refused.status_code == 422
    assert screen_problems(refused.text) == []
    assert client.post(f"/appraiser/{valuation_id}", data=FORM).status_code == 303
    check_page(client, "/appraiser")
    check_page(client, f"/appraiser/{valuation_id}")
