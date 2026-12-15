"""The simulated credit bureau: a score from a tax ID, and one credit report with one score for a party.

Specification Part II section 3.6 (`CREDIT_REPORT`), requirements 020, 171 and 172. Decisions D-3 and P-14: the
bureau is fictional. This module makes no network call. The tester chooses the score with the tax ID.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from los.db.connection import transaction
from los.errors import FactError
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.services.facts import application_of, create_row, record_facts
from los.spec import implements
from los.types import UNKNOWN
from los.workflow.events import record_event, register_event_type

FACTORS_FILE = "credit_bureau_factors.csv"
SOURCE = "third_party"
INDIVIDUAL = "individual"
register_event_type("credit_report_received", "A credit report was received.")
register_event_type("mla_fictional_bureau_indicator", "A fictional bureau returned a simulated MLA indicator.")
# The score range of decision D-3. The parameters `credit_bureau_score_min` and `..._max` hold the same values.
SCORE_MIN = 300
SCORE_MAX = 850
MIN_DIGITS = 4


@dataclass(frozen=True)
class Factor:
    """One key factor of a score band. `rank` 1 is the most important."""

    band_min: int
    band_max: int
    rank: int
    code: str
    text: str


@dataclass(frozen=True)
class Score:
    """The score of a tax ID and its key factors, the most important first."""

    score: int
    factors: tuple[Factor, ...]


@dataclass(frozen=True)
class PulledReport:
    """The rows that one pull made."""

    credit_report_id: str
    credit_score_id: str
    score: int


def load_factors(reference_dir: str | Path) -> list[Factor]:
    """Read the table of key factors by score band."""
    with (Path(reference_dir) / FACTORS_FILE).open(encoding="utf-8", newline="") as handle:
        return [
            Factor(int(r["band_min"]), int(r["band_max"]), int(r["rank"]), r["code"], r["text"])
            for r in csv.DictReader(handle)
        ]


def factors_for(score: int, factors: list[Factor]) -> tuple[Factor, ...]:
    """Return the key factors of the band that holds the score, in rank order."""
    return tuple(sorted((f for f in factors if f.band_min <= score <= f.band_max), key=lambda f: f.rank))


@implements("172")
def score_tax_id(tax_id: str, reference_dir: str | Path, *, low: int = SCORE_MIN, high: int = SCORE_MAX) -> Score:
    """Give the score and the key factors of a tax ID. The same tax ID always gives the same result.

    The last three digits are the score when they are in the range. If not, the score is `low` plus the last
    four digits modulo the number of scores in the range. The error does not show the tax ID.
    """
    digits = re.sub(r"[^0-9]", "", tax_id)
    if len(digits) < MIN_DIGITS:
        raise FactError("The tax ID of the party does not have enough digits for a credit report.")
    last_three = int(digits[-3:])
    score = last_three if low <= last_three <= high else low + int(digits[-4:]) % (high - low + 1)
    return Score(score, factors_for(score, load_factors(reference_dir)))


def _parameter(rt: Runtime, name: str):
    integer_names = {"credit_bureau_score_min", "credit_bureau_score_max"}
    checked_names = {
        "credit_bureau_name",
        "credit_bureau_address",
        "credit_bureau_phone",
        "credit_bureau_score_name",
        "credit_bureau_score_version",
        *integer_names,
    }
    if name in checked_names:
        from los.rules.sources import DatabaseSource
        from los.suite_data import read_los_setting, select_approved_local_parameter

        source = DatabaseSource(rt.conn, rt.catalog, rt.params)
        if source.binding_status() != "legacy":
            selected = read_los_setting(
                rt.conn,
                "policy.native." + name,
                rt.clock.today(),
                unit="count" if name in integer_names else "none",
                selector="effective_date",
                value_type="integer" if name in integer_names else "text",
            )
            if (
                selected is None
                or source.binding_status() != "matched"
                or selected.bundle_id != source.matched_release()
                or (name in integer_names and type(selected.value) is not int)
                or (
                    name not in integer_names
                    and (not isinstance(selected.value, str) or not selected.value.strip() or selected.value == UNKNOWN)
                )
            ):
                raise FactError(f"The parameter '{name}' has no verified dated value.")
            if name in integer_names | {"credit_bureau_score_name", "credit_bureau_score_version"}:
                local = select_approved_local_parameter(
                    rt.conn, name=name, as_of=rt.clock.today(), baseline=selected, observed_at=rt.clock.now()
                )
                if local.status == "review":
                    raise FactError(f"The parameter '{name}' has no verified dated value.")
                return local.value
            return selected.value
    found = rt.params.get(name, rt.clock.today())
    if found is None:
        raise FactError(f"The parameter '{name}' has no value for today.")
    return found[0]


def simulator_range(rt: Runtime) -> tuple[int, int]:
    """Return today's checked fictional simulator range."""
    from los.rules.sources import DatabaseSource

    matched = DatabaseSource(rt.conn, rt.catalog, rt.params).binding_status() != "legacy"
    low = _parameter(rt, "credit_bureau_score_min")
    high = _parameter(rt, "credit_bureau_score_max")
    if matched and (type(low) is not int or type(high) is not int or low < 0 or high < low or high > 999):
        raise FactError("The fictional bureau score range needs review.")
    return low, high


