# A change in the law: a new threshold or a new reading

This page shows what to change when a regulation changes. After it, you can tell two kinds of change apart. A new number (a threshold, a day count, an annual limit) is a new parameter version, and no code changes. A new meaning (a new exemption, a new reading of a clock) is a change of the rule code and its tests, and it goes through a specification issue. You can also follow how a changed specification gets back to the public gist.

## Two kinds of change

The specification separates values from logic. Section 1 says: parameters "are configuration, not loan data. Each row is effective-dated and versioned; a determination records the parameter version it used." Section 5 says: "Each rule is a pure function of facts and parameters." So a rule holds the logic, and a parameter row holds the number.

Ask one question first: does the law change a number, or does it change what the rule does? The steps 1 to 5 below are for a number. Steps 6 and 7 are for a change of meaning.

## The thread

### 1. A threshold is a data row (§1.2, AR-05)

Section 1.2 of the specification gives the HPML spreads: "APR exceeds APOR by 1.5 or more points" for a first lien at or below the conforming limit, and 2.5 and 3.5 for the other cases. Each value is marked **[V]** (checked against the text). In the product, each value is one row of a CSV file. The row gives the type, the unit, the first day of effect, the mark and the source paragraph. A regulatory row has no institution decision, so the last column is empty.

Source: `data/reference/parameters/base.csv`

```csv
hpml_spread_first_lien_conforming,regulatory,1.500,Rate,percentage points over APOR,2026-01-01,,V,12 CFR 1026.35(a)(1)(i),
hpml_spread_first_lien_jumbo,regulatory,2.500,Rate,percentage points over APOR,2026-01-01,,V,12 CFR 1026.35(a)(1)(ii),
hpml_spread_subordinate,regulatory,3.500,Rate,percentage points over APOR,2026-01-01,,V,12 CFR 1026.35(a)(1)(iii),
hpml_second_appraisal_days_1,regulatory,90,Int,days,2026-01-01,,V,12 CFR 1026.35(c)(4)(i),
hpml_second_appraisal_pct_1,regulatory,10,Decimal,percent,2026-01-01,,V,12 CFR 1026.35(c)(4)(i),
hpml_second_appraisal_days_2,regulatory,180,Int,days,2026-01-01,,V,12 CFR 1026.35(c)(4)(i),
hpml_second_appraisal_pct_2,regulatory,20,Decimal,percent,2026-01-01,,V,12 CFR 1026.35(c)(4)(i),
```

The same file holds the institution choices. They have the mark `P` and a decision ID. For example, the row `flood_notice_lead_days` carries the decision OI-03b. The specification calls that value "adopted for the proof of concept; counsel to confirm". It is not a value of the law.

### 2. The rule reads the parameter by name (AR-05, §5)

The rule AR-05 does not hold the number. It asks the rule context for the parameter by its name, with `ctx.param("name")`. The conforming limit comes from an annual table. Its name holds the year of the rate set date. The reader checks the selected date and the verified release; missing support holds the result.

Source: `src/los/rules/ar05_hpml.py`

