"""Select FIG 95 only from documented involvement at the action date."""

import json
from datetime import date

from los.originator_evidence import strict_date, valid_identifier
from los.reports.hmda_register_evidence import Evidence
from los.runtime import Runtime

GAP = "The action-date mortgage originator and identifier evidence needs review."


def originator_cell(rt: Runtime, request_id: str, action_date: date, evidence: Evidence | None = None):
    """Use explicit scoped evidence; no inference from assignment or a profile alone."""
    if not isinstance(action_date, date):
        return None
    rows = rt.conn.execute(
        "SELECT id FROM mortgage_originator_involvement WHERE credit_request_id = ? ORDER BY rowid", (request_id,)
    ).fetchall()
    if not rows:
        return None
    candidates = []
    for row in rows:
        key = row["id"]
        correction = rt.conn.execute(
            "SELECT * FROM hmda_originator_correction WHERE credit_request_id=? "
            "AND action_date=? AND prior_involvement_id=? AND disposition='applied'",
            (request_id, action_date.isoformat(), key),
        ).fetchone()
        if correction:
            action_fact = rt.store.get("application", correction["application_id"], "action_taken_date")
            if action_fact is None or action_fact.fact_id != correction["action_fact_id"]:
                return ["", GAP]
            for prefix in ("prior", "successor"):
                expected = json.loads(correction[f"{prefix}_versions"])
                involved = correction[f"{prefix}_involvement_id"]
                for attr, fact_id in expected.items():
                    current = rt.store.get("mortgage_originator_involvement", involved, attr)
                    if (current.fact_id if current else None) != fact_id:
                        return ["", GAP]
            if evidence is not None:
                evidence.add("fig:95", "correction", correction["correction_id"])
            continue
        versions = {
            attr: rt.store.get("mortgage_originator_involvement", key, attr)
            for attr in ("originator_user_id", "nmlsr_identifier", "reporting_basis")
        }
        if evidence is not None:
            evidence.add("fig:95", "entity", key, name="mortgage_originator_involvement")
            for attr, version in versions.items():
                if version is not None:
                    evidence.add("fig:95", "fact", version.fact_id, name=attr)
        basis = versions["reporting_basis"].value if versions["reporting_basis"] else None
        if not isinstance(basis, dict):
            return ["", GAP]
        start, end, assessed = (strict_date(basis.get(x)) for x in ("effective_from", "effective_to", "assessed_on"))
        if not start or not assessed or (basis.get("effective_to") is not None and not end):
            return ["", GAP]
        if start > action_date or (end is not None and end < action_date):
            continue
        if (
            basis.get("acted_as_mlo") is not True
            or not isinstance(basis.get("source"), str)
            or not basis["source"].strip()
        ):
            return ["", GAP]
        if not versions["originator_user_id"] or not versions["originator_user_id"].value:
            return ["", GAP]
        candidates.append((versions, basis))
    if not candidates:
        return ["", GAP]
    if len(candidates) > 1:
        if any(not isinstance(b.get("primary_responsibility"), bool) for _, b in candidates):
            return ["", GAP]
        selected = [(v, b) for v, b in candidates if b["primary_responsibility"]]
        if (
            len(selected) != 1
            or not isinstance(selected[0][1].get("primary_selection_source"), str)
            or not selected[0][1]["primary_selection_source"].strip()
            or not isinstance(selected[0][1].get("written_policy_source"), str)
            or not selected[0][1]["written_policy_source"].strip()
        ):
            return ["", GAP]
    else:
        selected = candidates
    versions, basis = selected[0]
    identifier = versions["nmlsr_identifier"].value if versions["nmlsr_identifier"] else None
    id_source = basis.get("identifier_source")
    if (
        valid_identifier(identifier)
        and basis.get("identifier_not_assigned") is not True
        and isinstance(id_source, str)
        and id_source.strip()
    ):
        return [identifier, ""]
    if (
        identifier is None
        and basis.get("identifier_not_assigned") is True
        and basis.get("identifier_not_required") is True
    ):
        return ["NA", ""]
    return ["", GAP]
