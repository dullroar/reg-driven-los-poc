"""Check the sealed v1 wire using the released role vectors."""

import copy
import json
import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from los.review.contract import (
    ResponseError,
    canonical,
    comparison_digest,
    decision_digest,
    input_digest,
    validate_response,
)

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def vectors():
    return json.loads((ROOT / "suite_data/vectors/exchange.json").read_bytes())


@pytest.fixture(scope="module")
def v11_root():
    from los.suite_data import verify_release

    root = Path(os.environ.get("RDD_REVIEW_V11_BUNDLE", str(ROOT)))
    revision = os.environ.get("RDD_REVIEW_V11_REVISION")
    digest = os.environ.get("RDD_REVIEW_V11_LOCK_SHA256")
    lock = verify_release(root, expected_revision=revision, expected_lock_sha256=digest)
    assert lock["contract_version"] == "1.1"
    return root


def test_verified_v11_roles_and_mutations(v11_root, monkeypatch):
    from los.review import contract

    monkeypatch.setattr(contract, "ROOT", v11_root)
    pairs = contract.loads((v11_root / "suite_data/vectors/exchange-1.1.json").read_bytes())
    lock = json.loads((v11_root / "suite.lock.json").read_bytes())
    for role in ("examiner", "loan_officer"):
        pair = copy.deepcopy(pairs[role])
        request, response = pair["request"], pair["response"]
        for obj in (request, response):
            obj["bundle_digest"], obj["config_digest"] = lock["bundle_id"], lock["config_sha256"]
        request["input_digest"] = input_digest(request)
        response["input_digest"] = request["input_digest"]
        response["decision_digest"] = decision_digest(response)
        assert check(request, response) == response
        for mutate in (
            lambda r: r["cases"][5]["supplement"]["income"][0].update(age=32),
            lambda r: r["cases"][5]["case"]["subjects"][1].update(date_of_birth="1980-01-01"),
            lambda r: r["cases"][5]["case"]["subjects"][1].update(unknown_field=True),
            lambda r: r["cases"][5]["case"]["subjects"][1].update(id="person-name"),
            lambda r: r["cases"][5]["supplement"]["entities"][0]["owners"][0].update(subject_ref="ref-other"),
            lambda r: r["cases"][5]["supplement"]["income"][0]["sources"][0].update(amount=-1),
            lambda r: r["cases"][5]["supplement"]["entities"][0]["owners"][0].update(votes=101),
            lambda r: next(e for e in r["evidence"] if e["field"].endswith("/amount")).update(source_ref="ref-wrong"),
            lambda r: next(e for e in r["evidence"] if e["field"].endswith("/amount")).update(
                recorded_at="2020-01-01T00:00:00Z"
            ),
            lambda r: next(e for e in r["evidence"] if e["field"].endswith("/records_through")).update(
                effective_at="2026-01-01T12:00:00Z"
            ),
            lambda r: r["evidence"].pop(),
        ):
            changed = copy.deepcopy(request)
            mutate(changed)
            changed["input_digest"] = input_digest(changed)
            reply = copy.deepcopy(response)
            reply["input_digest"] = changed["input_digest"]
            reply["decision_digest"] = decision_digest(reply)
            rejected(changed, reply)
    monkeypatch.setitem(contract.WIRE_V11, "contracts/ybs-evidence-1.1.schema.json", "0" * 64)
    rejected(request, response)


def test_wire_rechecks_manifest_bytes_after_release_verification(v11_root, monkeypatch):
    from los.review import contract

    monkeypatch.setattr(contract, "ROOT", v11_root)
    original_verify = contract.verify_release
    original_read = Path.read_bytes

    def verify_then_change_read(root):
        lock = original_verify(root)

        def changed(path):
            raw = original_read(path)
            return raw + b" " if path == root / "suite_data/manifest.json" else raw

        monkeypatch.setattr(Path, "read_bytes", changed)
        return lock

    monkeypatch.setattr(contract, "verify_release", verify_then_change_read)
    with pytest.raises(ResponseError):
        contract._wire()


