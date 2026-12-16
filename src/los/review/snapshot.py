"""Build a minimized review input from one LOS request with recorded provenance."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, time
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.operations.registry import NotFound
from los.review.contract import DOMAINS, _bounds, _request, _wire, input_digest
from los.types import UNKNOWN
from los.workflow.states import status_of


class SnapshotUnavailable(ValueError):
    """A required deployment or release input is unavailable."""


_EPHEMERAL_KEY = secrets.token_bytes(32)


def _ref(key: bytes, kind: str, value: str) -> str:
    raw = hmac.new(key, (kind + "\0" + value).encode(), hashlib.sha256).hexdigest()
    return "ref-" + raw[:40]


def _instant(value: str) -> datetime:
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.utcoffset() is None:
        raise ValueError("timestamp has no zone")
    return result


def _vmi_receipt(receipt, request_ref, now, zone, secret):
    if not (
        receipt
        and isinstance(receipt.value, datetime)
        and receipt.value.utcoffset() is not None
        and receipt.value <= _instant(receipt.collected_at) <= now
    ):
        return None
    supplement = {"application_date": receipt.value.astimezone(zone).date().isoformat()}
    proof = {
        "domain": "vmi",
        "field": "/supplement/application_date",
        "subject_ref": request_ref,
        "request_ref": request_ref,
        "source_type": "record",
        "source_ref": _ref(secret, "fact", str(receipt.fact_id)),
        "source_version": _ref(secret, "fact-version", str(receipt.fact_id)),
        "effective_at": receipt.value.isoformat(),
        "recorded_at": receipt.collected_at,
        "event": "receipt",
        "purpose": "other",
        "meaning": "other",
        "unit": "date",
    }
    return supplement, proof


def _reject_private_fields(value):
    """Refuse sensitive source fields even when a mapper supplies proof for them."""
    forbidden = {
        "tax_id",
        "ssn",
        "date_of_birth",
        "birth_date",
        "dob",
        "applicant_name",
        "borrower_name",
        "legal_name",
        "address",
        "email",
        "phone",
        "credit_report",
        "document_body",
        "raw_record",
        "raw_mla_record",
        "monitoring_answers",
        "free_notes",
    }
    if isinstance(value, dict):
        if any(isinstance(key, str) and key.lower() in forbidden for key in value):
            raise SnapshotUnavailable("snapshot validation unavailable")
        for child in value.values():
            _reject_private_fields(child)
    elif isinstance(value, list):
        for child in value:
            _reject_private_fields(child)


def _native_property_keys(value, schema, root):
    """Reject fields outside the released native shape without requiring optional facts."""
    if "$ref" in schema:
        ref = schema["$ref"]
        if not isinstance(ref, str) or not ref.startswith("#/$defs/"):
            raise SnapshotUnavailable("snapshot validation unavailable")
        target = root
        for part in ref[2:].split("/"):
            target = target[part.replace("~1", "/").replace("~0", "~")]
        _native_property_keys(value, target, root)
        return
    declared = schema.get("type")
    if declared is not None:
        allowed = declared if isinstance(declared, list) else [declared]
        matches = {
            "object": isinstance(value, dict),
            "array": isinstance(value, list),
            "string": isinstance(value, str),
            "boolean": isinstance(value, bool),
            "number": isinstance(value, (int, Decimal)) and not isinstance(value, bool),
            "integer": isinstance(value, int) and not isinstance(value, bool),
            "null": value is None,
        }
        if not any(matches.get(kind, False) for kind in allowed):
            raise SnapshotUnavailable("snapshot validation unavailable")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False and set(value) - set(properties):
            raise SnapshotUnavailable("snapshot validation unavailable")
        for key in value.keys() & properties.keys():
            _native_property_keys(value[key], properties[key], root)
    elif isinstance(value, list) and isinstance(schema.get("items"), dict):
        for item in value:
            _native_property_keys(item, schema["items"], root)


def _validate_native_shapes(request, lock):
    """Use authenticated native schemas to reject unexpected case properties."""
    root = Path(__file__).resolve().parents[3] / "suite_data"
    manifest_bytes = (root / "manifest.json").read_bytes()
    if hashlib.sha256(manifest_bytes).hexdigest() != lock["manifest_sha256"]:
        raise SnapshotUnavailable("snapshot validation unavailable")
    manifest = json.loads(manifest_bytes)
    files = {entry["path"]: entry for entry in manifest["core"]["files"]}
    if [entry.get("domain") for entry in request["cases"]] != list(DOMAINS):
        raise SnapshotUnavailable("snapshot validation unavailable")
    for entry in request["cases"]:
        if entry["state"] != "ready":
            continue
        path = f"contracts/native/{entry['domain']}.json"
        expected = files[path]
        raw = (root / path).read_bytes()
        if len(raw) != expected["bytes"] or hashlib.sha256(raw).hexdigest() != expected["sha256"]:
            raise SnapshotUnavailable("snapshot validation unavailable")
        schema = json.loads(raw)
        _native_property_keys(entry["case"], schema, schema)


def _stage(status: str) -> str:
    if status in {"booked", "funded"}:
        return "booked"
    if status in {"closing_prep", "consummated"}:
        return "closing"
    if status in {"approved", "counter_offered", "denied", "approved_not_accepted"}:
        return "decision"
    return "application"


def snapshot(rt, application_id: str, request_id: str, role: str, *, as_of: datetime | None = None) -> dict:
    """Read a consistent, role-neutral input, with exact scoped fact provenance."""
    if rt.conn.in_transaction:
        raise SnapshotUnavailable("review requires an independent read transaction")
    configured = os.environ.get("RDD_REVIEW_REF_KEY") or os.environ.get("LOS_SESSION_KEY")
    secret = configured.encode() if configured else _EPHEMERAL_KEY
    if len(secret) < 32:
        raise SnapshotUnavailable("reference key unavailable")
    if role not in {"loan_officer", "examiner"}:
        raise SnapshotUnavailable("role unavailable")
    now = as_of or rt.clock.now()
    if now.utcoffset() is None:
        raise SnapshotUnavailable("clock unavailable")
    zone = ZoneInfo(INSTITUTION_ZONE)
    with transaction(rt.conn):
        row = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request_id,)).fetchone()
        if row is None or row["application_id"] != application_id:
            raise NotFound("application or credit request not found")
        try:
            lock, documents, _ = _wire()
        except (ValueError, KeyError, TypeError, OSError):
            raise SnapshotUnavailable("release binding unavailable") from None
        bound = rt.conn.execute(
            "SELECT r.lock_json FROM rdd_binding b JOIN rdd_release r ON r.bundle_id=b.bundle_id WHERE b.singleton=1"
        ).fetchone()
        try:
            binding_matches = bound is not None and json.loads(bound["lock_json"]) == lock
        except (ValueError, TypeError):
            binding_matches = False
        if not binding_matches:
            raise SnapshotUnavailable("release binding unavailable")
        request_ref = _ref(secret, "request", request_id)
        cases = [{"domain": d, "state": "not_run", "reason": "not_built"} for d in DOMAINS]
        evidence = []
        receipt = rt.store.get("application", application_id, "received_at")
        if receipt and isinstance(receipt.value, datetime) and receipt.value.utcoffset() is not None:
            collected = _instant(receipt.collected_at)
            if collected <= now and receipt.value <= now:
                day = receipt.value.astimezone(zone).date().isoformat()
                case = {"application_date": day, "review_date": now.astimezone(zone).date().isoformat()}

                def proof(field, fact, effective, *, unit="none", meaning="other", event="other"):
                    evidence.append(
                        {
                            "domain": "brr",
                            "field": "/" + field,
                            "subject_ref": request_ref,
                            "request_ref": request_ref,
                            "source_type": "record",
                            "source_ref": _ref(secret, "fact", str(fact.fact_id)),
                            "source_version": _ref(secret, "fact-version", str(fact.fact_id)),
                            "effective_at": effective.isoformat(),
                            "recorded_at": fact.collected_at,
                            "event": event,
                            "purpose": "other",
                            "meaning": meaning,
                            "unit": unit,
                        }
                    )

                proof("application_date", receipt, receipt.value, unit="date", event="receipt")
                evidence.append(
                    {
                        "domain": "brr",
                        "field": "/review_date",
                        "subject_ref": request_ref,
                        "request_ref": request_ref,
                        "source_type": "derived",
                        "source_ref": _ref(secret, "clock", "review"),
                        "source_version": _ref(secret, "clock-version", now.isoformat()),
                        "effective_at": now.isoformat(),
                        "recorded_at": now.isoformat(),
                        "event": "review",
                        "purpose": "other",
                        "meaning": "other",
                        "unit": "date",
                    }
                )
                for field in ("requested_amount", "approved_amount"):
                    fact = rt.store.get("credit_request", request_id, field)
                    if not fact or fact.value == UNKNOWN or not isinstance(fact.value, Decimal):
                        continue
                    collected = _instant(fact.collected_at)
                    effective = (
                        datetime.combine(datetime.fromisoformat(fact.as_of_date).date(), time.min, zone)
                        if fact.as_of_date
                        else collected
                    )
                    if collected > now or effective > now or fact.value < 0 or not fact.value.is_finite():
                        continue
                    case[field] = fact.value
                    proof(field, fact, effective, unit="USD", meaning=field)
                cases[DOMAINS.index("brr")] = {"domain": "brr", "state": "ready", "case": case}
        if cases[DOMAINS.index("brr")]["state"] != "ready":
            cases[DOMAINS.index("brr")] = {"domain": "brr", "state": "missing", "reason": "not_recorded"}
        from los.review.ybs import experience_case
        from los.review.ybs_owners import owner_case

        ybs = experience_case(rt, application_id, request_id, request_ref, now, secret)
        if ybs is None:
            ybs = owner_case(rt, application_id, request_id, request_ref, now, secret)
        if ybs is not None:
            cases[DOMAINS.index("ybs")] = ybs[0]
            evidence.extend(ybs[1])
        from los.review.hpml import county_limit_scope, fixed_case

        hpml = fixed_case(rt, request_id, request_ref, now, secret)
        county_limit = (
            county_limit_scope(rt, request_id, request_ref, now, secret, hpml)
            if lock["contract_version"] == "1.3"
            else None
        )
        if county_limit is not None:
            supplement, limit, scoped_proof = county_limit
            hpml[0]["case"]["applicable_conforming_limit"] = limit
            hpml[0]["supplement"] = supplement
            hpml[1][:] = [item for item in hpml[1] if item["field"] != "/units"] + scoped_proof
        if hpml is not None:
            cases[DOMAINS.index("hpml")] = hpml[0]
            evidence.extend(hpml[1])
        from los.review.ecoa import action_case

        ecoa = action_case(rt, application_id, request_id, request_ref, now, secret)
        if ecoa is not None:
            cases[DOMAINS.index("ecoa")] = ecoa[0]
            evidence.extend(ecoa[1])
            brr = cases[DOMAINS.index("brr")]
            if brr["state"] == "ready" and ecoa[0]["case"]["decision_type"] == "denied":
                action = ecoa[0]["case"]
                brr["case"]["decision"] = "denied"
                brr["case"]["decision_date"] = action["decision_date"]
                fields = {"/decision_type": "/decision", "/decision_date": "/decision_date"}
                if "notice" in action:
                    brr["case"]["decision_notice"] = dict(action["notice"])
                    fields.update({"/notice/sent": "/decision_notice/sent", "/notice/date": "/decision_notice/date"})
                for item in ecoa[1]:
                    if item["field"] in fields:
                        evidence.append({**item, "domain": "brr", "field": fields[item["field"]], "meaning": "other"})
        from los.review.trid import awaiting_consummation, timing_case

        trid = timing_case(rt, application_id, request_id, request_ref, now, secret)
        if trid is not None:
            cases[DOMAINS.index("trid")] = trid[0]
            evidence.extend(trid[1])
        elif awaiting_consummation(rt, application_id, request_id, now):
            cases[DOMAINS.index("trid")] = {"domain": "trid", "state": "missing", "reason": "pending_event"}
        from los.review.cev import valuation_case

        cev = valuation_case(rt, application_id, request_id, request_ref, now, secret, trid)
        if cev is not None:
            cases[DOMAINS.index("cev")] = cev[0]
            evidence.extend(cev[1])
        from los.review.atr import mortgage_case

        atr = mortgage_case(trid, hpml, request_ref, now, secret)
        if atr is not None:
            cases[DOMAINS.index("atr")] = atr[0]
            evidence.extend(atr[1])
        from los.review.mla import bind_simulated_subjects
        from los.review.mla import mortgage_case as mla_case

        mla = mla_case(trid, hpml, request_ref, now, secret)
        if mla is not None:
            bind_simulated_subjects(rt, application_id, request_id, request_ref, now, secret, mla)
            cases[DOMAINS.index("mla")] = mla[0]
            evidence.extend(mla[1])

        from los.review.vmi import dwelling_case

        vmi = dwelling_case(mla, hpml, request_ref, now)
        if vmi is not None:
            cases[DOMAINS.index("vmi")] = vmi[0]
            evidence.extend(vmi[1])
            if lock["contract_version"] in ("1.2", "1.3"):
                selected_receipt = _vmi_receipt(receipt, request_ref, now, zone, secret)
                if selected_receipt is not None:
                    vmi[0]["supplement"] = selected_receipt[0]
                    evidence.append(selected_receipt[1])
                    from los.review.vmi import application_scope

                    scope, scope_evidence = application_scope(
                        rt, application_id, request_id, request_ref, now, secret, receipt
                    )
                    vmi[0]["case"].update(scope)
                    evidence.extend(scope_evidence)

        from los.review.respa import mortgage_case as respa_case

        respa = respa_case(trid, hpml, request_ref, now, secret)
        if respa is not None:
            cases[DOMAINS.index("respa")] = respa[0]
            evidence.extend(respa[1])
        from los.review.fzd import flood_case

        flood = flood_case(rt, application_id, request_id, request_ref, now, secret)
        if flood is not None:
            cases[DOMAINS.index("fzd")] = flood[0]
            evidence.extend(flood[1])
        from los.review.llim import limit_case

        limit = limit_case(rt, application_id, request_id, request_ref, now, secret)
        if limit is not None:
            cases[DOMAINS.index("llim")] = limit[0]
            evidence.extend(limit[1])
        from los.review.elig import eligibility_case

        eligibility = eligibility_case(rt, application_id, request_id, request_ref, now, secret)
        if eligibility is not None:
            cases[DOMAINS.index("elig")] = eligibility[0]
            evidence.extend(eligibility[1])
        from los.review.fcra import action_case as fcra_case

        fcra = fcra_case(ecoa, eligibility, trid, request_ref, now, secret)
        if fcra is not None:
            from los.review.fcra import recipient_evidence

            recipients = recipient_evidence(rt, application_id, request_id, request_ref, now, secret)
            if recipients is not None:
                fcra[0]["case"]["consumers"] = recipients[0]
                fcra[1].extend(recipients[1])
            cases[DOMAINS.index("fcra")] = fcra[0]
            evidence.extend(fcra[1])
        from los.review.esign import consent_case

        esign = consent_case(rt, application_id, request_id, trid, request_ref, now, secret)
        if esign is not None:
            cases[DOMAINS.index("esign")] = esign[0]
            evidence.extend(esign[1])
        from los.review.hmda import mortgage_case as hmda_case

        brr_entry = cases[DOMAINS.index("brr")]
        brr_pair = (brr_entry, [e for e in evidence if e["domain"] == "brr"]) if brr_entry["state"] == "ready" else None
        hmda = hmda_case(rt, application_id, request_id, request_ref, now, secret, trid, hpml, brr_pair)
        if hmda is not None:
            cases[DOMAINS.index("hmda")] = hmda[0]
            evidence.extend(hmda[1])
        from los.review.terr import operating_case

        territory = operating_case(rt, application_id, request_id, request_ref, now, secret)
        if territory is not None:
            cases[DOMAINS.index("terr")] = territory[0]
            evidence.extend(territory[1])
        from los.review.hvcre import facility_case

        facility = facility_case(rt, application_id, request_id, request_ref, now, secret)
        if facility is not None:
            cases[DOMAINS.index("hvcre")] = facility[0]
            evidence.extend(facility[1])
        request = {
            "version": "1.3"
            if county_limit is not None
            else "1.2"
            if vmi is not None and lock["contract_version"] in ("1.2", "1.3")
            else "1.1",
            "role": role,
            "application_ref": _ref(secret, "application", application_id),
            "request_ref": request_ref,
            "stage": _stage(status_of(rt, application_id)),
            "as_of": now.isoformat(),
            "time_zone": INSTITUTION_ZONE,
            "bundle_digest": lock["bundle_id"],
            "config_digest": lock["config_sha256"],
            "cases": cases,
            "evidence": evidence,
        }
        try:
            request["input_digest"] = input_digest(request)
            _bounds(request)
            _reject_private_fields(request)
            _validate_native_shapes(request, lock)
            suffix = "-" + request["version"] if request["version"] != "1.0" else ""
            _request(
                request,
                lock,
                documents[f"contracts/request{suffix}.schema.json"],
                documents.get("contracts/ybs-evidence-1.1.schema.json"),
                documents.get("contracts/native/ybs.json"),
                documents.get("contracts/vmi-evidence-1.2.schema.json"),
                documents.get("contracts/hpml-limit-evidence-1.3.schema.json"),
            )
        except SnapshotUnavailable:
            raise
        except (ValueError, KeyError, TypeError, ArithmeticError, OSError):
            raise SnapshotUnavailable("snapshot validation unavailable") from None
        return request
