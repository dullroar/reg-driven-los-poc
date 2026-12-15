"""Validate the checked local review response. This does not evaluate a loan."""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo

from los.suite_data import verify_release

ROOT = Path(__file__).resolve().parents[3]
MAX_BYTES = 262144
MAX_DEPTH = 24
MAX_NODES = 20000
DOMAINS = (
    "elig",
    "terr",
    "llim",
    "brr",
    "cev",
    "ybs",
    "hvcre",
    "trid",
    "atr",
    "hpml",
    "ecoa",
    "vmi",
    "hmda",
    "fcra",
    "esign",
    "respa",
    "fzd",
    "mla",
)
WIRE = {
    "contracts/request.schema.json": "c933a154de9b507a5433c1d86ffeb1a75bb152e80287453c4f1f5d878924e874",
    "contracts/response.schema.json": "70a08c64b7dd3c8d7b486fff90b4e75de18963b0ce22f728c31e7304ec3ca69c",
    "contracts/directory.json": "0071d5ce48ce01e1c60ecb146aae98923507605dcc9bd3f9e7d3721bf1b0ed3f",
}
WIRE_V11 = {
    "contracts/request-1.1.schema.json": "61ebd3aceb7a5f0843876f48bce10bb6c1326ebeb3c355c4239964d5270cfbe6",
    "contracts/response-1.1.schema.json": "adbb8119f3af81373b2df3bfb3cd2bd5ca42f2ded4b536e9a482bd60f16f275a",
    "contracts/ybs-evidence-1.1.schema.json": "98d35949663bb7f2c8711f44e7bd956ba5824beb016eca5e197084df539b395c",
    "contracts/native/ybs.json": "9389d2f876eba376164f6cfcbbfa7763160da683a7a98a33eba3070f486abc5e",
}
COMPARABLE = {
    ("brr", "/requested_amount"): ("requested_amount", "USD"),
    ("brr", "/approved_amount"): ("approved_amount", "USD"),
    ("hpml", "/principal_obligation"): ("principal", "USD"),
    ("trid", "/application_received_date"): ("application_receipt", "date"),
    ("ecoa", "/application_received_date"): ("application_receipt", "date"),
    ("ecoa", "/decision_date"): ("decision_date", "date"),
    ("hmda", "/reported_rate_spread"): ("rate_spread", "percentage_points"),
}
EVENT_FIELDS = {
    "application_received_date": "receipt",
    "decision_date": "decision",
    "rate_set_date": "rate_set",
    "consummation_date": "consummation",
    "settlement_date": "settlement",
    "booking_date": "booking",
}
WIRE_V12 = {
    "contracts/request-1.2.schema.json": "9c6661930b67e5bd15811de2f026a44ca6d72ee982716e79cf972a341fb55f5b",
    "contracts/response-1.2.schema.json": "913591081ae1e5c7fd18026c80dd7afe5aeb50023c829e4b36b8c39c67f2491c",
    "contracts/vmi-evidence-1.2.schema.json": "9213a1b95a6866436b96bba6eb033db1a7b0b69b2af2fe861378aa84934b6c55",
}
WIRE_V13 = {
    "contracts/request-1.3.schema.json": "a5999040fbbd392273a6995798d2a42527ee4b2af3188c860ca4dc42a5e815f2",
    "contracts/response-1.3.schema.json": "e86532bf5696055d8ab8574b6282303460f773c567334ea4eba04770dc2d34a7",
    "contracts/hpml-limit-evidence-1.3.schema.json": "031810adbbce45af3ff84acda24f2ac048bc10d81c6a34bd8310b6ebcd7adfd8",
}


class ResponseError(ValueError):
    """The response or its trusted inputs cannot be verified."""


def _reject():
    raise ResponseError("review response rejected")


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            _reject()
        result[key] = value
    return result


def _bounds(value):
    count = 0

    def walk(item, depth):
        nonlocal count
        count += 1
        if count > MAX_NODES or depth > MAX_DEPTH:
            _reject()
        if isinstance(item, dict):
            if len(item) > 1024 or any(not isinstance(k, str) or len(k) > 300 for k in item):
                _reject()
            for child in item.values():
                walk(child, depth + 1)
        elif isinstance(item, list):
            if len(item) > 1024:
                _reject()
            for child in item:
                walk(child, depth + 1)
        elif isinstance(item, str):
            if len(item) > 4096:
                _reject()
        elif isinstance(item, Decimal):
            if not item.is_finite() or abs(item.adjusted()) > 20:
                _reject()
        elif isinstance(item, float):
            _reject()
        elif isinstance(item, int) and not isinstance(item, bool):
            if abs(item) > 10**20:
                _reject()
        elif item is not None and not isinstance(item, bool):
            _reject()

    walk(value, 0)


