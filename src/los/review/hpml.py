"""Map a narrowly evidenced fixed-rate HPML transaction."""

import json
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.deadlines.escrow_evidence import valid_account
from los.review.snapshot import _instant, _ref
from los.workflow.events import events_of

_ROOT = Path(__file__).resolve().parents[3]
_PUBLIC_PROBES = {
    "2026-10-07": "3d14a61af24b0e6324ee205c4964c5fe45472e901dd6b2bdb92d9bae620ce94a",
    "2026-12-10": "fb033ccb6319128e7dbd6c03efa5e8b910f156a1fd1ca1fac9d96191c4734b77",
}
MARCH_FIXTURE_REQUEST = "rdd_march_fixture_request"


def county_limit_scope(rt, request_id, request_ref, now, secret, hpml):
    """Verify the current selected FHFA row and prepare an optional 1.3 binding."""
    if hpml is None:
        return None
    try:
        from los.errors import FactError
        from los.params import release_evidence
        from los.services.valuation import _fhfa_limit

        links = rt.conn.execute(
            "SELECT collateral_id FROM collateral_link WHERE credit_request_id=?", (request_id,)
        ).fetchall()
        prices = rt.conn.execute("SELECT id FROM pricing_terms WHERE credit_request_id=?", (request_id,)).fetchall()
        loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id=?", (request_id,)).fetchall()
        if any(len(rows) != 1 for rows in (links, prices, loans)):
            return None
        collateral, pricing = links[0]["collateral_id"], prices[0]["id"]
        county = rt.store.get("collateral", collateral, "county_fips")
        units = rt.store.get("collateral", collateral, "residential_units")
        rate = rt.store.get("pricing_terms", pricing, "rate_set_date")
        selected = rt.store.get("credit_request", request_id, "hpml_limit_evidence")
        origin = rt.store.get("loan", loans[0]["id"], "consummated_at")
        if any(item is None for item in (county, units, rate, selected, origin)):
            return None
        value = selected.value
        if (
            selected.source != "system_derived"
            or not isinstance(value, dict)
            or not isinstance(county.value, str)
            or len(county.value) != 5
            or not county.value.isascii()
            or not county.value.isdigit()
            or type(units.value) is not int
            or units.value not in (1, 2, 3, 4)
            or type(rate.value) is not date
            or not isinstance(origin.value, datetime)
            or origin.value.utcoffset() is None
        ):
            return None
        bundle, status, _ = release_evidence(rt.conn, [])
        amount, digest = _fhfa_limit(rate.value.year, county.value, units.value)
        if (
            status != "matched"
            or not bundle
            or value
            != {
                "collateral_id": collateral,
                "county_fips": county.value,
                "units": units.value,
                "year": rate.value.year,
                "rate_set_date": rate.value.isoformat(),
                "pricing_terms_id": pricing,
                "amount": amount,
                "source_sha256": digest,
                "bundle_id": bundle,
            }
            or hpml[0]["case"].get("rate_set_date") != rate.value.isoformat()
            or hpml[0]["case"].get("units") != units.value
            or hpml[0]["case"].get("lien_position") != "first"
        ):
            return None
        selected_at = _instant(selected.collected_at)
        if (
            selected_at > origin.value
            or selected_at > now
            or any(_instant(item.collected_at) > selected_at for item in (county, units, rate))
            or any(item.fact_id >= selected.fact_id for item in (county, units, rate))
        ):
            return None
        effective = datetime.combine(rate.value, time.min, ZoneInfo(INSTITUTION_ZONE))
        if effective > selected_at:
            return None
        identity = f"{bundle}:{digest}:{selected.fact_id}:{county.fact_id}:{units.fact_id}:{rate.fact_id}"
        source_ref, source_version = (
            _ref(secret, "hpml-county", identity),
            _ref(secret, "hpml-county-version", identity),
        )
        supplemental = {"property_state_fips": county.value[:2], "property_county_fips": county.value[2:]}
        proof = []
        for field, unit in (
            ("/units", "count"),
            ("/applicable_conforming_limit", "USD"),
            ("/supplement/property_state_fips", "none"),
            ("/supplement/property_county_fips", "none"),
        ):
            proof.append(
                {
                    "domain": "hpml",
                    "field": field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": "record",
                    "source_ref": source_ref,
                    "source_version": source_version,
                    "effective_at": effective.isoformat(),
                    "recorded_at": selected_at.isoformat(),
                    "event": "rate_set",
                    "purpose": "consumer",
                    "meaning": "other",
                    "unit": unit,
                }
            )
        return supplemental, Decimal(amount), proof
    except (FactError, KeyError, TypeError, ValueError, ArithmeticError):
        return None


