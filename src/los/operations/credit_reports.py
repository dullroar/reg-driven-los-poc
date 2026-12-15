"""Credit report operations: get a report from the simulated credit bureau, and list the reports of a party.

Specification Part II section 3.6, requirements 020, 171 and 172. An operation here reads the call and calls
one service function. It holds no rule and no threshold.
"""

from __future__ import annotations

from typing import Any

from los.errors import FactError
from los.operations.applications import current_values
from los.operations.registry import Call, NotFound, operation
from los.services import credit_bureau

_USE_FLAGS = ("used_in_decision", "used_in_pricing")


def _exists(call: Call, entity: str, entity_id: str) -> str:
    if call.rt.conn.execute(f'SELECT 1 FROM "{entity}" WHERE id = ?', (entity_id,)).fetchone() is None:  # read model
        raise NotFound(f"there is no {entity} {entity_id}")
    return entity_id


def _factors(stored: Any, codes: dict[str, str]) -> list[dict[str, str | None]]:
    """Give each stored factor with its code. A factor that a user typed has no code."""
    if stored is None:
        return []
    items = stored if isinstance(stored, list) else [stored]
    return [{"code": codes.get(str(item)), "text": str(item)} for item in items]


@operation(
    "credit_reports.pull",
    "POST",
    "/parties/{party_id}/credit-reports/pull",
    summary="Get a credit report from the simulated credit bureau",
    roles=("loan_officer", "customer_service_rep"),
    body={"permissible_purpose": "Code", "application_id": "Id", "credit_request_id": "Id?"},
)
def pull(call: Call) -> dict:
    """Result: `{"ok": true, "credit_report_id", "credit_score_id", "score"}`. The bureau is fictional and no call
    leaves the computer. An optional exact credit request for a primary applicant and credit-transaction purpose
    produces a fixed fictional MLA indicator, not a real screening result or statutory safe harbor. A successful pull
    records `credit_report_received` for the originating application, with
    the party and report IDs, source, and receipt time. 404 for an unknown party or application.
    422 `invalid_fact` (nothing written) for a party
    that is not on the application, is not a person or has no tax ID, and for an unknown purpose."""
    party_id = _exists(call, "party", call.path["party_id"])
    application_id = _exists(call, "application", call.body["application_id"])
    pulled = credit_bureau.pull_report(
        call.rt,
        party_id,
        application_id=application_id,
        permissible_purpose=call.body["permissible_purpose"],
        credit_request_id=call.body.get("credit_request_id"),
        by=call.user["user_id"],
    )
    return {
        "ok": True,
        "credit_report_id": pulled.credit_report_id,
        "credit_score_id": pulled.credit_score_id,
        "score": pulled.score,
    }


@operation(
    "credit_reports.list", "GET", "/parties/{party_id}/credit-reports", summary="List the credit reports of a party"
)
def list_reports(call: Call) -> dict:
    """Result: `{"items": [{"credit_report_id", "cra_name", "cra_address", "cra_phone", "pulled_at",
    "permissible_purpose", "used_in_decision", "used_in_pricing", "source", "scores": [{"credit_score_id", "score",
    "model_name", "model_version", "score_date", "range_low", "range_high", "key_factors": [{"code", "text"}]}]}]}`,
    the oldest report first. A value that is not on file is null. `code` is null for a factor that the bureau of
    the demonstration did not make. 404 for an unknown party. The appraiser cannot call it."""
    rt = call.rt
    party_id = _exists(call, "party", call.path["party_id"])
    codes = {factor.text: factor.code for factor in credit_bureau.load_factors(rt.reference_dir)}
    items = []
    for row in rt.conn.execute(  # read model
        "SELECT id FROM credit_report WHERE party_id = ? ORDER BY rowid", (party_id,)
    ).fetchall():
        facts = rt.store.current("credit_report", row[0])
        report = {name: fact.value for name, fact in facts.items()}
        scores = []
        for score_row in rt.conn.execute(  # read model
            "SELECT id FROM credit_score WHERE credit_report_id = ? ORDER BY rowid", (row[0],)
        ).fetchall():
            score = current_values(call, "credit_score", score_row[0])
            scores.append(
                {
                    "credit_score_id": score_row[0],
                    **{
                        name: score.get(name)
                        for name in (
                            "score",
                            "model_name",
                            "model_version",
                            "score_date",
                            "range_low",
                            "range_high",
                        )
                    },
                    "key_factors": _factors(score.get("key_factors"), codes),
                }
            )
        # The product sets the use flags later. They do not say where the report came from (P-14).
        sources = sorted({fact.source for name, fact in facts.items() if name not in _USE_FLAGS})
        items.append(
            {
                "credit_report_id": row[0],
                **{
                    name: report.get(name)
                    for name in (
                        "cra_name",
                        "cra_address",
                        "cra_phone",
                        "pulled_at",
                        "permissible_purpose",
                        "used_in_decision",
                        "used_in_pricing",
                    )
                },
                "source": sources[0] if len(sources) == 1 else None,
                "scores": scores,
            }
        )
    result = {"items": items}
    if call.query.get("simulator_range") == "true":
        try:
            low, high = credit_bureau.simulator_range(rt)
        except FactError:
            result["simulator_range"] = None
        else:
            result["simulator_range"] = {"low": low, "high": high}
    return result