def loads(data: bytes | str):
    try:
        if not isinstance(data, (bytes, str)):
            _reject()
        raw = data.encode("utf-8") if isinstance(data, str) else data
        if len(raw) > MAX_BYTES:
            _reject()
        value = json.loads(
            raw.decode("utf-8"), object_pairs_hook=_pairs, parse_float=Decimal, parse_constant=lambda _: _reject()
        )
        _bounds(value)
        return value
    except (ValueError, UnicodeError, RecursionError):
        _reject()


def canonical(value) -> bytes:
    _bounds(value)

    def emit(item):
        if isinstance(item, dict):
            return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + emit(item[k]) for k in sorted(item)) + "}"
        if isinstance(item, list):
            return "[" + ",".join(emit(x) for x in item) + "]"
        if isinstance(item, Decimal):
            text = format(item, "f")
            if "." in text:
                text = text.rstrip("0").rstrip(".")
            return "0" if Decimal(text) == 0 else text
        return json.dumps(item, ensure_ascii=False, separators=(",", ":"), allow_nan=False)

    result = emit(value).encode("utf-8")
    if len(result) > MAX_BYTES:
        _reject()
    return result


def input_digest(request):
    return sha256(
        canonical({k: v for k, v in request.items() if k not in {"role", "correlation", "input_digest"}})
    ).hexdigest()


def decision_digest(response):
    keys = (
        "input_digest",
        "decisions_digest",
        "comparison_digest",
        "domains",
        "auditor",
        "operational_state",
        "overflow",
    )
    return sha256(canonical({key: response[key] for key in keys})).hexdigest()


def comparison_digest(proofs):
    return sha256(canonical(proofs)).hexdigest()


def _instant(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", value
    ):
        _reject()
    offset = re.search(r"([+-])(\d{2}):(\d{2})$", value)
    if offset and (int(offset.group(2)) > 23 or int(offset.group(3)) > 59):
        _reject()
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        _reject()
    return parsed


def _pointer(value, path):
    if not isinstance(path, str) or not path.startswith("/"):
        _reject()
    for token in path.split("/")[1:]:
        if re.search(r"~(?![01])", token):
            _reject()
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            if not token.isdigit() or str(int(token)) != token or int(token) >= len(value):
                _reject()
            value = value[int(token)]
        elif isinstance(value, dict) and token in value:
            value = value[token]
        else:
            _reject()
    return value


def _validate(value, schema, root):
    """Validate the bounded, pinned schema vocabulary without resolving external references."""
    if "$ref" in schema:
        ref = schema["$ref"]
        if not isinstance(ref, str) or not ref.startswith("#/$defs/"):
            _reject()
        _validate(value, _pointer(root, ref[1:]), root)
        return
    typ = schema.get("type")
    kinds = typ if isinstance(typ, list) else [typ] if typ else []

    def has_kind(kind):
        return {
            "object": isinstance(value, dict),
            "array": isinstance(value, list),
            "string": isinstance(value, str),
            "number": isinstance(value, (int, Decimal)) and not isinstance(value, bool),
            "boolean": isinstance(value, bool),
            "null": value is None,
        }.get(kind, False)

    if kinds and not any(has_kind(kind) for kind in kinds):
        _reject()
    if (
        isinstance(value, (int, Decimal))
        and not isinstance(value, bool)
        and (("minimum" in schema and value < schema["minimum"]) or ("maximum" in schema and value > schema["maximum"]))
    ):
        _reject()
    if "const" in schema and (type(value) is not type(schema["const"]) or value != schema["const"]):
        _reject()
    if "enum" in schema and value not in schema["enum"]:
        _reject()
    if isinstance(value, dict):
        if len(value) < schema.get("minProperties", 0):
            _reject()
        props = schema.get("properties", {})
        if any(key not in value for key in schema.get("required", [])):
            _reject()
        if schema.get("additionalProperties") is False and set(value) - set(props):
            _reject()
        for key in value.keys() & props.keys():
            _validate(value[key], props[key], root)
    elif isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 1024):
            _reject()
        if "items" in schema:
            for item in value:
                _validate(item, schema["items"], root)
    elif isinstance(value, str):
        if len(value) > schema.get("maxLength", 4096) or (
            "pattern" in schema and not re.search(schema["pattern"], value)
        ):
            _reject()
        if schema.get("format") == "date-time":
            _instant(value)
        if schema.get("format") == "date":
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                _reject()
            date.fromisoformat(value)

    def passes(child):
        try:
            _validate(value, child, root)
            return True
        except (ResponseError, ValueError):
            return False

    if any(not passes(child) for child in schema.get("allOf", [])):
        _reject()
    if "anyOf" in schema and not any(passes(child) for child in schema["anyOf"]):
        _reject()
    if "oneOf" in schema and sum(passes(child) for child in schema["oneOf"]) != 1:
        _reject()
    if "not" in schema and passes(schema["not"]):
        _reject()
    if "if" in schema:
        branch = schema.get("then" if passes(schema["if"]) else "else")
        if branch is not None and not passes(branch):
            _reject()


