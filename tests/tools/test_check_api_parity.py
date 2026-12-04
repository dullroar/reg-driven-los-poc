"""Tests for scripts/check_api_parity.py.

Each test builds a small valid tree in a temporary folder, proves that the check passes, then breaks one
thing and proves that the check fails.
"""

from pathlib import Path

import pytest

OPERATIONS = """
from los.operations.registry import operation


@operation("applications.create", "POST", "/applications", roles=("loan_officer",), summary="Take an application",
           body={"channel": "Code", "received_at": "DateTime?"})
def create(call):
    return {}


@operation("applications.get", "GET", "/applications/{application_id}", summary="Read one application")
def get(call):
    return {}


@operation("users.list", "GET", "/users", public=True, summary="List the demonstration users")
def users(call):
    return []
"""

WEB = """
from fastapi import APIRouter

from los.operations import call_operation
from los.web.deps import operate

router = APIRouter()


@router.post("/applications/new")
def new(request):
    return operate(request, "applications.create", body={})
"""

API = """
from los import operations
from los.operations import all_operations
"""

TESTS = """
import pytest


@pytest.mark.operation("applications.create")
def test_create():
    pass


@pytest.mark.operation("applications.get", "users.list")
def test_reads():
    pass
"""


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def parity(script):
    return script("scripts/check_api_parity.py")


@pytest.fixture
def tree(tmp_path):
    write(tmp_path, "src/los/operations/applications.py", OPERATIONS)
    write(tmp_path, "src/los/web/routes/applications.py", WEB)
    write(tmp_path, "src/los/api/app.py", API)
    write(tmp_path, "tests/api/test_applications.py", TESTS)
    return tmp_path


def problems_of(parity, root, **options):
    return parity.check(root, **options)[0]


def test_a_valid_tree_passes(parity, tree):
    problems, information = parity.check(tree)
    assert problems == []
    assert information[0] == "operations: 3; used by the screens: 1; with an API test: 3"
    assert "applications.get, users.list" in information[1]


def test_an_empty_product_fails(parity, tmp_path):
    assert problems_of(parity, tmp_path) == ["src/los/operations: no operation is registered"]


def test_the_api_alone_passes_with_no_screens(parity, tree):
    """The headless product: operations, the API and the tests, and no web folder."""
    for path in sorted((tree / "src/los/web").rglob("*"), reverse=True):
        path.unlink() if path.is_file() else path.rmdir()
    problems, information = parity.check(tree)
    assert problems == []
    assert len(information) == 1


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('"applications.get", "GET"', '"applications.get", "PUT"', "must be GET (a query) or POST (a command)"),
        ('"applications.get"', '"get"', "must have the form `area.verb`"),
        ('"/applications/{application_id}"', '"applications/{id}"', "is not a valid path"),
        ('summary="Read one application"', 'summary=""', "has no `summary`"),
        ('"applications.get", "GET"', 'NAME, "GET"', "needs three plain texts"),
        ('"applications.get"', '"applications.create"', "is also at"),
        (
            '"GET", "/users", public=True',
            '"GET", "/users", public=True, roles=("compliance",)',
            "public and names roles",
        ),
        ('"GET", "/users"', '"GET", "/applications/{other_name}"', "is also the route of applications.get"),
        ('roles=("loan_officer",)', "roles=ROLES", "must be a tuple of plain texts"),
        ('summary="Read one application"', 'summary="Read", body={"a": "Text"}', "can not have a body"),
        ('summary="Read one application"', 'summary="Read", cache=True', "unknown argument `cache`"),
    ],
)
def test_a_bad_registration_fails(parity, tree, old, new, message):
    path = tree / "src/los/operations/applications.py"
    assert old in OPERATIONS
    path.write_text(OPERATIONS.replace(old, new, 1), encoding="utf-8")
    assert any(message in line for line in problems_of(parity, tree)), problems_of(parity, tree)


@pytest.mark.parametrize(
    "line",
    [
        "from los.services import intake",
        "import los.facts",
        "from los import monitoring",
        "from ... import runtime",
        "from ...workflow import states",
        "import sqlite3",
    ],
)
def test_a_screen_that_goes_around_the_operations_fails(parity, tree, line):
    write(tree, "src/los/web/routes/shortcut.py", line + "\n")
    problems = problems_of(parity, tree)
    assert len(problems) == 1
    assert "not allowed" in problems[0]
    assert "src/los/web/routes/shortcut.py:1" in problems[0]