def test_v11_ownership_totals_are_exact(v11_root):
    from los.review import contract

    pair = contract.loads((v11_root / "suite_data/vectors/exchange-1.1.json").read_bytes())["examiner"]
    entry = pair["request"]["cases"][5]
    case, supplement = copy.deepcopy(entry["case"]), copy.deepcopy(entry["supplement"])
    case["subjects"].append({"id": "ref-other", "type": "person"})
    owner = supplement["entities"][0]["owners"][0]
    owner.update(votes=99, beneficial_ownership=99)
    second = {**owner, "subject_ref": "ref-other", "votes": 1, "beneficial_ownership": 1}
    supplement["entities"][0]["owners"].append(second)
    schema = contract.loads((v11_root / "suite_data/contracts/ybs-evidence-1.1.schema.json").read_bytes())
    as_of = datetime.fromisoformat(pair["request"]["as_of"].replace("Z", "+00:00"))
    zone = ZoneInfo(pair["request"]["time_zone"])
    assert contract._ybs_scope(case, supplement, schema, as_of, zone)
    for field in ("votes", "beneficial_ownership"):
        second[field] = Decimal("1.00000000000000000000000000001")
        with pytest.raises(ResponseError):
            contract._ybs_scope(case, supplement, schema, as_of, zone)
        second[field] = 1


def test_v10_replay_on_v11_and_v11_rejected_on_v10(v11_root, monkeypatch):
    from los.review import contract

    old_vectors = contract.loads((v11_root / "suite_data/vectors/exchange.json").read_bytes())
    lock = json.loads((v11_root / "suite.lock.json").read_bytes())
    monkeypatch.setattr(contract, "ROOT", v11_root)
    pair = copy.deepcopy(old_vectors["examiner"])
    request, response = pair["request"], pair["response"]
    for obj in (request, response):
        obj["bundle_digest"], obj["config_digest"] = lock["bundle_id"], lock["config_sha256"]
    request["input_digest"] = input_digest(request)
    response["input_digest"] = request["input_digest"]
    response["decision_digest"] = decision_digest(response)
    assert check(request, response) == response
    monkeypatch.setattr(contract, "ROOT", ROOT)
    if json.loads((ROOT / "suite.lock.json").read_bytes())["contract_version"] == "1.0":
        pair = contract.loads((v11_root / "suite_data/vectors/exchange-1.1.json").read_bytes())["examiner"]
        request, response = pair["request"], pair["response"]
        old_lock = json.loads((ROOT / "suite.lock.json").read_bytes())
        for obj in (request, response):
            obj["bundle_digest"], obj["config_digest"] = old_lock["bundle_id"], old_lock["config_sha256"]
        request["input_digest"] = input_digest(request)
        response["input_digest"] = request["input_digest"]
        response["decision_digest"] = decision_digest(response)
        rejected(request, response)


def test_v11_finding_binds_supplement_leaf(v11_root, monkeypatch):
    from los.review import contract

    monkeypatch.setattr(contract, "ROOT", v11_root)
    pair = contract.loads((v11_root / "suite_data/vectors/exchange-1.1.json").read_bytes())["examiner"]
    request, response = pair["request"], pair["response"]
    lock = json.loads((v11_root / "suite.lock.json").read_bytes())
    for obj in (request, response):
        obj["bundle_digest"], obj["config_digest"] = lock["bundle_id"], lock["config_sha256"]
    request["input_digest"] = input_digest(request)
    response["input_digest"] = request["input_digest"]
    field = "/supplement/entities/0/owners/0/active_producer"
    evidence = next(e for e in request["evidence"] if e["field"] == field)
    response["domains"][5].update(state="unable_to_determine", reason="ambiguous")
    response["view"]["findings"] = [
        {
            "domain": "ybs",
            "rule_id": "YBS-PERSON-*-PRODUCER",
            "outcome": "unable_to_determine",
            "fact": {"field": field, "value": True},
            "citation": "12 CFR 614.4165(b)(1)(i)",
            "basis": "regulatory",
            "source_version": evidence["source_version"],
            "evidence_ref": evidence["source_ref"],
        }
    ]
    response["decision_digest"] = decision_digest(response)
    assert check(request, response) == response
    response["view"]["findings"][0]["fact"]["value"] = False
    rejected(request, response)


@pytest.fixture
def exchange(vectors):
    lock = json.loads((ROOT / "suite.lock.json").read_bytes())

    def make(role):
        pair = copy.deepcopy(vectors[role])
        request, response = pair["request"], pair["response"]
        for obj in (request, response):
            obj["bundle_digest"], obj["config_digest"] = lock["bundle_id"], lock["config_sha256"]
        request["input_digest"] = input_digest(request)
        response["input_digest"] = request["input_digest"]
        response["decision_digest"] = decision_digest(response)
        return request, response

    return make


def check(request, response, **kwargs):
    return validate_response(
        canonical(response),
        request,
        expected_bundle=request["bundle_digest"],
        expected_config=request["config_digest"],
        **kwargs,
    )


def rejected(request, response):
    with pytest.raises(ResponseError, match="^review response rejected$"):
        check(request, response)