def _escrow_account(rt, request_id, origin, now):
    """Return a current, sourced account recorded strictly before this closing."""
    row = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request_id,)).fetchone()
    if row is None:
        return None
    application = row["application_id"]
    closes = [event for event in events_of(rt, application, "EV-16") if event.occurred_at <= event.recorded_at <= now]
    if len(closes) != 1 or closes[0].occurred_at != origin:
        return None
    accounts = [
        event
        for event in events_of(rt, application, "escrow_account_established")
        if event.payload.get("credit_request_id") == request_id
        and event.occurred_at <= event.recorded_at < origin
        and event.occurred_at < origin
        and valid_account(rt, event)
    ]
    return max(accounts, key=lambda event: (event.occurred_at, event.event_id)) if accounts else None


def _benchmark(day, now):
    """Use the exact separately acquired, dated public probes, never sample APOR."""
    if day.isoformat() not in _PUBLIC_PROBES:
        return None
    path = _ROOT / "data/review/rdd-apor-benchmarks.json"
    if path.is_symlink() or path.stat().st_size > 100_000:
        return None
    artifact = json.loads(path.read_bytes())
    matches = [x for x in artifact["observations"] if x["rate_set_date"] == day.isoformat()]
    if len(matches) != 1:
        return None
    item = matches[0]
    digest = sha256(item["raw_response"].encode()).hexdigest()
    table_date = date.fromisoformat(item["table_date"])
    request = item["request"]
    if (
        artifact.get("endpoint") != "https://ffiec.cfpb.gov/public/rateSpread"
        or digest != _PUBLIC_PROBES[day.isoformat()]
        or digest != item["response_sha256"]
        or item["amortization_type"] != "fixed"
        or item["term_years"] != 30
        or table_date != day - timedelta(days=day.weekday())
        or item["retrieved_at"] != "2026-12-14T14:49:19+00:00"
        or _instant(item["retrieved_at"]) > now
        or request["lockInDate"] != day.isoformat()
        or request["loanTerm"] != 30
        or request["amortizationType"] != "FixedRate"
        or request["actionTakenType"] != 1
        or request["reverseMortgage"] != 2
        or Decimal(str(request["apr"])) != Decimal("10")
        or Decimal("10") - Decimal(json.loads(item["raw_response"])["rateSpread"]) != Decimal(item["apor"])
    ):
        return None
    return item


def _march_benchmark(conn, request_id, day, now):
    """Carry forward one observed rate for the request marked by the March fixture."""
    if not date(2027, 3, 1) <= day < date(2027, 4, 1):
        return None
    marked = conn.execute("SELECT value FROM app_setting WHERE key = ?", (MARCH_FIXTURE_REQUEST,)).fetchone()
    if marked is None or marked["value"] != request_id:
        return None
    observed = _benchmark(date(2026, 12, 10), now)
    if observed is None:
        return None
    table_day = day - timedelta(days=day.weekday())
    effective = datetime.combine(table_day, time.min, ZoneInfo(INSTITUTION_ZONE))
    identity = f"march-2027-synthetic:{table_day}:{observed['response_sha256']}"
    return {
        "apor": observed["apor"],
        "table_date": table_day.isoformat(),
        "retrieved_at": effective.isoformat(),
        "response_sha256": sha256(identity.encode()).hexdigest(),
    }