```python
def _threshold(
    ctx: RuleContext, credit_request_id: str, first_lien: bool, rate_set_date: date, collateral_id: str, pricing_id: str
) -> tuple[Decimal, str]:
    """Return the spread threshold of 12 CFR 1026.35(a)(1) and a short name of the lien kind."""
    binding = _binding(ctx)
    if binding not in ("legacy", "matched"):
        raise MissingFact("parameter", "hpml.rate_spread_thresholds", "verified_release")

    def checked_spreads() -> dict[str, Decimal] | None:
        if binding == "legacy":
            return None
        row = ctx.setting(
            "hpml.rate_spread_thresholds",
            unit="none",
            selector="rate_set_date",
            value_type="object",
            as_of=rate_set_date,
        )
        if (
            row is None
            or not isinstance(row.value, dict)
            or row.value.get("operator") != "ge"
            or row.value.get("unit") != "percentage_point"
        ):
            raise MissingFact("parameter", "hpml.rate_spread_thresholds", "dated_row")
        try:
            spreads = {
                name: Decimal(row.value[name])
                for name in ("subordinate_lien", "first_lien_above_limit", "first_lien_at_or_below_limit")
            }
            if any(not value.is_finite() or value < 0 for value in spreads.values()):
                raise ValueError
        except (KeyError, TypeError, ValueError, ArithmeticError):
            raise MissingFact("parameter", "hpml.rate_spread_thresholds", "invalid_row") from None
        return spreads

    if not first_lien:
        spreads = checked_spreads()
        return (
            spreads["subordinate_lien"] if spreads is not None else ctx.param("hpml_spread_subordinate")
        ), "subordinate lien"
    year = rate_set_date.year
    name = f"conforming_limit.{year}.baseline_1_unit"
    limit = ctx.param(name, as_of=rate_set_date)  # check_rule_reads: ignore (annual table)
    if ctx.national_baseline_status(name, rate_set_date) == "review":
        raise MissingFact("parameter", name, "verified_release")
    amount = _loan_amount(ctx, credit_request_id)
```

Because the rule has no number in it, a new spread value does not change this function. The tests of the rule logic also stay valid.

### 3. A read gives the value in effect on a date (§1)

The parameter store keeps every version. A read names a date, and the store gives the version in effect on that date. It also gives the ID of the version. The rule engine stores that ID with the determination. So a later reader can see which number a decision used.

Source: `src/los/params.py`

```python
        if name.count(".") == 2:
            return self._get_annual(name)
        day = _day(as_of)
        row = self.conn.execute(
            "SELECT parameter_version_id, value, type FROM parameter WHERE parameter = ? AND effective_from <= ?"
            " AND (effective_to IS NULL OR effective_to >= ?) ORDER BY effective_from DESC LIMIT 1",
            (name, day, day),
        ).fetchone()
        if row is None:
            return None
```

A name with two dots goes to the annual table. That table is keyed by the year, not by an effective date.

### 4. Two users change a parameter (IC-7, §10)

Control IC-7 says: "Parameter changes (Section 1) are dual-approved, effective-dated and logged." One user proposes a change. Another user approves it. The approval refuses the proposer.

Source: `src/los/params.py`

```python
        change = self.conn.execute("SELECT * FROM parameter_change WHERE change_id = ?", (change_id,)).fetchone()
        if change is None:
            raise FactError(f"unknown change '{change_id}'")
        if change["status"] != "proposed":
            raise ControlError("the change is approved already", spec_ids=("IC-7",))
        if not approved_by or approved_by == change["proposed_by"]:
            raise ControlError("another user than the proposer must approve the change", spec_ids=("IC-7",))
        start = change["effective_from"]
```

After these checks, `approve_change` ends the old version on the day before the new one starts. Then it inserts the new version. It deletes no row. The table `parameter_change` keeps the proposer, the approver and the status.

### 5. The test proves that old determinations keep their version (IC-7)

The specification gives the test of IC-7: "Change a threshold: prior determinations keep their original parameter version." The test changes the lending limit base. First it shows that one user alone cannot do it. Then two users do it. Then it reads the lineage of the earlier AR-15 determination.

Source: `tests/controls/test_ic_7.py`

```python
    # one user alone can not change the threshold
    change_id = rt.params.propose_change(PARAMETER, format(NEW_BASE, "f"), today, "u-admin", source="Board decision 7")
    with pytest.raises(ControlError):
        rt.params.approve_change(change_id, "u-admin")
    assert rt.params.get(PARAMETER, today)[1] == old_version

    # two users change it
    new_version = rt.params.approve_change(change_id, "u-comp")
    assert new_version != old_version
    assert rt.params.get(PARAMETER, today) == (NEW_BASE, new_version)

    # the earlier determination keeps its version and its limit
    kept = lineage(rt, before.determination_id)
    assert [(p.name, p.version, Decimal(p.value)) for p in kept.parameters if p.name == PARAMETER] == [
        (PARAMETER, str(old_version), OLD_BASE)
    ]
```