def test_golden_roles_and_shared_digest(exchange):
    officer_req, officer = exchange("loan_officer")
    examiner_req, examiner = exchange("examiner")
    assert check(officer_req, officer) == officer
    assert check(examiner_req, examiner) == examiner
    assert officer["input_digest"] == examiner["input_digest"]
    assert officer["decision_digest"] == examiner["decision_digest"]
    assert examiner["domains"][0]["state"] == "not_run"


@pytest.mark.parametrize(
    "field",
    ["application_ref", "request_ref", "as_of", "bundle_digest", "config_digest", "input_digest", "version", "role"],
)
def test_rejects_identity_mismatch(exchange, field):
    request, response = exchange("examiner")
    response[field] = "not-the-expected-value"
    rejected(request, response)


def test_wrong_role_extra_and_unknown_link(exchange):
    request, response = exchange("loan_officer")
    response["view"]["kind"] = "examiner"
    rejected(request, response)
    request, response = exchange("loan_officer")
    response["view"]["findings"] = []
    rejected(request, response)
    request, response = exchange("loan_officer")
    response["view"]["actions"][0]["link_id"] = "https://example.invalid/private"
    rejected(request, response)


def test_bad_or_oversized_json_is_scoped(exchange):
    request, response = exchange("examiner")
    for raw in (b'{"secret":"synthetic", "secret":1}', b"\xff", b"x" * 262145, b'{"x":NaN}'):
        with pytest.raises(ResponseError, match="^review response rejected$"):
            validate_response(
                raw, request, expected_bundle=request["bundle_digest"], expected_config=request["config_digest"]
            )


def test_domain_order_and_limited_state_cannot_be_falsified(exchange):
    request, response = exchange("examiner")
    response["domains"][0], response["domains"][1] = response["domains"][1], response["domains"][0]
    response["decision_digest"] = decision_digest(response)
    rejected(request, response)
    request, response = exchange("examiner")
    response["domains"][1].update(state="satisfied", coverage="triggered")
    response["decision_digest"] = decision_digest(response)
    rejected(request, response)


def test_unavailable_and_missing_states_remain_visible(exchange):
    request, response = exchange("examiner")
    response["domains"][1].update(state="unavailable", reason="restricted")
    response["decision_digest"] = decision_digest(response)
    assert check(request, response)["domains"][1]["state"] == "unavailable"
    del response["domains"][1]["reason"]
    response["decision_digest"] = decision_digest(response)
    rejected(request, response)


def test_unknown_finding_and_unscoped_evidence_are_rejected(exchange):
    request, response = exchange("examiner")
    response["domains"][0].update(state="review_required", coverage="triggered")
    response["view"]["findings"] = [
        {
            "domain": "elig",
            "rule_id": "invented",
            "outcome": "review_required",
            "fact": {"field": "/transaction_date", "value": "2026-06-01"},
            "citation": "invented",
            "basis": "regulatory",
            "source_version": "ref-v1",
            "evidence_ref": "ref-evidence",
        }
    ]
    response["decision_digest"] = decision_digest(response)
    rejected(request, response)


def test_officer_hidden_comparison_commitment_is_accepted(exchange):
    request, response = exchange("loan_officer")
    response["domains"][0].update(state="satisfied", coverage="triggered", comparison="match")
    response["comparison_digest"] = "c" * 64
    response["decision_digest"] = decision_digest(response)
    assert check(request, response) == response
    # The receiver cannot verify the hidden proof from the officer view alone.
    with pytest.raises(ResponseError):
        check(request, response, comparison_proofs=[])


def test_decision_and_comparison_digest_tampering(exchange):
    request, response = exchange("examiner")
    response["comparison_digest"] = "a" * 64
    response["decision_digest"] = decision_digest(response)
    rejected(request, response)
    request, response = exchange("examiner")
    response["decision_digest"] = "a" * 64
    rejected(request, response)
    assert response["comparison_digest"] == comparison_digest([])


def test_released_canonical_digest_vectors(vectors):
    from hashlib import sha256

    from los.review.contract import loads

    sample = loads((ROOT / "suite_data/vectors/digests.json").read_bytes())
    assert canonical(sample["canonical_example"]).decode() == sample["canonical_utf8"]
    assert sha256(canonical(sample["canonical_example"])).hexdigest() == sample["sha256"]
    for role in ("loan_officer", "examiner"):
        request, response = vectors[role]["request"], vectors[role]["response"]
        assert input_digest(request) == sample["input_digest"]
        assert decision_digest(response) == sample["decision_digest"]