def _wire():
    """Verify the installed release and exact reviewed wire vocabulary."""
    lock = verify_release(ROOT)
    documents = {}
    allowed = {
        "$schema",
        "$comment",
        "$id",
        "$defs",
        "$ref",
        "additionalProperties",
        "allOf",
        "anyOf",
        "oneOf",
        "not",
        "if",
        "then",
        "else",
        "const",
        "description",
        "enum",
        "format",
        "items",
        "maxItems",
        "maxLength",
        "maximum",
        "minItems",
        "minimum",
        "minProperties",
        "pattern",
        "properties",
        "required",
        "type",
        "title",
    }

    def check(node):
        if not isinstance(node, dict) or set(node) - allowed:
            _reject()
        for key in ("properties", "$defs"):
            for child in node.get(key, {}).values():
                check(child)
        for key in ("allOf", "anyOf", "oneOf"):
            for child in node.get(key, []):
                check(child)
        for key in ("items", "not", "if", "then", "else"):
            if key in node:
                check(node[key])
        if "$ref" in node and not node["$ref"].startswith("#/$defs/"):
            _reject()

    selected_wire = {
        **WIRE,
        **(WIRE_V11 if lock["contract_version"] in ("1.1", "1.2", "1.3") else {}),
        **(WIRE_V12 if lock["contract_version"] in ("1.2", "1.3") else {}),
        **(WIRE_V13 if lock["contract_version"] == "1.3" else {}),
    }
    for path, digest in selected_wire.items():
        raw = (ROOT / "suite_data" / path).read_bytes()
        if sha256(raw).hexdigest() != digest:
            _reject()
        documents[path] = loads(raw)
    if tuple(x["key"] for x in documents["contracts/directory.json"]["domains"]) != DOMAINS:
        _reject()
    for name in ("request", "response"):
        check(documents[f"contracts/{name}.schema.json"])
    if lock["contract_version"] in ("1.1", "1.2", "1.3"):
        for name in ("request", "response", "ybs-evidence"):
            check(documents[f"contracts/{name}-1.1.schema.json"])
        check(documents["contracts/native/ybs.json"])
    if lock["contract_version"] in ("1.2", "1.3"):
        for name in ("request", "response", "vmi-evidence"):
            check(documents[f"contracts/{name}-1.2.schema.json"])
    if lock["contract_version"] == "1.3":
        for name in ("request", "response", "hpml-limit-evidence"):
            check(documents[f"contracts/{name}-1.3.schema.json"])
    manifest_raw = (ROOT / "suite_data/manifest.json").read_bytes()
    if sha256(manifest_raw).hexdigest() != lock["manifest_sha256"]:
        _reject()
    manifest = loads(manifest_raw)
    raw = (ROOT / "suite_data/catalog/mapping.json").read_bytes()
    entry = [x for x in manifest["core"]["files"] if x["path"] == "catalog/mapping.json"]
    if len(entry) != 1 or len(raw) != entry[0]["bytes"] or sha256(raw).hexdigest() != entry[0]["sha256"]:
        _reject()
    if len(raw) > 16 * 1024 * 1024:
        _reject()
    catalog = {}
    for row in json.loads(raw, object_pairs_hook=_pairs, parse_float=Decimal)["rows"]:
        if row.get("repository") == "compliance" and row.get("kind") == "requirement":
            key = (row["domain"], row["id"])
            if key in catalog:
                _reject()
            catalog[key] = row
    return lock, documents, catalog


