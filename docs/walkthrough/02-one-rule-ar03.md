# One rule: Regulation Z coverage (AR-03)

This page follows one applicability rule from the regulation to the screen. The rule is AR-03, Regulation Z coverage. After this page you can read a rule table in the specification and find the function that carries it out. You can find the tests that prove each row of the table, the determination row that the engine stores, and the screen that shows the result. You can also change the rule and predict which tests fail.

Read page 01 (the fact pattern) first. This page uses facts, but it does not explain how the system stores them.

## The thread

1. **The regulation and the table in the specification (AR-03, Part II, section 5).**
Regulation Z (12 CFR Part 1026) does not apply to all credit. Section 1026.3(a) exempts credit for a business, commercial or agricultural purpose. It also exempts credit to a borrower that is not a natural person. The specification turns these two sentences into a table with three rows. The table has the mark **[V]**: the author checked it against the regulation text. No lawyer reviewed it.

Source: `docs/spec/regulation-driven-loan-origination-requirements.md`

```markdown
#### AR-03 Regulation Z coverage **[V]**

| Condition | Outcome |
|---|---|
| AR-01 is `agricultural` or `business_commercial` | Exempt, § 1026.3(a)(1) |
| Borrower is not a natural person | Exempt, § 1026.3(a)(2) |
| Otherwise | Covered |
```

The first row reads the result of another rule, AR-01 (primary purpose). AR-01 is not a fact that a user types. It is a rule result too. The factors that AR-01 uses for a mixed purpose are marked **[U]** (not checked) in the specification, and the method is question OI-07 for counsel.

2. **The outcomes and the first row of the table (AR-03).**
One rule is one module. The module names its outcomes as constants and lists them in `OUTCOMES`. The decorator `rule` registers the function with its subject (a credit request) and the rule it depends on (AR-01). The decorator `implements` links the function to the specification ID. The first `if` is the first row of the table.

Source: `src/los/rules/ar03_reg_z_coverage.py`

```python
EXEMPT_PURPOSE = "exempt_business_or_agricultural_purpose"
EXEMPT_NOT_NATURAL_PERSON = "exempt_not_a_natural_person"
COVERED = "covered"
OUTCOMES = (EXEMPT_PURPOSE, EXEMPT_NOT_NATURAL_PERSON, COVERED, INDETERMINATE)

BORROWER_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}


@rule("AR-03", subject="credit_request", depends_on=("AR-01",), outcomes=OUTCOMES)
@implements("AR-03")
def reg_z_coverage(ctx: RuleContext, credit_request_id: str) -> Result:
    primary_purpose = ctx.outcome("AR-01", credit_request_id)
    if primary_purpose.outcome in ("agricultural", "business_commercial"):
        return Result(
            EXEMPT_PURPOSE,
            rationale=f"The primary purpose is {primary_purpose.outcome}, so Regulation Z does not apply.",
            cites=("12 CFR 1026.3(a)(1)",),
        )
```

The result carries a rationale in plain English and the paragraph that governs it. The screen shows both. The marker `implements` fills the registry in `src/los/spec.py`, so a person can find the code for each ID.

3. **The second row: the borrower is not a natural person (AR-03).**
The rule goes from the credit request to its application, and from the application to each party. Only a party with a borrower role counts. A guarantor does not make the loan a consumer loan. The rule reads every fact through its context, `ctx`. It never opens the database.

Source: `src/los/rules/ar03_reg_z_coverage.py`

```python
    # The purpose is consumer or not yet known. The second exemption can still decide the question.
    application_id = ctx.parent("credit_request", credit_request_id, "application")
    borrower_kinds = []
    for link_id in ctx.children("application", application_id, "application_party"):
        if ctx.fact("application_party", link_id, "role") in BORROWER_ROLES:
            party_id = ctx.parent("application_party", link_id, "party")
            borrower_kinds.append(ctx.fact("party", party_id, "party_kind"))
    if not borrower_kinds:
        raise MissingFact("application", application_id, "application_party")
    if all(kind == "legal_entity" for kind in borrower_kinds):
        return Result(
            EXEMPT_NOT_NATURAL_PERSON,
            rationale="No borrower is a natural person, so Regulation Z does not apply.",
            cites=("12 CFR 1026.3(a)(2)",),
        )
```

The order matters. When AR-01 is not yet decided, the second exemption can still decide the question. An application whose borrowers are all legal entities is exempt, whatever the purpose. Only after the two exemptions does the rule return `covered`, or `indeterminate` when AR-01 has no answer.

4. **A missing fact gives `indeterminate` (DT-1, section 3.9).**
The specification says that `indeterminate` is the most restrictive outcome. A loan cannot close on it. The rule does not test each fact for absence. When a fact is absent or `Unknown`, the context raises `MissingFact`. The function `evaluate` catches it and returns a result that names the missing fact.

Source: `src/los/rules/base.py`

```python
def evaluate(rule_id: str, ctx: RuleContext, subject_id: str) -> Result:
    """Run one rule. A missing fact gives `indeterminate` with the name of the fact (DT-1)."""
    try:
        return RULES[rule_id].function(ctx, subject_id)
    except MissingFact as missing:
        return Result(
            INDETERMINATE,
            rationale=f"The rule cannot decide: {missing.reference} is not known.",
            missing_facts=(missing.reference,),
        )
```

So the rule function stays short. It reads in the same order as the table. The name of the missing fact goes to a task, so a person knows what to collect.

5. **The tests prove each row of the table (AR-03).**
The test file has the marker pytestmark with the ID AR-03. A helper function `context` builds one application, one credit request and one party from plain dictionaries, with the class method `for_test` of `RuleContext`. No database is needed. Each test name says which row it proves.

Source: `tests/rules/test_ar03.py`

