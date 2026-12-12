# A deadline: DL-01, the Loan Estimate clock

This page follows one deadline from the specification to a row in the database. The deadline is DL-01: the creditor must deliver or mail the Loan Estimate within 3 business days of the application. After this page, you can find the event that starts the clock, the data row that defines the deadline, the calendar that counts the days, and the engine that writes the `deadline` row. You can also run acceptance test AT-01 and predict how a change to the calendar data moves the due date.

Open `docs/spec/regulation-driven-loan-origination-requirements.md` beside the code. The page names sections of Part II of that file with the sign §.

## The thread

1. **The requirement (Part I, 057; Part II §7.2, DL-01).** Part I says that the Loan Estimate is due "within 3 BD of application". The table of §7.2 makes this exact: trigger EV-03, due "3 BD-G", class M, source § 1026.19(e)(1)(iii)(A), marked **[V]** (checked against the regulation text). Three facts must be fixed before code can count: what starts the clock, which calendar counts the days, and what stops the clock.

2. **The start of the clock (§6.2, EV-02 and EV-03; requirement 056).** §6.2 says that EV-02 is the receipt of each of the six TRID elements, and EV-03 is "Sixth TRID element received (derived from EV-02)". The code does not let a user record EV-03. The function `record_trid_element` records EV-02 for one element. When six different elements are on file, it derives EV-03 with the time of the sixth receipt. It also sets the fact `trid_application_at` on the application, with the source `system_derived`, because §3.3 marks that attribute class D.

Source: `src/los/workflow/events.py`

```python
    if first_event(rt, application_id, TRID_APPLICATION_EVENT) is not None:
        return event
    on_file = set()
    sixth = None
    for receipt in events_of(rt, application_id, TRID_ELEMENT_EVENT):
        name = receipt.payload.get("element")
        if name in TRID_ELEMENTS:
            on_file.add(name)
        if len(on_file) == len(TRID_ELEMENTS):
            sixth = receipt
            break
    if sixth is None:
        return event
    rt.store.set(
        "application",
        application_id,
        "trid_application_at",
        sixth.occurred_at,
        source="system_derived",
        collected_by=by,
    )
```

   EV-03 is recorded once. A second receipt of the same element does not count twice. The derived event keeps the `occurred_at` of the sixth receipt, not the time at which the system learned of it. §3.10 says why: "deadlines run from `occurred_at`".

3. **The deadline as data (§7.2; architecture of the data files).** DL-01 is not code. It is one row in a CSV file. The row names the trigger (`EV-03`), the stop event (`EV-05`, "Loan Estimate delivered or mailed"), the condition, the method, the count and the calendar. A reviewer can compare the row with the table of §7.2 in a pull request.

Source: `data/reference/deadline_rules/c04-deadlines-engine.csv`

```csv
spec_id,title,trigger,stops_on,applies_when,method,days,calendar,obligation_class,cite,part_i
DL-01,Deliver or mail Loan Estimate,EV-03,EV-05,AR-04=covered,days_after,3,BD-G,M,§ 1026.19(e)(1)(iii)(A),057
DL-02,Earliest consummation after Loan Estimate,EV-05,,AR-04=covered,not_before,7,BD-P,M,§ 1026.19(e)(1)(iii)(B),057
DL-04,Revised Loan Estimate,EV-07,revised_le_received,AR-04=covered,function,,,M,§ 1026.19(e)(4),068
DL-04 receipt,Revised Loan Estimate received 4 BD-P before consummation,EV-07,,AR-04=covered,not_before,4,BD-P,M,§ 1026.19(e)(4)(ii),068
```

   Compare DL-01 with DL-02. DL-01 is a `days_after` row: a date by which an act must occur. DL-02 is a `not_before` row: the earliest date for a later act (consummation). The two rows use different calendars, because §7.2 names BD-G for DL-01 and BD-P for DL-02.

4. **The condition (§5, AR-04; §3.9, DT-1).** DL-01 applies only to a loan that TRID covers: `AR-04=covered`. The engine reads the current determination of AR-04 for the application and for each of its credit requests. If no determination exists, or the outcome is `indeterminate`, the row applies. This is the reading "Rule applies when no determination exists" that revision 1 added to §7.2. It is the more restrictive reading of the project, not a statement of the law.

