"""`los serve` gives the Swagger page and the OpenAPI document, with no file from another host (F-24)."""

import re


def test_the_swagger_page_needs_no_sign_in(client):
    page = client.get("/api/docs")
    assert page.status_code == 200
    assert "swagger-ui-bundle.js" in page.text


def test_the_swagger_page_names_no_other_host(client):
    page = client.get("/api/docs").text
    assert not re.search(r"(?:https?:)?//[\w-]+\.", page)
    urls = re.findall(r"(?:src|href)=\"([^\"]+)\"", page)
    assert urls
    for url in urls:
        assert url.startswith("/static/vendor/swagger-ui/"), url
        assert client.get(url).status_code == 200, url
    # Without this setting, Swagger UI sends the document to a validator on another host.
    assert "validatorUrl: null" in page


def test_the_swagger_page_lets_a_reader_set_the_user(client):
    page = client.get("/api/docs").text
    assert "X-LOS-User" in page
    assert "Authorize" in page
    schemes = client.get("/api/v1/openapi.json").json()["components"]["securitySchemes"]
    assert schemes["X-LOS-User"]["name"] == "X-LOS-User"