def _leaves(value, path=""):
    if isinstance(value, dict) and value:
        for key, item in value.items():
            yield from _leaves(item, path + "/" + key.replace("~", "~0").replace("/", "~1"))
    elif isinstance(value, list) and value:
        for index, item in enumerate(value):
            yield from _leaves(item, path + "/" + str(index))
    else:
        yield path


def _no_ybs_private(value):
    if isinstance(value, dict):
        forbidden = {
            "age",
            "date_of_birth",
            "birth_date",
            "dob",
            "ssn",
            "tax_id",
            "name",
            "address",
            "email",
            "phone",
            "credit_report",
            "document_body",
            "raw_record",
        }
        if any(key.lower() in forbidden for key in value):
            _reject()
        for child in value.values():
            _no_ybs_private(child)
    elif isinstance(value, list):
        for child in value:
            _no_ybs_private(child)


def _closed_ybs_case(value, schema):
    _validate(value, schema, schema)

    def walk(item, node):
        if isinstance(item, dict):
            props = node.get("properties", {})
            if set(item) - set(props):
                _reject()
            for key, child in item.items():
                walk(child, props[key])
        elif isinstance(item, list):
            for child in item:
                walk(child, node["items"])
        elif (
            isinstance(item, str)
            and item not in node.get("enum", ())
            and node.get("format") not in ("date", "date-time")
            and not re.fullmatch(r"ref-[a-z0-9][a-z0-9-]{0,59}", item)
        ):
            _reject()

    _no_ybs_private(value)
    walk(value, schema)


def _ybs_scope(case, supplement, schema, as_of, zone):
    _validate(supplement, schema, schema)
    _no_ybs_private(case)
    subjects = case.get("subjects", [])
    types = {item["id"]: item["type"] for item in subjects}
    if len(types) != len(subjects) or not case.get("loan_origination_date"):
        _reject()
    day = date.fromisoformat(case["loan_origination_date"])
    if day > as_of.astimezone(zone).date():
        _reject()
    units = {
        "assessment_date": "date",
        "records_through": "date",
        "earliest_start": "date",
        "latest_start": "date",
        "amount": "USD",
        "votes": "percent",
        "beneficial_ownership": "percent",
    }
    scope = {}
    for group in ("income", "experience", "entities"):
        seen = set()
        for index, item in enumerate(supplement.get(group, [])):
            subject = item["subject_ref"]
            if (
                subject in seen
                or subject not in types
                or (group == "entities" and types[subject] != "entity")
                or (group == "experience" and types[subject] != "person")
            ):
                _reject()
            seen.add(subject)
            if group == "income":
                assessment, through = (
                    date.fromisoformat(item["assessment_date"]),
                    date.fromisoformat(item["records_through"]),
                )
                sources = [entry["source_ref"] for entry in item["sources"]]
                if (
                    assessment > day
                    or through > assessment
                    or through.year >= day.year
                    or len(sources) != len(set(sources))
                ):
                    _reject()
            if group == "experience":
                early, late = date.fromisoformat(item["earliest_start"]), date.fromisoformat(item["latest_start"])
                if early > late or late > day:
                    _reject()
            if group == "entities":
                owners = [entry["subject_ref"] for entry in item["owners"]]
                if (
                    len(owners) != len(set(owners))
                    or any(types.get(owner) != "person" for owner in owners)
                    or sum(Fraction(entry["votes"]) for entry in item["owners"]) > 100
                    or sum(Fraction(entry["beneficial_ownership"]) for entry in item["owners"]) > 100
                ):
                    _reject()
            for path in _leaves(item):
                parts = path.split("/")
                owner, source = subject, None
                if group == "entities" and parts[1] == "owners":
                    owner = item["owners"][int(parts[2])]["subject_ref"]
                if group == "income" and parts[1] == "sources":
                    source = item["sources"][int(parts[2])]["source_ref"]
                scope[f"/supplement/{group}/{index}{path}"] = (owner, units.get(parts[-1], "none"), source)
    return scope


