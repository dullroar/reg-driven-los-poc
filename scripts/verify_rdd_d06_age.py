# Run me when: checking booked LOS YBS age timing and the private native-review boundary.
"""One-sided synthetic D06 age witness; not a normal-year income assessment.

The private LOS rule uses actual consummation. The native 1.1 exchange does not
carry birth date or age and cannot decide Young. The legacy statement total is
not a signed normal-year assessment or a unique source inventory.
"""

import json
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "test-cases"))

from verify_rdd_join import _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_portfolio import _book_farm_person, _mark_fixture, _views  # noqa: E402

from los.rules.ar14_ybs import _age  # noqa: E402
from los.rules.base import RuleContext, evaluate  # noqa: E402
from los.rules.sources import DatabaseSource  # noqa: E402


def observe():
    pin = _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "synthetic-d06-local-reference-key-only"
    with tempfile.TemporaryDirectory(prefix="los-d06-age-") as folder:
        root = Path(folder)
        database = root / "book.sqlite3"
        _initialize(database, root / "seed")
        with _http(database) as api:
            app, request = _book_farm_person(api, ("2017-03-05", "2017-03-25"))
            _mark_fixture(database, request)
            with open_session(database) as rt:
                source = DatabaseSource(rt.conn, rt.catalog, rt.params)
                before = evaluate("AR-14", RuleContext(source, date(2027, 3, 4)), request)
                after = evaluate("AR-14", RuleContext(source, date(2027, 6, 15)), request)
                if any(result.details.get("transaction_date") != "2027-03-04" for result in (before, after)):
                    raise ValueError("the age assessment did not use the actual booked date")
                if any(result.details.get("young") is not True for result in (before, after)):
                    raise ValueError("the private booked Young result changed with review date")
                party = rt.conn.execute(
                    "SELECT party_id FROM application_party WHERE application_id=? AND party_id IN "
                    "(SELECT id FROM party) ORDER BY id",
                    (app,),
                ).fetchall()
                births = [rt.store.get("party", row["party_id"], "date_of_birth") for row in party]
                births = [b.value for b in births if b is not None]
                if len(births) != 1 or (_age(births[0], date(2027, 3, 4)), _age(births[0], date(2027, 6, 15))) != (
                    35,
                    36,
                ):
                    raise ValueError("single person age evidence missing")

            def verify(db, application, credit_request, examiner):
                with open_session(db) as rt:
                    scoped = snapshot(rt, application, credit_request, "examiner")
                entry = next(item for item in scoped["cases"] if item["domain"] == "ybs")
                serialized = json.dumps(scoped, sort_keys=True, default=str)
                if entry["state"] != "ready" or scoped["input_digest"] != examiner["input_digest"]:
                    raise ValueError("YBS review scope changed")
                if any(
                    text in serialized
                    for text in (
                        "date_of_birth",
                        "birth_date",
                        "calculated_age",
                        '"age"',
                        *(b.isoformat() for b in births),
                    )
                ):
                    raise ValueError("private age evidence entered the native case")
                subjects = entry["case"]["subjects"]
                if len(subjects) != 1 or set(subjects[0]) != {"id", "type", "is_agricultural_producer"}:
                    raise ValueError("unsupported subject attributes entered the native case")
                _native_witness(
                    scoped, examiner, {"ybs": {"YBS-PERSON-YOUNG-DOB": "unable_to_determine"}}, march_fixture=True
                )

            _views(api, database, app, request, "d06-private-age", verify_native=verify)
    if _reviewer_identity() != pin:
        raise ValueError("reviewer changed")
    return {
        "booked_age": "young_at_origination",
        "later_review": "same_origination_date",
        "native_young": "unable_to_determine",
        "normal_year_income": "unproved",
        "scope": "synthetic_sole_producer",
    }


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
