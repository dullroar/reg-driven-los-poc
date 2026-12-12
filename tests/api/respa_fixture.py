"""Fictional documentary scope for an existing one-family home fixture."""


def attest_home(api, app, request, link, collateral, officer, as_of):
    response = api.post("/documents", {"document_type": "other", "source": "Fictional loan scope record"}, officer)
    assert response.status_code == 200, response.text
    document = response.json()["document_id"]
    payloads = {
        "property": {
            "source": "Fictional title and recorded one-family dwelling",
            "all_security_documented": True,
            "liens": [
                {
                    "collateral_link_id": link,
                    "collateral_id": collateral,
                    "mode": "present",
                    "structure_type": "one_to_four",
                }
            ],
        },
        "lender": {
            "source": "Fictional FCA charter and funding for this credit request",
            "limbs": [
                {
                    "kind": "regulated_or_insured",
                    "source": "Fictional charter and funding terms",
                    "maker_id": "demo-originating-institution",
                    "federal_agency": "Farm Credit Administration",
                    "regulated_by_federal_agency": True,
                    "funds_this_loan": True,
                }
            ],
        },
        "transaction": {
            "source": "Fictional purchase agreement and closed-end mortgage terms",
            "kind": "ordinary",
            "integrated_disclosure_applicable": True,
            "assistance_3h": False,
        },
    }
    for kind, evidence in payloads.items():
        response = api.post(
            f"/applications/{app}/credit-requests/{request}/respa-evidence",
            {"kind": kind, "evidence": evidence, "document_id": document, "as_of_date": as_of},
            officer,
        )
        assert response.status_code == 200, response.text