Source: `src/los/deadlines/engine.py`

```python
def _condition_holds(rt: Runtime, application_id: str, condition: str) -> bool:
    left, _, expected = condition.partition("=")
    rule_id, _, key = left.partition(".")
    outcomes = [
        (effective_outcome(rt.conn, rule_id, s), current(rt.conn, rule_id, s)) for s in _subjects(rt, application_id)
    ]
    outcomes = [(o, d) for o, d in outcomes if d is not None]
    if not outcomes:
        return True  # no determination yet: the more restrictive reading (DT-1); see the issue file
    for outcome, determination in outcomes:
        if rule_id == "AR-05" and key in {"appraisal_required", "escrow_required"} and expected.lower() == "true":
            # A classification override is not evidence that the actual statutory duty ended.
            actual = determination.details
            if determination.outcome == "hpml" and key in actual:
                value = actual[key]
                if value is True or value is None or str(value).lower() == "unknown":
                    return True
        if outcome == "indeterminate":
            return True
        value = outcome if not key else determination.details.get(key)  # type: ignore[union-attr]
        if condition == "AR-05.appraisal_required=true":
            if outcome == "not_hpml":
                continue
            if value is None or str(value).lower() == "unknown":
                return True
        if value is not None and str(value).lower() == expected.lower():
            return True
    return False


def applies(rt: Runtime, application_id: str, rule: DeadlineRule) -> bool:
    """True when every `applies_when` condition holds. An `indeterminate` outcome counts as applies (DT-1)."""
    return all(_condition_holds(rt, application_id, c) for c in rule.applies_when)
```

5. **The calendar (§7.1, BD-G and CAL-1).** §7.1 defines BD-G as "a day the institution's offices are open to the public for substantially all business functions". The specification names an institution calendar, `office_calendar` (§1.1). The proof of concept uses this calendar: not Saturday, not Sunday, not an observed holiday, not an office closure. The holidays come from `data/reference/holidays.csv`. CAL-1 says "Counting starts the day after the trigger". `add_days` does that: it moves one day forward before it tests the first day.

Source: `src/los/calendars.py`

```python
def is_business_day(day: date, calendar: str, calendars: Calendars) -> bool:
    """True when `day` counts in `calendar` (`CD`, `BD-G` or `BD-P`)."""
    if calendar == CD:
        return True
    if calendar == BD_G:
        return day.weekday() < 5 and day not in calendars.observed_days and day not in calendars.office_closed
    if calendar == BD_P:
        # Regulation Z comment 2(a)(6)-2: a Saturday counts; an observed-holiday Friday counts.
        return day.weekday() != 6 and day not in calendars.holidays
    raise ValueError(f"unknown calendar: {calendar}")


@implements("CAL-1")
def add_days(start: date, count: int, calendar: str, calendars: Calendars) -> date:
    """Move forward `count` days of `calendar`. Counting starts the day after `start`."""
    if count < 0:
        raise ValueError("count must not be negative")
    day = start
    left = count
    while left > 0:
        day += timedelta(days=1)
        if is_business_day(day, calendar, calendars):
            left -= 1
    return day
```

   The module reads no clock and no database. The caller gives the dates. So a test can check a calendar with no database at all.

6. **The arithmetic (§7.2, method `days_after`).** The engine turns the row into a date. It takes the calendar day of the trigger event in the institution time zone (`event_day`), reads the count, and calls `add_days` with the calendar of the row. The count can also be the name of a parameter, so a policy value (**[P]**) never sits in code. DL-01 has the plain number 3.

Source: `src/los/deadlines/engine.py`

```python
def _arithmetic(rt: Runtime, rule: DeadlineRule, trigger: Event) -> Computed | None:
    if rule.method == "condition":
        return Computed(None, rule.title)
    start = event_day(trigger)
    count = _count(rt, rule, start)
    if rule.calendar == REG_B:
        direction = WAITING if rule.method == NOT_BEFORE else DEADLINE
        return Computed(reg_b_business_days(start, count, direction, rt.calendars))
    return Computed(add_days(start, count, rule.calendar, rt.calendars))
```