def test_scoped_comparison_requires_true_matching_evidence(exchange):
    from los.review.contract import _leaves

    request, response = exchange("examiner")
    request["as_of"] = response["as_of"] = "2026-12-31T12:00:00Z"
    domains = json.loads((ROOT / "suite_data/vectors/domain-cases.json").read_bytes())["domains"]
    cases = {
        key: copy.deepcopy(next(x for x in domains if x["domain"] == key)["complete"]["case"])
        for key in ("trid", "ecoa")
    }
    cases["trid"]["application_received_date"] = cases["ecoa"]["application_received_date"]
    event_fields = {
        "application_received_date": "receipt",
        "decision_date": "decision",
        "rate_set_date": "rate_set",
        "consummation_date": "consummation",
        "settlement_date": "settlement",
        "booking_date": "booking",
    }
    for index, key in ((7, "trid"), (10, "ecoa")):
        request["cases"][index] = {"domain": key, "state": "ready", "case": cases[key]}
        for field in _leaves(cases[key]):
            comparable = field == "/application_received_date"
            request["evidence"].append(
                {
                    "domain": key,
                    "field": field,
                    "request_ref": "ref-request",
                    "subject_ref": "ref-subject",
                    "source_type": "record",
                    "source_ref": "ref-evidence",
                    "source_version": "ref-v1",
                    "effective_at": "2026-06-01T00:00:00Z",
                    "recorded_at": "2026-06-02T00:00:00Z",
                    "purpose": "business",
                    "meaning": (
                        "application_receipt"
                        if comparable
                        else "decision_date"
                        if key == "ecoa" and field == "/decision_date"
                        else "other"
                    ),
                    "unit": "date" if comparable or (key == "ecoa" and field == "/decision_date") else "none",
                    "event": event_fields.get(field.rsplit("/", 1)[-1], "decision"),
                }
            )
    request["input_digest"] = input_digest(request)
    response["input_digest"] = request["input_digest"]
    response["domains"][7] = {"domain": "trid", "state": "satisfied", "coverage": "triggered", "comparison": "match"}
    response["domains"][10] = {
        "domain": "ecoa",
        "state": "review_required",
        "coverage": "triggered",
        "comparison": "not_run",
        "reason": "not_built",
    }

    def observation(domain):
        evidence = next(
            x for x in request["evidence"] if x["domain"] == domain and x["field"] == "/application_received_date"
        )
        return {
            "domain": domain,
            "field": evidence["field"],
            "request_ref": evidence["request_ref"],
            "subject_ref": evidence["subject_ref"],
            "document_ref": evidence["source_ref"],
            "source_version": evidence["source_version"],
            "purpose": evidence["purpose"],
            "event": evidence["event"],
            "at": evidence["effective_at"],
            "meaning": evidence["meaning"],
            "unit": evidence["unit"],
            "value": cases[domain]["application_received_date"],
        }

    proof = [
        {"domain": "trid", "proof": {"status": "match", "left": observation("trid"), "right": observation("ecoa")}}
    ]
    response["view"]["comparisons"] = proof
    response["comparison_digest"] = comparison_digest(proof)
    response["decision_digest"] = decision_digest(response)
    assert check(request, response)["view"]["comparisons"] == proof
    officer_request = copy.deepcopy(request)
    officer_request["role"] = "loan_officer"
    officer = copy.deepcopy(response)
    officer["role"] = "loan_officer"
    officer["view"] = {"kind": "loan_officer", "summary": "Review is limited.", "actions": []}
    assert check(officer_request, officer) == officer
    assert check(officer_request, officer, comparison_proofs=proof) == officer
    assert officer["comparison_digest"] == response["comparison_digest"]
    proof[0]["proof"]["right"]["value"] = "2020-01-01"
    response["comparison_digest"] = comparison_digest(proof)
    response["decision_digest"] = decision_digest(response)
    rejected(request, response)


def test_catalog_finding_requires_exact_evidence(exchange):
    request, response = exchange("examiner")
    response["domains"][0].update(state="review_required", coverage="triggered")
    finding = {
        "domain": "elig",
        "rule_id": "ELIG-COVERAGE",
        "outcome": "review_required",
        "fact": {"field": "/transaction_date", "value": "2026-06-01"},
        "citation": "12 CFR 613.3000(b)",
        "basis": "regulatory",
        "source_version": "ref-v1",
        "evidence_ref": "ref-evidence",
    }
    response["view"]["findings"] = [finding]
    response["decision_digest"] = decision_digest(response)
    assert check(request, response)["view"]["findings"] == [finding]
    finding["evidence_ref"] = "ref-other"
    rejected(request, response)