```python
@pytest.mark.parametrize("purpose", ["agricultural", "business_commercial"])
def test_business_or_agricultural_purpose_is_exempt(purpose):
    result = reg_z_coverage(context(purpose), "CR1")
    assert result.outcome == EXEMPT_PURPOSE
    assert "1026.3(a)(1)" in result.cites[0]


def test_consumer_purpose_with_an_entity_borrower_is_exempt():
    assert reg_z_coverage(context("consumer", party_kind="legal_entity"), "CR1").outcome == EXEMPT_NOT_NATURAL_PERSON


def test_consumer_purpose_with_a_natural_person_is_covered():
    assert reg_z_coverage(context("consumer"), "CR1").outcome == COVERED


def test_consumer_purpose_without_a_borrower_is_indeterminate():
    result = evaluate("AR-03", context("consumer", role="guarantor"), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == ("application:APP1:application_party",)
```

Other tests in the same file prove the guarantor case, an undecided AR-01 and a missing `party_kind`. The last test checks that the context records each fact and outcome that the rule read. The engine needs that record in the next step.

6. **The engine stores a determination (F-3, F-4, section 3.9).**
The engine runs the rules in dependency order, so AR-01 runs before AR-03. For each subject it builds a context over the database and calls `evaluate`. It stores a new determination only when the result differs from the current one.

Source: `src/los/rules/engine.py`

```python
    changes: list[Change] = []
    as_of = rt.clock.today()
    for rule_id in rule_order():
        if only is not None and rule_id != only[0]:
            continue
        info = RULES[rule_id]
        for subject_id in subjects(rt, application_id, info.subject):
            if only is not None and subject_id != only[1]:
                continue
            ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), as_of)
            result = evaluate(rule_id, ctx, subject_id)
            old = determinations.current(rt.conn, rule_id, subject_id)
            if not _differs(old, result, ctx, info.version):
                continue
            determinations.store(rt.conn, rule_id, subject_id, result, ctx, rt.clock)
            changes.append((rule_id, subject_id, old.outcome if old else None, result.outcome))
            _sync_task(rt, application_id, rule_id, subject_id, result)
```

The function `store` in `src/los/rules/determinations.py` writes the outcome, the rule version, the rationale, the cites and the record of what the rule read (facts, parameters and outcomes of other rules). It closes the earlier row with `superseded_at`. It deletes nothing. When a fact changes, the engine finds the determinations that read it and runs the rules again (F-4). An override is a separate record that a second user approves. It never edits the determination (F-3).

7. **The screen shows the determination and why (section 3.9).**
The screens reach the product only through operations. The module `src/los/operations/determinations.py` gives the operations determinations.list, determinations.get and determinations.run, and the override operations. The route for one determination calls determinations.get. For each fact that the rule read, the function `_fact` splits the key into entity, ID and attribute. It calls facts.history and shows the value of the version that the rule read, with a label and a link to the history. When the user may not read the value, the screen shows "Not shown".

Source: `src/los/web/routes/compliance.py`

```python
def _fact(request: Request, key: str, fact_id: Any, known: dict[str, str]) -> dict:
    """One fact that a rule read. `key` is `entity:id:attribute`; `fact_id` names the version that the rule read."""
    entity, _, rest = key.partition(":")
    entity_id, _, name = rest.rpartition(":")
    attribute = _entity(request, entity).get(name)
    record = words(entity)
    if entity_id in known:
        record = f"{record}: {known[entity_id]}"
    label = plain(attribute["label"]) if attribute else words(name)
    if (entity, name) == ("collateral", "state"):
        label = "Property jurisdiction"
    item = {"record": record, "label": label, "history": ""}
    if attribute is None:
        return {**item, "value": "Not shown"}
    outcome = operate(request, "facts.history", path={"entity": entity, "entity_id": entity_id, "attribute": name})
    if not outcome.ok:
        return {**item, "value": "Not shown"}
    found = next((row["value"] for row in outcome.data["items"] if str(row["fact_id"]) == str(fact_id)), None)
    item["history"] = f"/e/{entity}/{entity_id}/{name}/history"
    if attribute.get("type") == "Record":
        from los.web.routes.facts import shown

        return {**item, "value": shown(found, attribute, known)}
    return {**item, "value": _value(found, attribute, known)}
```

The same data is available with no screen. An API client calls GET /api/v1/determinations/{determination_id} and gets the same result as JSON. The screen can do nothing that the API cannot do.

## What the proof of concept does not do

Section 1026.3 has more exemptions than the two in the table. The specification names two, and the rule builds only those two. The result of AR-03 depends on AR-01, and the AR-01 method for a mixed-purpose loan is a working assumption (OI-07), not a legal answer. The determination stores the version ID of each fact that the rule read, not a copy of the value; the screen reads each value from the history of the fact. No lawyer reviewed the rule, the table or the tests.

## Exercise

Open `src/los/rules/ar03_reg_z_coverage.py`. Add `"guarantor"` to `BORROWER_ROLES`. Then run the tests of the rule with python3 scripts/dev.py test tests/rules/test_ar03.py.

Predict the result before you run it:

- `test_a_guarantor_who_is_a_person_does_not_make_an_entity_loan_covered` fails. The individual guarantor now counts as a borrower, so not all borrowers are legal entities, and the outcome becomes `covered`.
- `test_consumer_purpose_without_a_borrower_is_indeterminate` fails. The guarantor now counts, so the list of borrower kinds is not empty, and the outcome becomes `covered`.
- The tests of the first row still pass. The purpose check comes before the borrower loop.

Then undo the change. Ask yourself one more question: if the change were correct, what else must change? The decorator `rule` has a `version` argument. Raise it when the logic changes. The engine compares the stored version with the version of the rule, so the next run stores a new determination for each subject.
