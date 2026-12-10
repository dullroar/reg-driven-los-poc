"""FIG term cells with an explicit boundary on the evidence available today.

The request's generic current attributes are not tied to a proposed or executed
version. An executed term-set rate is usable only when its version is unique.
See Regulation C sections 1003.4(a)(21), (22), (25), and (27).
"""

from decimal import Decimal, InvalidOperation
from typing import Any

from los.reports.hmda_register_evidence import Evidence


def term_cells(
    rt: Any, credit_request_id: str, action: str, fact_value: Any, *, evidence: Evidence | None = None
) -> dict[str, list[str]]:
    """Return FIG field number -> [text, missing reason] for term evidence."""
    del fact_value  # The unversioned request facts do not establish the required term stage.
    gap = "The applicable proposed or legal-obligation term version is not established."
    cells = {str(number): ["", gap] for number in (78, 79, 82, 84, 85, 86)}
    if evidence is not None:
        for number in cells:
            evidence.include(f"fig:{number}", "action_taken")
    if action == "6":
        cells["79"] = ["NA", ""]  # Purchased covered loans: section 1003.4(a)(22).
    if action == "1":
        rows = rt.conn.execute(
            "SELECT term_set_id, rate FROM term_set WHERE credit_request_id = ? AND stage = 'executed'",
            (credit_request_id,),
        ).fetchall()
        if evidence is not None:
            for source in rows:
                evidence.add("fig:78", "record", source["term_set_id"], name="term_set")
        if len(rows) == 1:
            try:
                rate = Decimal(str(rows[0]["rate"]))
                if rate.is_finite() and rate >= 0:
                    cells["78"] = [format(rate, "f"), ""]
            except (InvalidOperation, ValueError):
                pass
    if evidence is not None:
        for number, (_, reason) in cells.items():
            if reason:
                evidence.add(f"fig:{number}", "missing", "applicable_term_version")
    return cells