def test_compatible_policy_only_release_with_same_wire(exchange, tmp_path, monkeypatch):
    import shutil
    from hashlib import sha256

    from los.review import contract
    from los.suite_data import _canonical

    shutil.copytree(ROOT / "suite_data", tmp_path / "suite_data")
    shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
    manifest_path = tmp_path / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    yaml_path = tmp_path / "suite_data/config/lending.yaml"
    text = yaml_path.read_text()
    marker = "      predecessor: ''\n      value: '35'\n  - key: policy.native.ybs_beginning_max_years"
    assert marker in text
    yaml_path.write_text(text.replace(marker, marker.replace("value: '35'", "value: '36'"), 1))
    names = ("config/lending.yaml", "config/lending.json", "projections/los.json", "projections/compliance.json")
    for name in names[1:]:
        path = tmp_path / "suite_data" / name
        value = json.loads(path.read_bytes())
        setting = next(x for x in value["settings"] if x["key"] == "policy.native.ybs_young_max_age")
        setting["rows"][0]["value"] = "36"
        path.write_bytes(_canonical(value))
    for name in names:
        raw = (tmp_path / "suite_data" / name).read_bytes()
        entry = next(x for x in manifest["core"]["files"] if x["path"] == name)
        entry.update(bytes=len(raw), sha256=sha256(raw).hexdigest())
    bundle = sha256(_canonical(manifest["core"])).hexdigest()
    manifest["bundle_id"] = bundle
    manifest_raw = _canonical(manifest)
    manifest_path.write_bytes(manifest_raw)
    lock_path = tmp_path / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(
        bundle_id=bundle,
        manifest_sha256=sha256(manifest_raw).hexdigest(),
        config_sha256=sha256(yaml_path.read_bytes()).hexdigest(),
    )
    lock_path.write_bytes(_canonical(lock))
    monkeypatch.setattr(contract, "ROOT", tmp_path)
    request, response = exchange("examiner")
    for obj in (request, response):
        obj["bundle_digest"], obj["config_digest"] = bundle, lock["config_sha256"]
    request["input_digest"] = input_digest(request)
    response["input_digest"] = request["input_digest"]
    response["decision_digest"] = decision_digest(response)
    assert check(request, response) == response
    # A differently sealed release with changed wire bytes is not v1-compatible.
    schema_path = tmp_path / "suite_data/contracts/response.schema.json"
    raw_schema = schema_path.read_bytes().replace(b'"type": "object"', b'"description": "changed", "type": "object"', 1)
    schema_path.write_bytes(raw_schema)
    entry = next(x for x in manifest["core"]["files"] if x["path"] == "contracts/response.schema.json")
    entry.update(bytes=len(raw_schema), sha256=sha256(raw_schema).hexdigest())
    changed_bundle = sha256(_canonical(manifest["core"])).hexdigest()
    manifest["bundle_id"] = changed_bundle
    manifest_raw = _canonical(manifest)
    manifest_path.write_bytes(manifest_raw)
    lock.update(bundle_id=changed_bundle, manifest_sha256=sha256(manifest_raw).hexdigest())
    lock_path.write_bytes(_canonical(lock))
    for obj in (request, response):
        obj["bundle_digest"] = changed_bundle
    request["input_digest"] = input_digest(request)
    response["input_digest"] = request["input_digest"]
    response["decision_digest"] = decision_digest(response)
    rejected(request, response)


def test_trusted_release_and_expected_request_are_checked(exchange):
    request, response = exchange("examiner")
    with pytest.raises(ResponseError, match="^review response rejected$"):
        validate_response(
            canonical(response), request, expected_bundle="a" * 64, expected_config=request["config_digest"]
        )
    request["cases"][0]["case"]["transaction_date"] = "2026-06-02"
    rejected(request, response)


def test_examiner_cannot_hide_a_positive_comparison(exchange):
    request, response = exchange("examiner")
    response["domains"][0].update(state="satisfied", coverage="triggered", comparison="match")
    response["decision_digest"] = decision_digest(response)
    rejected(request, response)


def test_depth_and_unavailable_cases_do_not_turn_into_passes(exchange):
    request, response = exchange("examiner")
    nested = b"[" * 25 + b"0" + b"]" * 25
    with pytest.raises(ResponseError, match="^review response rejected$"):
        validate_response(
            nested, request, expected_bundle=request["bundle_digest"], expected_config=request["config_digest"]
        )
    response["domains"][1].update(state="not_applicable", coverage="outside_scope")
    response["decision_digest"] = decision_digest(response)
    rejected(request, response)
