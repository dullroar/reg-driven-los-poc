# A gate: G-05, the stop before consummation

After this page you can follow one gate from the specification to the code and the tests. You can find the row of G-05 in the specification and the function that carries it out. You can say where each blocker code comes from and which test proves it. You can also see how the act of consummation uses the gate, and why the act writes nothing when the gate blocks.

## The thread

1. **G-05 and DT-1: what a gate is** (Part II, section 7.3 and section 3.9 of `docs/spec/regulation-driven-loan-origination-requirements.md`).

   Section 7.3 says: "A gate is a hard stop." G-05 stands "before" consummation. Its conditions are: "No `indeterminate` determinations; `earliest_consummation_date` reached; DL-13 to DL-17 met; DL-24 and DL-25 met; DL-26 to DL-29 met; stock purchase and at-risk disclosure complete; joint-intent and signing-authority evidence on file; approved terms equal document terms (201)". Rule DT-1 in section 3.9 adds that `indeterminate` "is treated as the most restrictive outcome for gating".

   A gate does not raise an error for a business reason. It returns a list of blockers. Each blocker has a code, a plain text and the specification ID behind it. A person can then see what is missing and why the law asks for it.

Source: `src/los/workflow/gates/__init__.py`

```python
@dataclass(frozen=True)
class Blocker:
    """One reason why an act is stopped."""

    code: str
    text: str
    spec_id: str


@dataclass(frozen=True)
class GateResult:
    """The result of a gate. `passed` is true when `blockers` is empty."""

    passed: bool
    blockers: tuple[Blocker, ...] = ()
```

2. **G-05, DT-1, DL-02 and DL-05: the first checks** (sections 7.3, 3.9 and 7.2).

   The decorator `@gate("G-05")` puts the function in the registry of gates when its module is imported. The decorator `@implements("G-05", "201")` names the specification IDs, so that the trace script can find the code. The function first collects one blocker for each current determination that is `indeterminate` (DT-1). It reads all determinations of the application, its credit requests, its collateral links and its collateral, not a fixed list of rules. It also checks the applicable military lending rate, terms and evidence, the HPML appraisal evidence and any request-specific disclosure needed for grouped EIR. Then it checks that the trigger events of the TRID waiting periods (DL-02, DL-05) are on record when those rules apply. Without the trigger event, no waiting period can be computed, so the gate must stop.

Source: `src/los/workflow/gates/g05_g07.py`

```python
@gate("G-05")
@implements("G-05", "201")
def consummation_gate(rt: Runtime, application_id: str, **context: Any) -> GateResult:
    """Stop consummation until each condition of G-05 holds. `context["consummation_date"]` defaults to today."""
    blockers = _indeterminate_blockers(rt, application_id)
    from los.workflow.gates.mla_mapr_draft import mapr_blockers, prepayment_blockers

    consummation_date = _day(context.get("consummation_date"), rt.clock.today())
    blockers.extend(mapr_blockers(rt, application_id, "G-05", expected_advance_on=consummation_date))
    blockers.extend(prepayment_blockers(rt, application_id))
    from los.workflow.gates.mla_terms_draft import terms_blockers

    blockers.extend(terms_blockers(rt, application_id, "G-05", expected_advance_on=consummation_date))
```

The gate also checks the dated scope, the HPML appraisal and the documented disclosures before it reads the TRID waiting periods.

Source: `src/los/workflow/gates/g05_g07.py`

```python
    waiting = [r for r in _rules(rt) if r.spec_id in ("DL-02", "DL-05")]
    recorded_waits = {
        d.deadline_rule_id
        for d in deadlines_of(rt, application_id)
        if d.status in ("open", "met", "waived") and d.due_at is not None
    }
    for rule in waiting:
        if applies(rt, application_id, rule) and rule.spec_id not in recorded_waits:
            blockers.append(
                Blocker(f"{rule.spec_id}_NOT_MET", f"The event for {rule.spec_id} is not on file.", rule.spec_id)
            )
```

