"""The API is complete: the parity check passes, and each operation has a route in the OpenAPI document."""

import importlib.util
import sys
from pathlib import Path

from los.api.app import create_api_app
from los.operations import all_operations
from tests.api.conftest import REFERENCE_DIR

ROOT = Path(__file__).resolve().parents[2]


def _load_parity_script():
    path = ROOT / "scripts" / "check_api_parity.py"
    spec = importlib.util.spec_from_file_location("check_api_parity", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a dataclass in the script needs its module in `sys.modules`
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


def test_the_parity_check_reports_no_problem():
    problems, information = _load_parity_script().check(ROOT)
    assert problems == [], "\n".join(problems)
    assert information


def test_each_operation_has_a_route_in_the_openapi_document(tmp_path):
    app = create_api_app(tmp_path / "los.sqlite3", REFERENCE_DIR)
    paths = app.openapi()["paths"]
    missing = []
    for operation in all_operations():
        route = paths.get(f"/api/v1{operation.path}")
        if route is None or operation.method.lower() not in route:
            missing.append(f"{operation.name}: {operation.method} /api/v1{operation.path}")
    assert missing == []
