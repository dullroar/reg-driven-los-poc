"""Fixtures of the acceptance tests.

The acceptance tests use the full demonstration scenarios of `data/seed/`. The fixture of the same name in
`tests/conftest.py` loads a small frozen copy that has no pricing terms, so this file replaces it.
"""

from pathlib import Path

import pytest

from los.db.loader import load_seed

SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"


@pytest.fixture
def seeded_rt(rt):
    """The `rt` runtime with all the scenarios of `data/seed/` loaded."""
    load_seed(rt.conn, rt.catalog, rt.store, SEED_DIR)
    return rt