def test_a_screen_can_import_its_own_package_and_the_api(parity, tree):
    write(
        tree,
        "src/los/web/app.py",
        "from los.api.app import create_api_app\nfrom . import deps\nfrom .routes import home\n",
    )
    assert problems_of(parity, tree) == []


def test_the_api_can_not_import_the_screens_or_the_product(parity, tree):
    write(tree, "src/los/api/extra.py", "from los.web import deps\nfrom los.rules import engine\n")
    problems = problems_of(parity, tree)
    assert len(problems) == 2
    assert all("src/los/api/extra.py" in line for line in problems)


def test_a_screen_that_names_an_unknown_operation_fails(parity, tree):
    write(tree, "src/los/web/routes/applications.py", WEB.replace("applications.create", "applications.delete"))
    assert any("`applications.delete` is not an operation" in line for line in problems_of(parity, tree))


def test_a_screen_must_name_the_operation_as_plain_text(parity, tree):
    write(tree, "src/los/web/routes/dynamic.py", "def go(request, name):\n    return operate(request, name)\n")
    assert any("give the operation name as plain text" in line for line in problems_of(parity, tree))
    write(
        tree,
        "src/los/web/routes/dynamic.py",
        "def go(request, name):\n    return operate(request, name)  # check_api_parity: ignore (the shared helper)\n",
    )
    assert problems_of(parity, tree) == []


def test_the_name_can_be_a_keyword_or_the_third_argument(parity, tree):
    text = 'call_operation(session, user_id, "applications.get")\ncall_operation(session, name="users.list")\n'
    write(tree, "src/los/web/routes/other.py", text)
    problems, information = parity.check(tree)
    assert problems == []
    assert information[0].startswith("operations: 3; used by the screens: 3")


def test_an_operation_with_no_api_test_fails(parity, tree):
    write(tree, "tests/api/test_applications.py", TESTS.replace('"applications.get", ', ""))
    problems = problems_of(parity, tree)
    assert len(problems) == 1
    assert "applications.get has no API test" in problems[0]


def test_a_test_that_marks_an_unknown_operation_fails(parity, tree):
    write(tree, "tests/api/test_applications.py", TESTS.replace('"users.list"', '"users.list", "users.delete"'))
    assert any("a test marks `users.delete`" in line for line in problems_of(parity, tree))


def test_require_names_the_operations_of_a_step(parity, tree):
    assert problems_of(parity, tree, require=["applications.create", "users.list"]) == []
    problems = problems_of(parity, tree, require=["loans.book"])
    assert problems == ["required: `loans.book` is not an operation in `src/los/operations`"]


def test_the_table_and_the_document(parity, tree):
    registry = parity.read_registry(tree, [])
    lines = parity.table(registry)
    assert lines[2] == (
        "| `applications.create` | POST | `/api/v1/applications` | loan_officer | "
        "`channel`: Code, `received_at`: DateTime? | Take an application |"
    )
    assert "| any user |" in lines[3]
    assert "| no user needed |" in lines[4]
    assert any("docs/api.md: the file is missing" in line for line in problems_of(parity, tree, docs=True))
    write(tree, "docs/api.md", "# The API\n\n" + "\n".join(lines) + "\n")
    assert problems_of(parity, tree, docs=True) == []
    write(tree, "docs/api.md", "# The API\n\n" + "\n".join(lines[:-1]) + "\n")
    assert any("1 line(s) differ" in line for line in problems_of(parity, tree, docs=True))


def test_main_prints_the_count_and_the_table(parity, tree, capsys):
    assert parity.main(["--root", str(tree)]) == 0
    assert "check_api_parity: 0 problem(s)" in capsys.readouterr().out
    assert parity.main(["table", "--root", str(tree)]) == 0
    assert "`users.list`" in capsys.readouterr().out
    (tree / "tests/api/test_applications.py").unlink()
    assert parity.main(["--root", str(tree)]) == 1