7. **The engine writes the row (§3.10, DEADLINE).** `sync` reads every rule row and every trigger event of the application. For DL-01 it finds EV-03 and writes one `deadline` row with the status `open`. When EV-05 follows, the same row becomes `met`, and `satisfied_by_event_id` points to EV-05. DL-01 is a dated notice: an EV-05 after the due date makes the row `missed`. A workflow handler calls `sync` after ordinary events. The score and flood registries create and project separate scoped occurrences without recursively running the handler. Repeating an unchanged evaluation creates no new duty. Other rules triggered by `determinations_changed` still update a row for each subject. DL-01 uses EV-03, not that trigger.

Source: `src/los/deadlines/engine.py`

```python
@implements("DL-01", "DL-02", "DL-05", "DL-07a", "DL-14b", "DL-R2")
def sync(rt: Runtime, application_id: str) -> None:
    """Bring deadline rows up to date and register new building-scoped flood occurrences.

    For each rule row and each trigger event: insert a row when the row applies and none exists (the date comes
    from the time of the trigger event, also for an old event); set an open row to `met` when a stop event
    follows (consummation ends a `not_before` row, see `stop_events`); set an open row to
    `not_applicable` when the row no longer applies; open it again when it applies again.

    The trigger `determinations_changed` is different. It says that the state of the application changed, not that
    a new duty started. Such a rule has one row for each subject. The latest event updates that row.
    """
    import los.deadlines.trid  # noqa: F401  (registers the TRID functions)
    from los.deadlines.escrow_statement import sync_escrow_statements
    from los.deadlines.flood_duties import OPENED as FLOOD_OPENED
    from los.deadlines.flood_duties import building_scopes, register_duties
    from los.deadlines.mla_disclosure_occurrence_private import sync_mla
    from los.deadlines.respa_counseling import sync_counseling
    from los.deadlines.respa_referral_projection import sync_referrals
    from los.deadlines.respa_x_projection import sync as sync_respa_x

    rules = _rules(rt)
    now = rt.clock.now().isoformat()
    file_lifecycle = lifecycle(rt, application_id)
    with transaction(rt.conn):
        register_duties(rt, application_id)
        sync_mla(rt, application_id, now)
        scoped_flood = bool(building_scopes(rt, application_id) or events_of(rt, application_id, FLOOD_OPENED))
        _retire_replaced_triggers(rt, application_id)
        for rule in rules:
            if rule.spec_id == "DL-40":
                sync_escrow_statements(rt, application_id, now)
                continue
            if rule.spec_id == "DL-41":
                continue
            if rule.spec_id == "DL-35":
                sync_counseling(rt, application_id, now)
                continue
            if rule.spec_id == "DL-39":
                sync_referrals(rt, application_id, now)
                continue
            if rule.spec_id in ("DL-36", "DL-37", "DL-38"):
                if rule.spec_id == "DL-36":
                    sync_respa_x(rt, application_id, now)
                continue
            if rule.spec_id in SCORE_RULES.values() or (scoped_flood and rule.spec_id in ("DL-26", "DL-27", "DL-28")):
                continue
            triggers = events_of(rt, application_id, rule.trigger)
            if rule.spec_id == "DL-07a":
                from los.workflow.closing import TOLERANCE_OCCURRENCE

                # Complete computations have request-scoped children. Unknown or
                # legacy computations retain the historical review occurrence.
                triggers = [
                    event
                    for event in triggers
                    if not (
                        isinstance(event.payload.get("tolerance_results"), dict)
                        and event.payload["tolerance_results"]
                        and all(result is not None for result in event.payload["tolerance_results"].values())
                    )
                ]
                closes = {event.event_id: event for event in events_of(rt, application_id, "EV-16")}
                for child in events_of(rt, application_id, TOLERANCE_OCCURRENCE):
                    close = closes.get(child.payload.get("consummation_event_id"))
                    request = child.payload.get("credit_request_id")
                    results = close.payload.get("tolerance_results") if close else None
                    result = results.get(request) if isinstance(results, dict) else None
                    if (
                        close is not None
                        and close.event_id < child.event_id
                        and close.occurred_at == child.occurred_at
                        and isinstance(request, str)
                        and child.payload.get("subject_id") == request
                        and rt.conn.execute(
                            "SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?",
                            (request, application_id),
                        ).fetchone()
                        and isinstance(result, dict)
                        and result.get("refund") == child.payload.get("refund")
                    ):
                        try:
                            if Decimal(str(result["refund"])) > 0:
                                triggers.append(child)
                        except (InvalidOperation, ValueError, TypeError):
                            pass
            if rule.spec_id == "DL-19":
                # Original sends also record a named receipt. Only copies add a distinct clock here.
                triggers.extend(
                    event
                    for event in events_of(rt, application_id, "notice_received:N-01")
                    if (comm := _receipt_communication(rt, application_id, event)) is not None and comm["is_copy"]
                )
            if rule.trigger != STATE_TRIGGER:
                for trigger in triggers:
                    _sync_one(rt, application_id, rule, trigger, now, file_lifecycle=file_lifecycle)
                continue
            by_subject: dict[str, list[Event]] = {}
            for trigger in triggers:
                by_subject.setdefault(_subject_of(application_id, trigger), []).append(trigger)
            for found in by_subject.values():
                _sync_one(rt, application_id, rule, found[-1], now, first=found[0], file_lifecycle=file_lifecycle)
        _sync_score_duties(rt, application_id, rules, now, file_lifecycle)
        if scoped_flood:
            _sync_flood_duties(rt, application_id, now)
```

