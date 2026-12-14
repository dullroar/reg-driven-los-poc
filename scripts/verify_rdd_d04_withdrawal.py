# Run me when: checking recorded withdrawal and the paper fallback in the normal booking flow.
"""Replay one scoped E-SIGN withdrawal and its conditional paired result."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from verify_rdd_join import _http, _initialize, _reviewer_identity
from verify_rdd_march import _book, _stage_synthetic_apor
from verify_rdd_portfolio import (
    _electronic_estimate,
    _mark_fixture,
    _verify_withdrawal,
    _views,
    _withdrawal_before_cd,
)


def observe():
    pin = _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    with TemporaryDirectory(prefix="los-d04-withdrawal-") as directory:
        root = Path(directory)
        database = root / "withdrawal.sqlite3"
        _initialize(database, root / "seed")
        _stage_synthetic_apor(database)
        with _http(database) as api:
            application, request, _ = _book(api, send_estimate=_electronic_estimate, before_cd=_withdrawal_before_cd)
            _mark_fixture(database, request)
            _views(api, database, application, request, "booked_withdrawal", verify_native=_verify_withdrawal)
    if _reviewer_identity() != pin:
        raise ValueError("reviewer changed")
    return {
        "scope": "synthetic_booked_scoped_recipient",
        "withdrawal": "recorded_receipt_and_effect",
        "electronic_resend": "refused",
        "paper_fallback": "booked",
        "native_withdrawal_order": "unable_to_determine",
    }


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