def _request(request, lock, schema, supplement_schema=None, ybs_schema=None, vmi_schema=None, hpml_schema=None):
    _validate(request, schema, schema)
    if request["bundle_digest"] != lock["bundle_id"] or request["config_digest"] != lock["config_sha256"]:
        _reject()
    if input_digest(request) != request["input_digest"]:
        _reject()
    zone = ZoneInfo(request["time_zone"])
    as_of = _instant(request["as_of"])
    if [x["domain"] for x in request["cases"]] != list(DOMAINS):
        _reject()
    ready = {x["domain"]: x["case"] for x in request["cases"] if x["state"] == "ready"}
    if request["version"] in ("1.1", "1.2", "1.3") and "ybs" in ready:
        _closed_ybs_case(ready["ybs"], ybs_schema)
    needed = {(key, path) for key, value in ready.items() for path in _leaves(value)}
    supplement_scope = {}
    supplements = {}
    if request["version"] in ("1.2", "1.3") and "monitoring" in ready.get("vmi", {}):
        _reject()
    for entry in request["cases"]:
        if "supplement" in entry:
            domain = entry["domain"]
            if entry["state"] != "ready":
                _reject()
            supplement = entry["supplement"]
            if domain == "ybs" and request["version"] in ("1.1", "1.2", "1.3"):
                scope = _ybs_scope(entry["case"], supplement, supplement_schema, as_of, zone)
            elif domain == "vmi" and request["version"] in ("1.2", "1.3"):
                _validate(supplement, vmi_schema, vmi_schema)
                scope = {"/supplement/application_date": (request["request_ref"], "date", None)}
            elif domain == "hpml" and request["version"] == "1.3":
                _validate(supplement, hpml_schema, hpml_schema)
                unit_evidence = [
                    item for item in request["evidence"] if item["domain"] == "hpml" and item["field"] == "/units"
                ]
                if len(unit_evidence) != 1:
                    _reject()
                subject = unit_evidence[0]["subject_ref"]
                scope = {
                    "/supplement/property_state_fips": (subject, "none", None),
                    "/supplement/property_county_fips": (subject, "none", None),
                }
            else:
                _reject()
            supplements[domain] = supplement
            supplement_scope.update({(domain, path): value for path, value in scope.items()})
            needed.update((domain, path) for path in scope)
    seen = set()
    for evidence in request["evidence"]:
        key = (evidence["domain"], evidence["field"])
        if key in seen or key not in needed or evidence["request_ref"] != request["request_ref"]:
            _reject()
        if _instant(evidence["recorded_at"]) > as_of:
            _reject()
        effective = _instant(evidence["effective_at"])
        field = evidence["field"].rsplit("/", 1)[-1]
        if evidence["field"].startswith("/supplement/"):
            subject, unit, source = supplement_scope[key]
            vmi = evidence["domain"] == "vmi"
            hpml = evidence["domain"] == "hpml"
            if (
                evidence["subject_ref"] != subject
                or evidence["unit"] != unit
                or evidence["event"] != ("receipt" if vmi else "rate_set" if hpml else "other")
                or (vmi and (evidence["source_type"] != "record" or evidence["purpose"] != "other"))
                or (hpml and (evidence["source_type"] != "record" or evidence["purpose"] != "consumer"))
                or evidence["meaning"] != "other"
                or (source is not None and evidence["source_ref"] != source)
                or effective > as_of
                or _instant(evidence["recorded_at"]) < effective
            ):
                _reject()
            value = _pointer(supplements[evidence["domain"]], evidence["field"][len("/supplement") :])
            if unit == "date" and effective.astimezone(zone).date().isoformat() != value:
                _reject()
        else:
            value = _pointer(ready[evidence["domain"]], evidence["field"])
        if (
            field in EVENT_FIELDS
            and not evidence["field"].startswith("/supplement/")
            and value is not None
            and (evidence["event"] != EVENT_FIELDS[field] or date.fromisoformat(value) > as_of.astimezone(zone).date())
        ):
            _reject()
        registered = COMPARABLE.get(key)
        if registered is not None and (evidence["meaning"], evidence["unit"]) != registered:
            _reject()
        if registered is None and evidence["meaning"] != "other":
            _reject()
        seen.add(key)
    if seen != needed:
        _reject()
    if "hpml" in supplements:
        hpml_case = ready["hpml"]
        limit = hpml_case.get("applicable_conforming_limit")
        if (
            hpml_case.get("lien_position") != "first"
            or type(hpml_case.get("units")) is not int
            or hpml_case["units"] not in (1, 2, 3, 4)
            or isinstance(limit, bool)
            or not isinstance(limit, (int, Decimal))
            or limit <= 0
            or limit != int(limit)
        ):
            _reject()
        fields = {
            "/units",
            "/applicable_conforming_limit",
            "/supplement/property_state_fips",
            "/supplement/property_county_fips",
        }
        scoped = [item for item in request["evidence"] if item["domain"] == "hpml" and item["field"] in fields]
        if len(scoped) != 4 or {item["field"] for item in scoped} != fields:
            _reject()
        shared = (
            "request_ref",
            "subject_ref",
            "source_type",
            "source_ref",
            "source_version",
            "effective_at",
            "recorded_at",
            "event",
            "purpose",
            "meaning",
        )
        if (
            any(tuple(item[k] for k in shared) != tuple(scoped[0][k] for k in shared) for item in scoped)
            or scoped[0]["source_type"] != "record"
            or scoped[0]["event"] != "rate_set"
            or scoped[0]["purpose"] != "consumer"
            or scoped[0]["meaning"] != "other"
            or _instant(scoped[0]["effective_at"]).astimezone(zone).date().isoformat()
            != ready["hpml"].get("rate_set_date")
            or _instant(scoped[0]["recorded_at"]) < _instant(scoped[0]["effective_at"])
            or {item["field"]: item["unit"] for item in scoped}
            != {
                "/units": "count",
                "/applicable_conforming_limit": "USD",
                "/supplement/property_state_fips": "none",
                "/supplement/property_county_fips": "none",
            }
        ):
            _reject()


