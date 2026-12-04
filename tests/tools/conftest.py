"""Load the scripts of `scripts/` and `tools/` as modules, so that tests can call their functions."""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load_script(relative_path: str):
    path = ROOT / relative_path
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def batch_wave():
    return load_script("tools/batch_wave.py")


@pytest.fixture(scope="session")
def trace():
    return load_script("scripts/trace.py")


@pytest.fixture(scope="session")
def script():
    """Return the loader, so that a test can load one script by its path: `script("scripts/trace.py")`."""
    return load_script