8. **The acceptance test (§11, AT-01).** AT-01 says: Given a "Consumer rural home loan; five TRID elements on file", When "The sixth is received Mon 2027-03-01", Then "DL-01 due Thu 2027-03-04". The test records five elements on Friday 2027-02-26. Then it records the property address on Monday 2027-03-01 through the fact service. That service records the sixth EV-02, and EV-03 follows. CAL-1 counts Tuesday (1), Wednesday (2), Thursday (3).

Source: `tests/acceptance/test_at_01.py`

```python
    # The sixth element derives EV-03 on Monday 2027-03-01.
    trid_application = first_event(seeded_rt, APPLICATION, "EV-03")
    assert trid_application is not None
    assert trid_application.occurred_at.astimezone(ZONE).date() == date(2027, 3, 1)
    assert trid_application.payload["last_element"] == "property_address"
    derived = seeded_rt.store.get("application", APPLICATION, "trid_application_at")
    assert derived is not None
    assert derived.value == trid_application.occurred_at

    # The Then: DL-01 is due on Thursday 2027-03-04.
    rows = _dl01_rows(seeded_rt)
    assert len(rows) == 1
    row = rows[0]
    assert row.trigger_event_id == trid_application.event_id
    assert row.due_at == date(2027, 3, 4)
    assert row.due_at.weekday() == 3  # Thursday
    assert row.status == "open"
```

   The test also asserts the link from the row to its trigger (`trigger_event_id`). A reader of the file can go from the due date back to the event and from the event to the facts. Run it with `python3 scripts/dev.py test tests/acceptance/test_at_01.py`.

## What the proof of concept does not do

The product produces modeled Loan Estimate content, not the official form layout. The send path checks supported content and records the event; the deadline engine uses that event to track timing. Missing evidence and conditional content can still limit the result. The office calendar is a fixed data file with holidays for 2026 to 2028 only, so a date outside those years counts no holiday. A daily job marks an open row `missed` after its due date; the status does not change at the moment the date passes.

## Exercise

Add one line to `data/reference/holidays.csv`: `2027-03-03,Test holiday,2027-03-03`. This makes Wednesday 2027-03-03 an observed holiday, so it is not a BD-G day.

Predict the result before you run `python3 scripts/dev.py test tests/acceptance/test_at_01.py`. The count is now Tuesday (1), Thursday (2), Friday (3). DL-01 moves to Friday 2027-03-05. The test `test_sixth_element_on_monday_gives_dl01_due_thursday` fails at `assert row.due_at == date(2027, 3, 4)`. The test `test_five_elements_start_no_clock` still passes, because no EV-03 exists in it.

Then remove the line. As a second prediction, change the calendar of the DL-01 row from `BD-G` to `BD-P` and run the test again. It passes: no Saturday and no holiday is in the window from Tuesday to Thursday. The two calendars give different dates only when a Saturday or an observed holiday falls in the window. Restore the row when you are done.