def _observation(observation, request):
    key = (observation["domain"], observation["field"])
    if COMPARABLE.get(key) != (observation["meaning"], observation["unit"]):
        _reject()
    found = [e for e in request["evidence"] if (e["domain"], e["field"]) == key]
    if len(found) != 1:
        _reject()
    evidence = found[0]
    pairs = {
        "request_ref": "request_ref",
        "subject_ref": "subject_ref",
        "document_ref": "source_ref",
        "source_version": "source_version",
        "purpose": "purpose",
        "event": "event",
        "at": "effective_at",
        "meaning": "meaning",
        "unit": "unit",
    }
    if any(observation[left] != evidence[right] for left, right in pairs.items()):
        _reject()
    case = next(x for x in request["cases"] if x["domain"] == observation["domain"])
    if case["state"] != "ready":
        _reject()
    value = _pointer(case["case"], observation["field"])
    if value is None or isinstance(value, (bool, list, dict)) or str(value) != observation["value"]:
        _reject()


def _proofs(proofs, response, request, schema):
    _bounds(proofs)
    if not isinstance(proofs, list) or len(proofs) > 18:
        _reject()
    states = {x["domain"]: x["comparison"] for x in response["domains"]}
    expected = {key for key, status in states.items() if status in ("match", "conflict", "different_scope")}
    seen = set()
    for item in proofs:
        if (
            not isinstance(item, dict)
            or set(item) != {"domain", "proof"}
            or item["domain"] in seen
            or item["domain"] not in expected
        ):
            _reject()
        seen.add(item["domain"])
        proof = item["proof"]
        _validate(proof, schema["$defs"]["comparison"], schema)
        if proof["status"] != states[item["domain"]]:
            _reject()
        left, right = proof["left"], proof["right"]
        if item["domain"] not in (left["domain"], right["domain"]):
            _reject()
        _observation(left, request)
        _observation(right, request)
        same = all(left[k] == right[k] for k in left if k not in ("domain", "field", "value"))
        if proof["status"] == "different_scope":
            if same or proof.get("reason") != "different_scope":
                _reject()
        elif not same or (left["value"] == right["value"]) != (proof["status"] == "match"):
            _reject()
    if seen != expected or comparison_digest(proofs) != response["comparison_digest"]:
        _reject()