3. **DL-R2, the conditions, and IC-3** (sections 7.2, 7.3 and 10).

   DL-R2 in section 7.2 defines `earliest_consummation_date` as "the latest of the dates produced by DL-02, DL-04, DL-05, DL-06, DL-14, DL-16". The gate compares the planned consummation date with it. The blocker of this check names DL-R2, not G-05, because DL-R2 is the rule that gives the date. Next, the gate reads each condition deadline in the tuple `CONDITION_RULES` (DL-13 to DL-17, DL-24 to DL-30, DL-33 and DL-34). It assesses valuation-copy evidence separately from a generic condition row. For each designated credit request it compares current building policy evidence with the required coverage on the consummation date. Last, it checks the stock purchase, the parties and the terms. The terms check is the three-way reconciliation of IC-3 (section 10): the approved terms must equal the executed terms. These checks can produce separate blockers for a missing scoped act and deficient underlying coverage.

Source: `src/los/workflow/gates/g05_g07.py`

```python
    earliest = max(
        (
            d.due_at
            for d in deadlines_of(rt, application_id)
            if d.deadline_rule_id not in ("DL-14 waiting", "DL-16 waiting")
            and d.status in ("open", "met")
            and d.cls == "M"
            and d.due_at is not None
            and any(r.spec_id == d.deadline_rule_id and r.method == "not_before" for r in _rules(rt))
        ),
        default=None,
    )
    for spec_id, hpml in (("DL-14", False), ("DL-16", True)):
        rule = next((r for r in _rules(rt) if r.spec_id == spec_id), None)
        if rule and applies(rt, application_id, rule):
            valid, reason, copy_wait = valuation_copy_assessment(rt, application_id, consummation_date, hpml=hpml)
            if copy_wait is not None:
                earliest = max(earliest, copy_wait) if earliest else copy_wait
                if hpml:
                    blockers.append(Blocker(f"{spec_id}_NOT_MET", reason, spec_id))
            elif not valid:
                blockers.append(Blocker(f"{spec_id}_NOT_MET", reason, spec_id))
    if earliest is not None and consummation_date < earliest:
        blockers.append(
            Blocker(
                "G05_BEFORE_EARLIEST_CONSUMMATION_DATE",
                f"Consummation on {consummation_date.isoformat()} is before the earliest date {earliest.isoformat()}.",
                "DL-R2",
            )
        )
    for rule_id in CONDITION_RULES:
        if rule_id in ("DL-14", "DL-16") or (
            rule_id == "DL-24" and grouped_eir is not None and not all(grouped_eir.values())
        ):
            continue
        found = _duty_blocker(rt, application_id, rule_id)
        if found is not None:
            blockers.append(found)
    if condition_state(rt, application_id, "DL-17") != "not_applicable" and not any(
        blocker.code == "DL-17_NOT_MET" for blocker in blockers
    ):
        escrow_rule = next((rule for rule in _rules(rt) if rule.spec_id == "DL-17"), None)
        if escrow_rule is not None and not stop_events(rt, application_id, escrow_rule, as_of=mla_when):
            blockers.append(
                Blocker(
                    "DL-17_NOT_MET",
                    "Each applicable request needs an established escrow account before consummation.",
                    "DL-17",
                )
            )
    for credit_request_id in ids:
        blockers.extend(_flood_coverage_blockers(rt, credit_request_id, consummation_date, "G-05"))
    blockers.extend(_stock_blockers(rt, ids))
    blockers.extend(_party_blockers(rt, application_id))
    blockers.extend(_terms_blockers(rt, ids, "approved", "executed", "G05_TERMS_DIFFER", "G-05"))
    return result_of(blockers)
```

4. **How one condition is read** (section 7.3, and the reading "Condition state" in section 7.2).

   Section 7.3 says that passing a gate "requires each listed item to be `met`, `not_applicable` by a determination, or overridden by an approved exception with authority". The gate does not decide this alone. It reads the rows that the deadline engine wrote. A row with the status `met`, `waived` or `not_applicable` passes. An `open` or `missed` row blocks. With no row, the condition passes only when the duty does not apply. So the gate and the deadline engine always agree: they read the same rows. The status `waived` lets a waiver of DL-14 (DL-14a) pass the gate. The function `_duty_blocker` in `g05_g07.py` calls `condition_blocker`, which is below. It adds one restriction: a condition that the list of conditions calls open also blocks the gate.

Source: `src/los/workflow/gates/__init__.py`