def _subject(rt: Runtime, party_id: str, application_id: str) -> str:
    """Return the tax ID of the party. Refuse a party that the bureau does not report on."""
    on_application = rt.conn.execute(
        "SELECT 1 FROM application_party WHERE application_id = ? AND party_id = ?", (application_id, party_id)
    ).fetchone()
    if on_application is None:
        raise FactError("The party is not on the application.")
    kind = rt.store.get("party", party_id, "party_kind")
    if kind is None or kind.value != INDIVIDUAL:
        raise FactError("The credit bureau gives a report only for a person, not for a legal entity.")
    tax_id = rt.store.get("party", party_id, "tax_id")
    if tax_id is None or tax_id.value == UNKNOWN:
        raise FactError("The party has no tax ID. Record the tax ID before you get a credit report.")
    return tax_id.value


@implements("020", "171", "172")
def pull_report(
    rt: Runtime,
    party_id: str,
    *,
    application_id: str,
    permissible_purpose: str,
    by: str,
    credit_request_id: str | None = None,
) -> PulledReport:
    """Record one `credit_report` and one `credit_score` for a party of an application.

    The facts `used_in_decision` and `used_in_pricing` are `Unknown`: no decision or pricing used the report yet.
    """
    tax_id = _subject(rt, party_id, application_id)
    if credit_request_id is not None:
        request = rt.conn.execute(
            "SELECT application_id FROM credit_request WHERE id=?", (credit_request_id,)
        ).fetchone()
        if request is None or request[0] != application_id or permissible_purpose != "credit_transaction":
            raise FactError(
                "A simulated indicator requires the originating credit request and credit transaction purpose."
            )
        links = rt.conn.execute(
            "SELECT id FROM application_party WHERE application_id=? AND party_id=?", (application_id, party_id)
        ).fetchall()
        if not any(
            (role := rt.store.get("application_party", link[0], "role"))
            and role.value in ("applicant", "co_applicant", "borrower", "co_borrower")
            and (liability := rt.store.get("application_party", link[0], "liability"))
            and liability.value == "primary"
            for link in links
        ):
            raise FactError("The fictional indicator requires a primary applicant on this application.")
    from los.rules.sources import DatabaseSource

    matched = DatabaseSource(rt.conn, rt.catalog, rt.params).binding_status() != "legacy"
    low, high = simulator_range(rt)
    result = score_tax_id(tax_id, rt.reference_dir, low=low, high=high)
    if matched and not result.factors:
        raise FactError("The fictional bureau score has no configured factor band.")
    report = {
        "cra_name": _parameter(rt, "credit_bureau_name"),
        "cra_address": _parameter(rt, "credit_bureau_address"),
        "cra_phone": _parameter(rt, "credit_bureau_phone"),
        "pulled_at": rt.clock.now(),
        "permissible_purpose": permissible_purpose,
        "used_in_decision": UNKNOWN,
        "used_in_pricing": UNKNOWN,
    }
    score = {
        "score": result.score,
        "model_name": _parameter(rt, "credit_bureau_score_name"),
        "model_version": _parameter(rt, "credit_bureau_score_version"),
        "score_date": rt.clock.today(),
        "range_low": low,
        "range_high": high,
        # The notice prints each factor as it is stored, so the fact holds the text and not the code.
        "key_factors": [factor.text for factor in result.factors],
    }
    today = rt.clock.today()
    with transaction(rt.conn):
        report_id = create_row(rt, "credit_report", by=by, parents={"party_id": party_id})
        record_facts(rt, "credit_report", report_id, report, by=by, source=SOURCE, as_of_date=today)
        score_id = create_row(rt, "credit_score", by=by, parents={"credit_report_id": report_id})
        record_facts(rt, "credit_score", score_id, score, by=by, source=SOURCE, as_of_date=today)
        record_event(
            rt,
            application_id,
            "credit_report_received",
            by=by,
            occurred_at=report["pulled_at"],
            payload={"party_id": party_id, "credit_report_id": report_id, "source": SOURCE},
        )
        if credit_request_id is not None:
            # Fixed invented output for the demo; it is not derived from or a claim about a real person.
            record_event(
                rt,
                application_id,
                "mla_fictional_bureau_indicator",
                by=by,
                occurred_at=report["pulled_at"],
                payload={
                    "credit_request_id": credit_request_id,
                    "party_id": party_id,
                    "credit_report_id": report_id,
                    "method": "fictional_bureau",
                    "result": "covered",
                    "source": "fictional_bureau",
                },
            )
        for found in application_of(rt, "party", party_id):
            run_rules(rt, found, by=by)
    return PulledReport(report_id, score_id, result.score)