def validate_response(
    raw: bytes, request: dict, *, expected_bundle: str, expected_config: str, comparison_proofs: list | None = None
) -> dict:
    """Return a validated response or a generic error; request construction remains the caller's job.

    The expected request must already be privacy-filtered and native-schema checked by the caller.
    This function checks the checked envelope, evidence pointers, release binding and comparisons.
    An officer response can commit hidden comparison proofs. The caller must compare that commitment
    to verified paired examiner evidence. This does not establish a claimed native decision was made.
    """
    try:
        response = loads(raw)
        _bounds(request)
        lock, documents, catalog = _wire()
        if lock["bundle_id"] != expected_bundle or lock["config_sha256"] != expected_config:
            _reject()
        version = request.get("version")
        versions = ("1.0", "1.1", "1.2", "1.3")
        if version not in versions or versions.index(version) > versions.index(lock["contract_version"]):
            _reject()
        suffix = "-" + version if version != "1.0" else ""
        _request(
            request,
            lock,
            documents[f"contracts/request{suffix}.schema.json"],
            documents.get("contracts/ybs-evidence-1.1.schema.json"),
            documents.get("contracts/native/ybs.json"),
            documents.get("contracts/vmi-evidence-1.2.schema.json"),
            documents.get("contracts/hpml-limit-evidence-1.3.schema.json"),
        )
        schema = documents[f"contracts/response{suffix}.schema.json"]
        _validate(response, schema, schema)
        for field in (
            "version",
            "role",
            "application_ref",
            "request_ref",
            "as_of",
            "bundle_digest",
            "config_digest",
            "input_digest",
        ):
            if response[field] != request[field]:
                _reject()
        if response["view"]["kind"] != request["role"]:
            _reject()
        if [x["domain"] for x in response["domains"]] != list(DOMAINS):
            _reject()
        for domain, case in zip(response["domains"], request["cases"], strict=True):
            if case["state"] != "ready" and (
                domain["state"] not in ("unavailable", "not_run", "unable_to_determine", "missing_proof")
                or domain["coverage"] != "unknown"
            ):
                _reject()
            if domain["coverage"] == "outside_scope" and domain["state"] != "not_applicable":
                _reject()
            if domain["state"] in ("not_run", "unavailable") and domain["comparison"] in (
                "match",
                "conflict",
                "different_scope",
            ):
                _reject()
            if (
                domain["state"] in ("not_run", "unavailable", "unable_to_determine", "missing_proof", "not_yet_due")
                or domain["comparison"] in ("missing", "not_run", "different_scope")
            ) and "reason" not in domain:
                _reject()
            if domain["comparison"] == "different_scope" and domain.get("reason") != "different_scope":
                _reject()
        if response["auditor"]["state"] not in (
            "not_run",
            "unavailable",
            "unable_to_determine",
            "missing_proof",
        ) and not any(x["state"] not in ("not_run", "unavailable") for x in response["domains"]):
            _reject()
        view = response["view"]
        if view["kind"] == "loan_officer":
            if comparison_proofs is not None:
                _proofs(comparison_proofs, response, request, schema)
            elif not any(
                x["comparison"] in ("match", "conflict", "different_scope") for x in response["domains"]
            ) and response["comparison_digest"] != comparison_digest([]):
                _reject()
            if any(x["link_id"] not in set(DOMAINS) | {"rerun"} for x in view["actions"]):
                _reject()
        else:
            if comparison_proofs is not None and comparison_proofs != view["comparisons"]:
                _reject()
            _proofs(view["comparisons"], response, request, schema)
            for finding in view["findings"]:
                if not any(
                    x["domain"] == finding["domain"] and x["state"] not in ("not_run", "unavailable")
                    for x in response["domains"]
                ):
                    _reject()
                row = catalog.get((finding["domain"], finding["rule_id"]))
                if (
                    not row
                    or finding["citation"] not in row.get("citations", "").split("; ")
                    or finding["basis"] != row.get("basis")
                ):
                    _reject()
                matching = [
                    e
                    for e in request["evidence"]
                    if e["source_ref"] == finding["evidence_ref"]
                    and e["source_version"] == finding["source_version"]
                    and e["domain"] == finding["domain"]
                    and e["field"] == finding["fact"]["field"]
                ]
                case = next(x for x in request["cases"] if x["domain"] == finding["domain"])
                if (
                    not matching
                    or case["state"] != "ready"
                    or canonical(
                        _pointer(case["supplement"], finding["fact"]["field"][len("/supplement") :])
                        if finding["fact"]["field"].startswith("/supplement/")
                        and case["domain"] in ("ybs", "vmi", "hpml")
                        else _pointer(case["case"], finding["fact"]["field"])
                    )
                    != canonical(finding["fact"]["value"])
                ):
                    _reject()
        if decision_digest(response) != response["decision_digest"]:
            _reject()
        return response
    except Exception:
        # Neither library errors nor hostile child output may escape to callers.
        raise ResponseError("review response rejected") from None
