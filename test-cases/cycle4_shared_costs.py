"""Shared-cost assertions for the cycle 4 D10 black-box case."""

from decimal import ROUND_HALF_UP, Decimal

from flows import outcomes, record, set_clock
from harness import OFFICER, Case


def assert_shared_costs(c: Case):
    set_clock(c, "2027-03-01T09:00:00-06:00")
    app = c.ok(c.api.post("/applications", {"channel": "in_person"}, OFFICER), "take shared-cost application")[
        "application_id"
    ]
    borrower = c.ok(
        c.api.post(
            f"/applications/{app}/parties",
            {
                "party": {
                    "party_kind": "individual",
                    "legal_name": "Fictional Shared Cost Applicant",
                    "tax_id": "900-00-0721",
                },
                "role": "applicant",
                "liability": "primary",
                "signs_note": True,
            },
            OFFICER,
        ),
        "record the borrower",
    )["party_id"]
    requests = []
    for amount in ("100000.00", "300000.00", "200000.00"):
        body = {
            "facts": {
                "requested_amount": amount,
                "term_months": 12,
                "payment_frequency": "annual",
                "credit_form": "closed_end",
                "product_id": "operating_line",
            },
            "purposes": [{"use_of_proceeds": "operating_inputs", "amount": amount, "purpose_class": "agricultural"}],
        }
        requests.append(
            c.ok(c.api.post(f"/applications/{app}/credit-requests", body, OFFICER), "add a separate credit request")[
                "credit_request_id"
            ]
        )
    first, second, separate = requests
    for request, amount in ((first, "1000.00"), (separate, "200.00")):
        charged = c.ok(
            c.api.post(
                f"/applications/{app}/fees",
                {"credit_request_id": request, "fee_type": "origination", "amount": amount},
                OFFICER,
            ),
            "charge a request-specific fee",
        )
        record(c, "fee", charged["fee_id"], {"paid_to_category": "creditor", "paid_by": "applicant"}, source="document")
    outcomes(c, app)
    terms = {"note_rate": "6.500", "rate_type": "fixed", "rate_set_date": "2027-03-01"}
    c.ok(c.api.post(f"/credit-requests/{first}/pricing", {"terms": terms}, OFFICER), "price before group")
    old = c.ok(
        c.api.post(
            f"/applications/{app}/notices/N-04/send",
            {"recipient_party_id": borrower, "method": "us_mail", "credit_request_id": first},
            OFFICER,
        ),
        "send earlier separate-loan disclosure",
    )
    payload = {
        "borrower_party_id": borrower,
        "closing_date": "2027-06-01",
        "closing_evidence": "Fictional shared closing plan",
        "members": [
            {"credit_request_id": x, "stock_requirement": "required", "stock_evidence": "Fictional stock requirement"}
            for x in (first, second)
        ],
        "costs": [
            {
                "kind": "stock",
                "amount": "1000.00",
                "description": "Shared stock",
                "source_reference": "Fictional stock purchase",
            },
            {
                "kind": "origination",
                "amount": "500.00",
                "description": "Shared origination",
                "source_reference": "Fictional shared charge",
                "paid_by": "applicant",
                "paid_to_category": "creditor",
                "one_time_loan_making_charge": True,
            },
        ],
    }
    group = c.ok(c.api.post(f"/applications/{app}/closing-groups", payload, OFFICER), "record planned group")
    detail = c.ok(c.api.get(f"/applications/{app}/closing-groups/{group['group_id']}", OFFICER), "read planned group")
    c.expect(
        {x["credit_request_id"] for x in detail["members"]} == {first, second},
        "only the two documented loans share costs",
        detail,
    )
    costs = {x["kind"]: x for x in detail["costs"]}
    for kind, total, left, right in (
        ("stock", "1000.00", "250.00", "750.00"),
        ("origination", "500.00", "125.00", "375.00"),
    ):
        shares = {item["credit_request_id"]: Decimal(item["amount"]) for item in costs[kind]["shares"]}
        c.expect(
            shares == {first: Decimal(left), second: Decimal(right)} and sum(shares.values()) == Decimal(total),
            f"{kind} shares use 1:3 and reconcile",
            shares,
        )
    conditions = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the current disclosure duty")
    duty = next(item for item in conditions["conditions"] if item["deadline_rule_id"] == "DL-24")
    c.expect(
        duty["state"] == "open",
        "the earlier disclosure cannot clear the newly grouped loans",
        {"duty": duty, "earlier": old},
    )
    flows = (("98625", "106250"), ("298875", "318750"), ("199800", "213000"))
    expected = [
        str(((Decimal(end) / Decimal(start) - 1) * 100).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))
        for start, end in flows
    ]
    c.expect(expected == ["7.731", "6.650", "6.607"], "one-period cash flows give the independent EIR oracle", expected)
    for request, expected_rate in zip(requests, expected, strict=True):
        price = c.ok(
            c.api.post(f"/credit-requests/{request}/pricing", {"terms": terms}, OFFICER), "price the credit request"
        )
        c.expect(price.get("eir") == expected_rate, f"the independently calculated EIR is {expected_rate}", price)
    c.note("The group is a documented plan; this case does not claim the loans actually closed together.")