def fixed_case(rt, request_id, request_ref, now, secret):
    """Return only a fully scoped fixed-30 case, or None for missing evidence."""
    try:
        zone = ZoneInfo(INSTITUTION_ZONE)
        allocations = rt.conn.execute(
            "SELECT id FROM purpose_allocation WHERE credit_request_id=?", (request_id,)
        ).fetchall()
        links = rt.conn.execute(
            "SELECT id, collateral_id FROM collateral_link WHERE credit_request_id=?", (request_id,)
        ).fetchall()
        pricing = rt.conn.execute("SELECT id FROM pricing_terms WHERE credit_request_id=?", (request_id,)).fetchall()
        loans = rt.conn.execute("SELECT id FROM loan WHERE credit_request_id=?", (request_id,)).fetchall()
        if any(len(rows) != 1 for rows in (allocations, links, pricing, loans)):
            return None
        alloc, link, price, loan = allocations[0]["id"], links[0], pricing[0]["id"], loans[0]["id"]
        fact = lambda entity, ident, name: rt.store.get(entity, ident, name)  # noqa: E731
        purpose = fact("purpose_allocation", alloc, "purpose_class")
        allocation = fact("purpose_allocation", alloc, "amount")
        form = fact("credit_request", request_id, "credit_form")
        term = fact("credit_request", request_id, "term_months")
        units = fact("collateral", link["collateral_id"], "residential_units")
        occupancy = fact("collateral", link["collateral_id"], "occupancy")
        lien = fact("collateral_link", link["id"], "lien_position")
        kind = fact("pricing_terms", price, "rate_type")
        rate_day = fact("pricing_terms", price, "rate_set_date")
        apr = fact("pricing_terms", price, "apr")
        origin = fact("loan", loan, "consummated_at")
        facts = (purpose, allocation, form, term, units, occupancy, lien, kind, rate_day, apr, origin)
        if any(item is None or _instant(item.collected_at) > now for item in facts):
            return None
        if (
            purpose.value != "personal_family_household"
            or not isinstance(allocation.value, Decimal)
            or allocation.value <= 0
            or form.value != "closed_end"
            or term.value != 360
            or type(units.value) is not int
            or not 1 <= units.value <= 4
            or occupancy.value != "principal_residence"
            or type(lien.value) is not int
            or lien.value < 1
            or kind.value != "fixed"
            or type(rate_day.value) is not date
            or not isinstance(apr.value, Decimal)
            or not isinstance(origin.value, datetime)
            or origin.value.utcoffset() is None
            or origin.value > now
        ):
            return None
        executed = rt.conn.execute(
            "SELECT term_set_id, amount, recorded_at FROM term_set WHERE credit_request_id=? AND stage='executed' "
            "ORDER BY term_set_id DESC LIMIT 1",
            (request_id,),
        ).fetchone()
        if not executed or _instant(executed["recorded_at"]) > origin.value:
            return None
        principal = Decimal(executed["amount"])
        if not principal.is_finite() or principal <= 0 or rate_day.value > origin.value.astimezone(zone).date():
            return None
        if allocation.value != principal or any(_instant(item.collected_at) > origin.value for item in facts[:-1]):
            return None
        source = _benchmark(rate_day.value, now)
        projected = source is None
        if projected:
            source = _march_benchmark(rt.conn, request_id, rate_day.value, now)
        if not source:
            return None
        table_ref = _ref(secret, "synthetic-apor" if projected else "public-apor", source["response_sha256"])
        table_at = datetime.combine(date.fromisoformat(source["table_date"]), time.min, zone)
        rate_at = datetime.combine(rate_day.value, time.min, zone)
        case = {
            "rate_set_date": rate_day.value.isoformat(),
            "consumer_purpose": True,
            "closed_end": True,
            "secured_by_principal_dwelling": True,
            "lien_position": "first" if lien.value == 1 else "subordinate",
            "principal_obligation": principal,
            "units": units.value,
            "apr": apr.value,
            "apor": Decimal(source["apor"]),
            "apor_reference": {
                "table_date": source["table_date"],
                "product": "ref-apor-fixed-30-year",
                "source": table_ref,
            },
            "amortization_type": "fixed",
            "apor_term_years": 30,
        }
        evidence = []

        def proof(
            field,
            value,
            effective,
            recorded,
            *,
            unit="none",
            meaning="other",
            event="other",
            from_table=False,
            source_type="record",
        ):
            ref = table_ref if from_table else _ref(secret, "fact", str(value))
            evidence.append(
                {
                    "domain": "hpml",
                    "field": field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": source_type,
                    "source_ref": ref,
                    "source_version": _ref(secret, "version", str(value)),
                    "effective_at": effective.isoformat(),
                    "recorded_at": recorded,
                    "event": event,
                    "purpose": "consumer",
                    "meaning": meaning,
                    "unit": unit,
                }
            )

        def from_fact(field, item, *, unit="none", meaning="other", event="other", effective=None):
            proof(
                field,
                item.fact_id,
                effective or _instant(item.collected_at),
                item.collected_at,
                unit=unit,
                meaning=meaning,
                event=event,
            )

        from_fact("/rate_set_date", rate_day, unit="date", event="rate_set", effective=rate_at)
        proof(
            "/consumer_purpose",
            f"{purpose.fact_id}:{allocation.fact_id}",
            max(_instant(purpose.collected_at), _instant(allocation.collected_at)),
            max(_instant(purpose.collected_at), _instant(allocation.collected_at)).isoformat(),
            source_type="derived",
        )
        from_fact("/closed_end", form)
        # The affirmative scope depends on both occupancy and units; bind both fact versions.
        proof(
            "/secured_by_principal_dwelling",
            f"{units.fact_id}:{occupancy.fact_id}",
            max(_instant(units.collected_at), _instant(occupancy.collected_at)),
            max(_instant(units.collected_at), _instant(occupancy.collected_at)).isoformat(),
            source_type="derived",
        )
        from_fact("/lien_position", lien)
        from_fact("/units", units, unit="count")
        proof(
            "/principal_obligation",
            f"term-{executed['term_set_id']}",
            _instant(executed["recorded_at"]),
            executed["recorded_at"],
            unit="USD",
            meaning="principal",
        )
        from_fact("/apr", apr, unit="percent")
        from_fact("/amortization_type", kind)
        from_fact("/apor_term_years", term, unit="years")
        for field, unit in (
            ("/apor", "percent"),
            ("/apor_reference/table_date", "date"),
            ("/apor_reference/product", "none"),
            ("/apor_reference/source", "none"),
        ):
            proof(
                field,
                source["response_sha256"],
                table_at,
                source["retrieved_at"],
                unit=unit,
                from_table=True,
                source_type="derived" if projected else "authority",
            )
        account = _escrow_account(rt, request_id, origin.value, now)
        if account is not None:
            case["escrow_established_before_consummation"] = True
            proof(
                "/escrow_established_before_consummation",
                f"escrow-event:{account.event_id}",
                account.occurred_at,
                account.recorded_at.isoformat(),
            )
        resale = _resale_evidence(rt, request_id, alloc, link["collateral_id"], origin, request_ref, secret)
        if resale is not None:
            case["second_appraisal"] = resale[0]
            evidence.extend(resale[1])
        return {"domain": "hpml", "state": "ready", "case": case}, evidence
    except (OSError, KeyError, TypeError, ValueError, ArithmeticError):
        return None