```python
def condition_blocker(rt: Runtime, application_id: str, deadline_rule_id: str) -> Blocker | None:
    """Return a blocker when the condition deadline `deadline_rule_id` is not satisfied, else `None`.

    The deadline rows decide: `met`, `waived` and `not_applicable` pass, and an `open` or `missed` row blocks.
    With no row, the condition passes only when the duty does not apply (`condition_state`).
    """
    rows = [r for r in deadlines_of(rt, application_id) if r.deadline_rule_id == deadline_rule_id]
    if rows:
        unmet = [r for r in rows if r.status not in SATISFIED_STATUSES]
        if not unmet:
            return None
        text = f"The condition {deadline_rule_id} is not satisfied (status '{unmet[0].status}')."
    elif condition_state(rt, application_id, deadline_rule_id) == "not_applicable":
        return None
    else:
        text = f"The condition {deadline_rule_id} is not satisfied. No record of it is on file."
    return Blocker(f"{deadline_rule_id}_NOT_MET", text, deadline_rule_id)
```

5. **WF-1 and EV-16: the act that the gate stops** (sections 6.1 and 6.2).

   The state diagram of section 6.1 says: "ClosingPrep --> Consummated : all closing gates pass". The function `consummate` is the only code that writes EV-16 (consummation). It checks the state, computes the timestamp it would write for EV-16, and passes that same timestamp to G-05 through `check`. The helper `_refuse` raises a `ControlError` when the result has blockers. The check runs inside the transaction before the act writes an event, a loan or a new status. A refusal rolls back the transaction. Only when the gate passes does the function write EV-16 and move the application to `consummated` (WF-1).

Source: `src/los/workflow/closing.py`

```python
@implements("G-05", "201")
def consummate(rt: Runtime, application_id: str, *, by: str, consummation_date: date) -> list[str]:
    """Consummate the loans of an application. Return the loan IDs, one for each credit request.

    After commitment acceptance, run G-05. Then write EV-16, create the loans and move to `consummated`.
    """
    _require_user(by)
    status = status_of(rt, application_id)
    if status != "closing_prep":
        raise WorkflowError(
            f"The application is '{status}'. Consummation needs 'closing_prep' after commitment acceptance."
        )
    if consummation_date > rt.clock.today():
        raise WorkflowError("Consummation cannot be recorded for a future date.")
    when = _at(rt, consummation_date)
    from los.services.atr import act_evidence
    from los.services.tolerance import preview as tolerance_preview

    loan_ids: list[str] = []
    with transaction(rt.conn):
        _refuse("G-05", check(rt, "G-05", application_id, consummation_date=consummation_date, consummation_at=when))
```

6. **G-05 in the tests** (section 7.3).

   The fixture `grt` builds an application that passes G-05. Each test then removes one fact or adds one record, and expects exactly one blocker code. Then it supplies the missing evidence and expects the gate to pass. This pattern proves two things: the condition blocks, and the condition is the only thing that blocks. Each test carries `pytest.mark.spec(...)` with the IDs that it proves.

Source: `tests/workflow/test_gates_g05_g07.py`

```python
@pytest.mark.spec("G-05")
def test_g05_a_stock_purchase_needs_the_at_risk_disclosure(grt):
    _row(grt, "stock_purchase", "SP1", credit_request_id=REQUEST)
    assert _codes(_g05(grt)) == ["G05_AT_RISK_DISCLOSURE_MISSING"]
    _fact(grt, "stock_purchase", "SP1", "at_risk_disclosure_id", "DOC-1")
    assert _g05(grt).passed
```

Run the tests of this page with `python3 scripts/dev.py test tests/workflow/test_gates_g05_g07.py`.

## What the proof of concept does not do

The gate does not check that a person really did an act. A condition is met when the event of the act is on file. Section 7.2 marks this reading **[U]**. The row of G-05 in section 7.3 does not name DL-30 (the risk-based pricing notice). The readings of the gates under the table add it, and the tuple `CONDITION_RULES` names it. The code asks for joint-intent evidence only when the application has two or more applicants, and for signing-authority evidence only for an entity borrower; these are readings of the project, not text of the specification. When G-05 blocks, `consummate` raises one `ControlError` whose message joins the codes and texts of all blockers.

## Exercise

Open `src/los/workflow/gates/g05_g07.py`. In `consummation_gate`, remove the line `blockers.extend(_stock_blockers(rt, ids))`. Predict the result before you run the tests: `test_g05_a_stock_purchase_needs_the_at_risk_disclosure` in `tests/workflow/test_gates_g05_g07.py` fails at its first `assert`, because the gate returns no blocker. All other G-05 tests pass, because the fixture has no stock purchase. Run `python3 scripts/dev.py test tests/workflow/test_gates_g05_g07.py` to check your prediction. Then put the line back.