Later in the same test, the rules run again. The new AR-15 determination uses the new version, and its outcome changes from `over_limit` to `within_limit`. The history is not rewritten: the old determination still shows the old limit.

### 6. A new reading is a code change with an issue (§3.9, CHANGELOG)

Some changes are not a number. A regulation can add an exemption, or a reviewer can find that the code reads a clock in the wrong way. Then the rule function changes, and its test file gets a test for the new case. Section 3.9 of the specification gives each determination a `rule_version`, so a reader can tell which logic produced an old result.

The project does not change the specification in a normal step. The step writes an issue file in `docs/spec/issues/`, with the front matter keys `id`, `spec_ids`, `kind` and `status`. It builds the more restrictive reading and names the issue in a comment in the code. A later revision step applies the open issues to the specification. The changelog names the issue behind each change.

Source: `docs/spec/CHANGELOG.md`

```text
- 6.2 and 7.2: the send of EV-11 stops DL-08, not EV-10. (f03-review-deadlines-action-notice)
- 7.2: DL-19 counts from receipt only; the fallback to the send day is removed. (f03-review-deadlines-review-receipt)
- 7.2: readings for DL-20, DL-21, DL-23 and the evaluator list receipt. (f03-review-deadlines-review-events)
- 7.2: the settlement event date of DL-07b. (f03-review-deadlines-settlement-event)
- 7.2: the evidence that rules out shopping for DL-03. (f03-review-deadlines-shopping-evidence)
```

Each line is a change of meaning, not of a number. For example, DL-19 now counts only from the receipt of the notice. No parameter could express that change.

### 7. The specification goes back to the gist

The specification in `docs/spec/` is the source. A public gist holds a copy. The file `docs/spec/gist-sync.json` records the SHA-256 of the specification at the last copy. A check with no network compares that record with the file. After a revision, the check fails until the operator copies the file.

Source: `scripts/spec_sync.py`

```python
def cmd_check() -> int:
    record = read_record()
    if not record or not SPEC.exists():
        print("no record or no specification file")
        return 1
    digest = sha256(SPEC.read_bytes())
    if record.get("spec_sha256") != digest:
        print(
            "the specification changed after the last copy to or from the gist.\n"
            "The operator must run: python3 scripts/spec_sync.py push"
        )
        return 1
    print(f"ok: the record of {record.get('synced_on')} ({record.get('direction')}) matches the specification")
    return 0
```

Only the operator runs `python3 scripts/spec_sync.py push`. It needs a GitHub login. It refuses when the gist changed after the last recorded copy.

## What the proof of concept does not do

The loader of `src/los/params.py` writes each CSV row with the user `reference-load` as the approver. A row in a CSV file therefore does not go through the two-user approval of IC-7; the review of the pull request is the only control on it. The loader also keeps a version that exists: if you edit the value of a row and keep its `effective_from`, a database that has the row already does not change. The annual tables have no effective dates and no two-user change path, and the parameter `chartered_territory` comes from a file and cannot be changed with `propose_change`. Not every number is a parameter yet: `BRIDGE_LOAN_MAX_TERM_MONTHS` in `src/los/rules/ar05_hpml.py` holds "twelve months or less" in code, so a change of it is a code change. No lawyer reviewed the parameter values or the readings; the **[P]** values are working choices of the project.

## Exercise

Open `tests/controls/test_ic_7.py`. Change `NEW_BASE` from `Decimal("250000000.00")` to `Decimal("150000000.00")`. Predict the result before you run `python3 scripts/dev.py test tests/controls/test_ic_7.py`.

Prediction: the first test fails at the line `assert after.outcome == "within_limit"`. A smaller lending limit base gives a smaller limit (15 percent of the base), so AR-15 still gives `over_limit`. The assertions on the versions still pass: the old determination keeps the old version, and the new determination uses the new one. The second test passes, because it checks only the dates and the log of the change. Undo the change after you check the result.
