"""The lineage query (control IC-4).

A value on a report comes from a determination or from a fact. A determination records the fact versions,
the parameter versions and the earlier determinations that it read. `lineage` follows them, to any depth, to the
fact versions with their source, the user who collected them and the supporting document.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, replace
from typing import Any

from los import monitoring
from los.errors import FactError
from los.reports import hmda
from los.rules import determinations
from los.rules.determinations import Determination
from los.runtime import Runtime
from los.spec import implements


@dataclass(frozen=True)
class FactSource:
    """One fact version with its origin. `key` is `entity:id:attribute`. `value` is the stored text."""

    key: str
    fact_id: int
    value: str
    source: str
    collected_by: str
    collected_at: str
    verification_status: str
    supporting_document_id: str | None
    superseded_at: str | None


@dataclass(frozen=True)
class ParameterVersion:
    """One parameter version that a determination read."""

    name: str
    version: str
    value: str
    effective_from: str
    approved_by: str


@dataclass(frozen=True)
class Lineage:
    """A determination with what it read. `earlier` holds the lineage of each determination that it read."""

    determination: Determination
    facts: tuple[FactSource, ...]
    parameters: tuple[ParameterVersion, ...]
    earlier: tuple[Lineage, ...]
    release_history: dict[str, Any] | None = None

    def all_facts(self) -> list[FactSource]:
        """Each fact version of this determination and of all earlier ones."""
        found = list(self.facts)
        for item in self.earlier:
            found.extend(item.all_facts())
        return found


@dataclass(frozen=True)
class ValueLineage:
    """A report value and its sources. Locked views omit later supersession timestamps."""

    report: str
    key: str
    field: str
    value: Any
    lineage: Lineage | None
    fact: FactSource | None
    facts: tuple[FactSource, ...] = ()
    parameters: tuple[ParameterVersion, ...] = ()
    references: tuple[dict[str, Any], ...] = ()
    determinations: tuple[Lineage, ...] = ()


def _locked_hmda_value(
    rt: Runtime, key: str, field: str, quarter: str | None, *, by: str, user_roles: tuple[str, ...]
) -> ValueLineage | None:
    """Read the stored row and its captured IDs, never current source versions."""
    rows = rt.conn.execute(
        'SELECT r.quarter, r.application_id, r."row" FROM hmda_register_row r '
        "JOIN hmda_quarter_lock l ON l.quarter = r.quarter "
        "WHERE r.credit_request_id = ? ORDER BY r.quarter",
        (key,),
    ).fetchall()
    if quarter is not None:
        rows = [row for row in rows if row["quarter"] == quarter]
        if not rows:
            raise FactError(f"The register has no locked row for quarter '{quarter}'.")
    elif len(rows) > 1:
        raise FactError("The register has more than one locked row; specify the quarter.")
    if not rows:
        return None
    row = rows[0]
    if field == "monitoring" or field.startswith("monitoring."):
        raise FactError("Choose one party and one monitoring field for lineage.")
    if field.startswith("monitoring:"):
        parts = field.split(":")
        if len(parts) != 3 or not parts[1] or not parts[2]:
            raise FactError("Choose one party and one monitoring field for lineage.")
        monitoring.authorize_lineage_read(rt, row["application_id"], parts[1], by=by, user_roles=user_roles)
    has_table = rt.conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'hmda_register_lineage'"
    ).fetchone()
    captured = (
        rt.conn.execute(
            "SELECT sources FROM hmda_register_lineage WHERE credit_request_id = ? AND quarter = ?",
            (key, row["quarter"]),
        ).fetchone()
        if has_table
        else None
    )
    if captured is None:
        raise FactError("Lineage was not captured for this legacy locked register row.")
    sources = json.loads(captured["sources"])
    references = sources.get(field)
    if not isinstance(references, list) or not references:
        raise FactError(f"Lineage for the locked register field '{field}' is unavailable.")
    value: Any = json.loads(row["row"])
    path = (
        ["monitoring", *field.split(":")[1:]]
        if field.startswith("monitoring:")
        else (["fig_values", field.split(":", 1)[1]] if field.startswith("fig:") else field.split("."))
    )
    for part in path:
        if not isinstance(value, dict) or part not in value:
            raise FactError(f"The locked register field '{field}' is unavailable.")
        value = value[part]
    if field.startswith("fig:") and isinstance(value, list):
        value = value[0] if value else None
    facts: list[FactSource] = []
    params: list[ParameterVersion] = []
    captured_lineages: list[Lineage] = []
    for ref in references:
        if ref.get("kind") == "fact":
            fact_scope = rt.conn.execute(
                "SELECT entity, entity_id FROM fact WHERE fact_id = ?", (ref.get("id"),)
            ).fetchone()
            if fact_scope and fact_scope["entity"] == "monitoring_information":
                if not field.startswith("monitoring:"):
                    raise FactError("Restricted monitoring lineage requires a party-qualified field.")
                owner = rt.conn.execute(
                    "SELECT application_id, party_id FROM monitoring_information WHERE id = ?",
                    (fact_scope["entity_id"],),
                ).fetchone()
                if owner is None or owner["application_id"] != row["application_id"] or owner["party_id"] != parts[1]:
                    raise FactError("The captured monitoring source does not match this party.")
            found_fact = _fact_version(rt, str(ref.get("id")))
            if found_fact is None:
                raise FactError("A captured fact version is unavailable.")
            facts.append(replace(found_fact, superseded_at=None))
        elif ref.get("kind") == "parameter":
            found_parameter = _parameter_version(rt, str(ref.get("name", "")), str(ref.get("id")))
            if found_parameter is None:
                raise FactError("A captured parameter version is unavailable.")
            params.append(found_parameter)
        elif ref.get("kind") == "determination":
            found = rt.conn.execute(
                "SELECT * FROM determination WHERE determination_id = ?", (ref.get("id"),)
            ).fetchone()
            if found is None:
                raise FactError("A captured determination version is unavailable.")
            # Direct fact and parameter IDs were saved by the determination itself.
            # Earlier determination IDs are not saved there; do not infer them.
            captured = replace(determinations._from_row(found), superseded_at=None)  # noqa: SLF001
            direct_facts_list = []
            for fact_id in captured.facts_read.values():
                scope = rt.conn.execute("SELECT entity FROM fact WHERE fact_id = ?", (fact_id,)).fetchone()
                if scope and scope["entity"] == "monitoring_information":
                    raise FactError("Restricted monitoring lineage requires a party-qualified field.")
                item = _fact_version(rt, str(fact_id))
                if item is None:
                    raise FactError("A captured determination fact version is unavailable.")
                direct_facts_list.append(replace(item, superseded_at=None))
            direct_facts = tuple(direct_facts_list)
            direct_params_list = []
            for name, version in captured.params_read.items():
                item = _parameter_version(rt, name, str(version))
                if item is None:
                    raise FactError("A captured determination parameter version is unavailable.")
                direct_params_list.append(item)
            captured_lineages.append(Lineage(captured, direct_facts, tuple(direct_params_list), ()))
    return ValueLineage(
        "hmda",
        key,
        field,
        value,
        captured_lineages[0] if captured_lineages else None,
        facts[0] if facts else None,
        tuple(facts),
        tuple(params),
        tuple(references),
        tuple(captured_lineages),
    )


def _source_of(row: sqlite3.Row) -> FactSource:
    return FactSource(
        key=f"{row['entity']}:{row['entity_id']}:{row['attribute']}",
        fact_id=row["fact_id"],
        value=row["value"],
        source=row["source"],
        collected_by=row["collected_by"],
        collected_at=row["collected_at"],
        verification_status=row["verification_status"],
        supporting_document_id=row["supporting_document_id"],
        superseded_at=row["superseded_at"],
    )


def _fact_version(rt: Runtime, fact_id: str) -> FactSource | None:
    row = rt.conn.execute("SELECT * FROM fact WHERE fact_id = ?", (fact_id,)).fetchone()
    return _source_of(row) if row else None


def _parameter_version(rt: Runtime, name: str, version: str) -> ParameterVersion | None:
    if version.startswith("annual:"):
        row = rt.conn.execute(
            "SELECT value, source FROM annual_table WHERE annual_table_id = ?", (version.split(":", 1)[1],)
        ).fetchone()
        return ParameterVersion(name, version, row["value"], "", row["source"]) if row else None
    row = rt.conn.execute(
        "SELECT value, effective_from, approved_by FROM parameter WHERE parameter_version_id = ?", (version,)
    ).fetchone()
    return ParameterVersion(name, version, row["value"], row["effective_from"], row["approved_by"]) if row else None


def _build(rt: Runtime, found: Determination, seen: frozenset[int]) -> Lineage:
    facts = [f for f in (_fact_version(rt, v) for v in found.facts_read.values()) if f is not None]
    parameters = [
        p for p in (_parameter_version(rt, n, str(v)) for n, v in sorted(found.params_read.items())) if p is not None
    ]
    earlier: list[Lineage] = []
    for key in sorted(found.outcomes_read):
        rule_id, _, subject_id = key.partition(":")
        row = rt.conn.execute(
            "SELECT * FROM determination WHERE rule_id = ? AND subject_id = ? AND determination_id < ?"
            " ORDER BY determination_id DESC LIMIT 1",
            (rule_id, subject_id, found.determination_id),
        ).fetchone()
        before = determinations._from_row(row) if row else None  # noqa: SLF001
        if before is not None and before.determination_id not in seen:
            earlier.append(_build(rt, before, seen | {before.determination_id}))
    history = rt.conn.execute(
        "SELECT bundle_id, status, reads_json FROM rdd_determination_history WHERE determination_id = ?",
        (found.determination_id,),
    ).fetchone()
    evidence = (
        {"bundle_id": history["bundle_id"], "status": history["status"], "reads": json.loads(history["reads_json"])}
        if history
        else {"bundle_id": None, "status": "unavailable", "reads": []}
    )
    return Lineage(found, tuple(facts), tuple(parameters), tuple(earlier), evidence)


def snapshot_release_history(rt: Runtime, loan_id: str) -> dict[str, Any]:
    """Return the evidence captured at booking or mark old snapshots unavailable."""
    row = rt.conn.execute(
        "SELECT bundle_id, evidence_json FROM rdd_snapshot_history WHERE loan_id = ?", (loan_id,)
    ).fetchone()
    if row is None:
        return {"status": "unavailable", "bundle_id": None, "determinations": []}
    return {"status": "captured", "bundle_id": row[0], "determinations": json.loads(row[1])}


def determination_at(rt: Runtime, rule_id: str, subject_id: str, at: str | None = None) -> Determination | None:
    """The determination of a rule for a subject that was the newest one at the time `at` (now when `None`)."""
    if at is None:
        return determinations.current(rt.conn, rule_id, subject_id)
    row = rt.conn.execute(
        "SELECT * FROM determination WHERE rule_id = ? AND subject_id = ? AND evaluated_at <= ?"
        " ORDER BY determination_id DESC LIMIT 1",
        (rule_id, subject_id, at),
    ).fetchone()
    return determinations._from_row(row) if row else None  # noqa: SLF001


@implements("IC-4")
def lineage(rt: Runtime, determination_id: int) -> Lineage:
    """The determination, its fact versions, its parameter versions and the earlier determinations that it read."""
    row = rt.conn.execute("SELECT * FROM determination WHERE determination_id = ?", (determination_id,)).fetchone()
    if row is None:
        raise FactError(f"The determination {determination_id} does not exist.")
    found = determinations._from_row(row)  # noqa: SLF001
    return _build(rt, found, frozenset({found.determination_id}))


# -- the values of the reports --------------------------------------------------------------------

# {register field: (entity, attribute, where the entity ID comes from)}
_HMDA_FACTS = {
    "application_date": ("application", "received_at", "application"),
    "action_taken": ("application", "action_taken", "application"),
    "action_date": ("application", "action_taken_date", "application"),
    "loan_amount": ("credit_request", "note_amount", "request"),
    "occupancy": ("collateral", "occupancy", "collateral"),
    "census_tract": ("collateral", "census_tract", "collateral"),
    "lien_status": ("collateral_link", "lien_position", "link"),
    "rate_spread": ("pricing_terms", "rate_spread", "pricing"),
}
_HMDA_DETERMINATIONS = {
    "loan_purpose": "AR-08",
    "business_purpose_flag": "AR-08",
    "hpml": "AR-05",
    "rate_spread": "AR-05",
}


def _current_fact(rt: Runtime, entity: str, entity_id: str, attribute: str) -> FactSource | None:
    row = rt.conn.execute(
        "SELECT * FROM fact WHERE entity = ? AND entity_id = ? AND attribute = ? AND superseded_at IS NULL",
        (entity, entity_id, attribute),
    ).fetchone()
    return _source_of(row) if row else None


def _hmda_value(rt: Runtime, credit_request_id: str, field: str) -> ValueLineage:
    owner = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone()
    if owner is None:
        raise FactError(f"The credit request '{credit_request_id}' does not exist.")
    link = hmda.chosen_link(rt, credit_request_id)
    pricing = rt.conn.execute(
        "SELECT id FROM pricing_terms WHERE credit_request_id = ? ORDER BY rowid DESC", (credit_request_id,)
    ).fetchall()
    ids = {
        "application": owner["application_id"],
        "request": credit_request_id,
        "link": link[0] if link else "",
        "collateral": link[1] if link else "",
    }
    found_fact = None
    if field in _HMDA_FACTS:
        entity, attribute, where = _HMDA_FACTS[field]
        candidates = [p["id"] for p in pricing] if where == "pricing" else [ids[where]]
        if field == "loan_amount":
            attributes = ("note_amount", "commitment_amount", "approved_amount", "requested_amount")
        else:
            attributes = (attribute,)
        for candidate in candidates:
            for name in attributes:
                found_fact = found_fact or _current_fact(rt, entity, candidate, name)
    found_lineage = None
    if field in _HMDA_DETERMINATIONS:
        found = determinations.current(rt.conn, _HMDA_DETERMINATIONS[field], credit_request_id)
        if found is not None:
            found_lineage = lineage(rt, found.determination_id)
    if field == "income_thousands":
        inputs = hmda.income_inputs(rt, hmda.applicant_ids(rt, owner["application_id"]))
        sources = tuple(source for fact in inputs if (source := _fact_version(rt, str(fact.fact_id))) is not None)
        if sources:
            return ValueLineage(
                "hmda", credit_request_id, field, hmda.income_thousands(inputs), None, sources[0], sources
            )
    if found_fact is None and found_lineage is None:
        raise FactError(f"The register field '{field}' has no fact or determination behind it.")
    return ValueLineage(
        "hmda", credit_request_id, field, found_fact.value if found_fact else None, found_lineage, found_fact
    )


def _ybs_value(rt: Runtime, loan_id: str, field: str) -> ValueLineage:
    if field not in ("young", "beginning", "small"):
        raise FactError(f"'{field}' is not a YBS flag.")
    snapshot = rt.conn.execute(
        "SELECT written_at, content FROM origination_snapshot WHERE loan_id = ?", (loan_id,)
    ).fetchone()
    owner = rt.conn.execute("SELECT credit_request_id FROM loan WHERE id = ?", (loan_id,)).fetchone()
    if snapshot is None or owner is None:
        raise FactError(f"The loan '{loan_id}' has no origination snapshot.")
    found = None
    for item in json.loads(snapshot["content"]).get("determinations", []):
        if isinstance(item, dict) and item.get("rule_id") == "AR-14" and "determination_id" in item:
            found = rt.conn.execute(
                "SELECT * FROM determination WHERE determination_id = ?", (item["determination_id"],)
            ).fetchone()
            found = determinations._from_row(found) if found else None  # noqa: SLF001
    if found is None:
        found = determination_at(rt, "AR-14", owner["credit_request_id"], snapshot["written_at"])
    if found is None:
        raise FactError(f"The loan '{loan_id}' has no AR-14 determination.")
    return ValueLineage("ybs", loan_id, field, found.details.get(field), lineage(rt, found.determination_id), None)


@implements("IC-4")
def lineage_of_report_value(
    rt: Runtime,
    report: str,
    key: str,
    field: str,
    *,
    quarter: str | None = None,
    by: str = "",
    user_roles: tuple[str, ...] = (),
) -> ValueLineage:
    """Resolve one value of a report to its determination and its fact.

    `report` is `hmda` (`key` is a credit request ID, `field` a register field) or `ybs` (`key` is a loan ID,
    `field` is `young`, `beginning` or `small`).
    """
    if report == "hmda":
        locked = _locked_hmda_value(rt, key, field, quarter, by=by, user_roles=user_roles)
        if locked is not None:
            return locked
        return _hmda_value(rt, key, field)
    if report == "ybs":
        return _ybs_value(rt, key, field)
    raise FactError(f"'{report}' is not a report. Use 'hmda' or 'ybs'.")
