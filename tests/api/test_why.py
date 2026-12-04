"""The `why.attribute` operation and the specification text helpers."""

import pytest

from los.operations.spec_text import requirement_row, section_text

pytestmark = pytest.mark.operation("why.attribute")

SMALL = """# T

## Part I: x

| ID | Required | Regimes | Required by |
|---|---|---|---|
| 001 | Unique id | HMDA | Receipt |

## Part II: Specification

### 3. Data

#### 3.1 Party

| a | b |
| `x` | y |

#### 3.2 Other

text

### 4. Next
"""


def test_requirement_row_helper():
    assert requirement_row(SMALL, "001")["capability"] == "Unique id"
    assert requirement_row(SMALL, "999") is None


def test_section_text_helper():
    text = section_text(SMALL, "### 3. ")
    assert "3.2 Other" in text
    assert "4. Next" not in text
    assert "text" not in section_text(SMALL, "#### 3.1 ").replace("| `x` | y |", "")
    assert section_text(SMALL, "#### 9.9 ") == ""


def test_why_has_a_requirement_row(api):
    data = api.get("/why/party/date_of_birth", "u-officer").json()
    assert data["label"] == "Date of birth"
    assert data["obligation_class"] == "M"
    assert "Mandated" in data["class_text"]
    assert {row["id"] for row in data["requirements"]} >= {"095"}
    assert any("`date_of_birth`" in row for row in data["specification_rows"])
    assert "095" in data["markdown"]
    assert isinstance(data["rules"], list)


def test_why_unknown_attribute_is_404(api):
    response = api.get("/why/party/nothing", "u-officer")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