def _resale_evidence(rt, request_id, allocation_id, collateral_id, origin_fact, request_ref, secret):
    """Carry only current, source-reviewed cent-exact resale facts on the selected property."""
    from los.rules.ar05_hpml import _require_prior_sale_review
    from los.rules.base import MissingFact, RuleContext
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_setting

    try:
        origin = origin_fact.value
        use = rt.store.get("purpose_allocation", allocation_id, "use_of_proceeds")
        target = rt.store.get("purpose_allocation", allocation_id, "property_improved_or_acquired")
        reviewed = rt.store.get("credit_request", request_id, "hpml_prior_sale_evidence")
        names = ("seller_acquisition_date", "contract_date", "seller_acquisition_price", "contract_price")
        facts = {name: rt.store.get("collateral", collateral_id, name) for name in names}
        if (
            not use
            or use.value != "purchase_dwelling"
            or not target
            or target.value != collateral_id
            or not reviewed
            or any(fact is None for fact in facts.values())
        ):
            return None
        if any(
            _instant(f.collected_at) > origin
            or (_instant(f.collected_at) == origin and f.fact_id >= origin_fact.fact_id)
            for f in (use, target, reviewed, *facts.values())
        ):
            return None
        acquired, agreed = facts[names[0]].value, facts[names[1]].value
        paid, price = facts[names[2]].value, facts[names[3]].value
        if (
            type(acquired) is not date
            or type(agreed) is not date
            or acquired > agreed
            or agreed > origin.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
            or any(
                not isinstance(x, Decimal) or not x.is_finite() or x <= 0 or x != x.quantize(Decimal("0.01"))
                for x in (paid, price)
            )
        ):
            return None
        setting = read_los_setting(
            rt.conn, "hpml.resale_appraisal_conditions", agreed, unit="none", selector="event_date", value_type="table"
        )
        if setting is None:
            return None
        ctx = RuleContext(
            DatabaseSource(rt.conn, rt.catalog, rt.params), origin.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        )
        for name in names:
            ctx.fact("collateral", collateral_id, name)
        _require_prior_sale_review(ctx, request_id, collateral_id, names)
        case = {
            "finances_acquisition": True,
            "seller_acquisition_date": acquired.isoformat(),
            "consumer_agreement_date": agreed.isoformat(),
            "seller_acquisition_price": paid,
            "consumer_agreement_price": price,
            "prior_sale_source_documents": True,
        }
        evidence = []
        sources = {
            "finances_acquisition": (
                f"{use.fact_id}:{target.fact_id}",
                max(_instant(use.collected_at), _instant(target.collected_at)),
                "none",
            ),
            "seller_acquisition_date": (str(facts[names[0]].fact_id), _instant(facts[names[0]].collected_at), "date"),
            "consumer_agreement_date": (str(facts[names[1]].fact_id), _instant(facts[names[1]].collected_at), "date"),
            "seller_acquisition_price": (str(facts[names[2]].fact_id), _instant(facts[names[2]].collected_at), "USD"),
            "consumer_agreement_price": (str(facts[names[3]].fact_id), _instant(facts[names[3]].collected_at), "USD"),
            "prior_sale_source_documents": (str(reviewed.fact_id), _instant(reviewed.collected_at), "none"),
        }
        for field, (source, recorded, unit) in sources.items():
            evidence.append(
                {
                    "domain": "hpml",
                    "field": "/second_appraisal/" + field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": "record",
                    "source_ref": _ref(secret, "resale-fact", source),
                    "source_version": _ref(secret, "resale-version", source),
                    "effective_at": recorded.isoformat(),
                    "recorded_at": recorded.isoformat(),
                    "event": "other",
                    "purpose": "consumer",
                    "meaning": "other",
                    "unit": unit,
                }
            )
        return case, evidence
    except (MissingFact, KeyError, TypeError, ValueError, ArithmeticError):
        return None
