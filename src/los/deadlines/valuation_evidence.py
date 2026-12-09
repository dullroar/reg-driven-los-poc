"""Choose eligible applicants for valuation copy evidence."""

from los.runtime import Runtime


def eligible_valuation_applicants(rt: Runtime, application_id: str) -> set[str]:
    """Select the apparent primary applicant, or the designated recipient when needed."""
    rows = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY id", (application_id,)
    ).fetchall()
    applicants = []
    primary = []
    lead = []
    for row in rows:
        role = rt.store.get("application_party", row["id"], "role")
        if role and role.value in ("applicant", "co_applicant", "borrower", "co_borrower"):
            applicants.append(row["party_id"])
            if role.value in ("applicant", "borrower"):
                lead.append(row["party_id"])
            liability = rt.store.get("application_party", row["id"], "liability")
            if liability and liability.value == "primary":
                primary.append(row["party_id"])
    designated = rt.store.get("application", application_id, "notice_recipient_party_id")
    if len(set(primary)) == 1:
        eligible = set(primary)
    elif len(set(lead)) == 1:
        eligible = set(lead)
    else:
        eligible = {str(designated.value)} if designated else set(primary or applicants)
    return eligible & set(applicants)
