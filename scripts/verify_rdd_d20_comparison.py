# Run me when: checking same-source pricing and distinct counteroffer notice scope in both roles.
"""Replay the booked-home and accepted-counteroffer portions of D20."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from verify_rdd_join import _http, _initialize, _reviewer_identity
from verify_rdd_march import _book, _stage_synthetic_apor
from verify_rdd_portfolio import (
    _counteroffer,
    _mark_fixture,
    _verify_booked_home,
    _verify_reduced_amounts,
    _views,
)


def observe():
    pin = _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    scopes = {}
    setups = (
        ("booked_home", None, _verify_booked_home),
        ("booked_counteroffer", _counteroffer, _verify_reduced_amounts),
    )
    with TemporaryDirectory(prefix="los-d20-comparison-") as directory:
        root = Path(directory)
        for label, action, witness in setups:
            database = root / f"{label}.sqlite3"
            _initialize(database, root / f"{label}-seed")
            _stage_synthetic_apor(database)
            with _http(database) as api:
                application, request, _ = _book(api, record_credit_action=action)
                _mark_fixture(database, request)
                domains, _ = _views(api, database, application, request, label, verify_native=witness)
                scopes[label] = sorted(row["domain"] for row in domains if row["comparison"] == "different_scope")
    if scopes["booked_counteroffer"] != ["ecoa", "trid"] or _reviewer_identity() != pin:
        raise ValueError("counteroffer scope or reviewer changed")
    return {
        "scope": "synthetic_booked_home_and_counteroffer",
        "pricing": "same_evidenced_inputs",
        "different_scope": scopes,
        "role_commitments": "agreed",
    }


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
