# Architecture of the proof of concept

This file is binding for every step of plan `los-poc`. A step that must differ from it stops as blocked and says why.
"The specification" is `docs/spec/regulation-driven-loan-origination-requirements.md`. "§" means a section of Part II of the specification.

## 1. Purpose and the two readers

The product shows how a specification that comes from regulations becomes working loan origination code. It has two readers:

- A person who studies it. Code is teaching material. Prefer plain code to clever code. Each module starts with a docstring that says which part of the specification it carries out and why it is built this way.
- A team that extends it into a real system. Keep the layers separate, so that a team can replace one layer (the database, the screens) and keep the others.

It is a proof of concept. It has no login security, no encryption of data at rest, no real document storage and no interfaces to other systems. `docs/extending.md` (a late step) lists these gaps.

## 2. Decisions

| Topic | Decision | Reason |
| --- | --- | --- |
| Language | Python 3.12 or later. Type hints on every public function. | Owner preference. Readable. |
| Packaging | `uv`, `pyproject.toml`, `uv.lock`, `src/` layout, build backend `uv_build`. | Current practice. One lock file. |
| Dependencies | Only those in `pyproject.toml` now: FastAPI, Jinja2, uvicorn, python-multipart, markdown-it-py; pytest, ruff, httpx for tests. | A step can not install a package. A new dependency is an operator action. |
| Database | SQLite through the standard `sqlite3` module. SQL is in `.sql` files and in small repository functions. No ORM. | The SQL is part of the lesson. A team can move the SQL to another database. |
| Data files | CSV files in `data/reference/` (codes, parameters, catalogs) and `data/seed/<scenario>/<entity>.csv` (demonstration data: one folder for each scenario, one wide file for each entity; a column is a parent key or an attribute, and the loader turns each attribute cell into a fact). The database is built from them and is never tracked. | Reviewable in a pull request. Repeatable. |
| User interface | Pages rendered on the server: FastAPI, Jinja2 templates, HTML forms, one hand-written CSS file. No JavaScript framework, no build step, no Electron. | An LOS screen is a form and a table. The path from specification to screen stays short and visible. |
| Programming interface | Each thing that a client can do is one registered operation. A JSON API over HTTP gives one route to each operation. The screens call the same operations and nothing else. | The product runs with no screens ("headless"). A screen can not do a thing that an API client can not do, and a script proves it (section 13). |
| Money and rates | `decimal.Decimal` only. Never `float`. | §0.3. |
| Time | All code gets the time from `los.clock`. Tests and demonstrations set the clock. | The acceptance tests of §11 use dates in 2027. |
| Tests | pytest. Each test names the specification IDs it proves with `pytest.mark.spec(...)`. | `scripts/trace.py` checks coverage. |

## 3. Layers and folders

A layer may import only from layers above it in this table.

| Layer | Folder or module | Content |
| --- | --- | --- |
| 1. Foundation | `src/los/types.py`, `spec.py`, `clock.py`, `errors.py` | Value types of §0.3, the `implements` marker, the clock, the error classes. |
| 2. Catalog | `src/los/catalog.py`, `data/reference/*.csv` | Entities, attributes, code sets, parameters: the specification as data. |
| 3. Storage | `src/los/db/` | Connection, schema files, generated views, the CSV loader. |
| 4. Facts | `src/los/facts.py`, `params.py`, `runtime.py` | The fact pattern of §0.4. Effective-dated parameters of §1. The `Runtime` object that carries the connection, the catalog, the clock, the fact store, the parameters and the calendars. |
| 5. Rules | `src/los/rules/`, `calc/`, `calendars.py`, `deadlines/` | Pure functions: applicability rules (§5), calculations, calendars and deadlines (§7). |
| 6. Process | `src/los/workflow/`, `notices/`, `retention.py`, `controls.py`, `monitoring.py`, `reports/` | Events and states (§6), gates (§7.3), notices (§8), retention (§9), controls (§10), regulatory reports. |
| 7. Services | `src/los/services/` | One function for each user action that joins several process modules (take an application, record facts and run the rules, price, review). A service opens one transaction. A process function that is already one user action (decide, close, fund, book) is called directly. |
| 8. Operations | `src/los/operations/` | Each query and each command that a client can do, as a registered function with JSON-ready input and output. The one way in for the API and the screens. An operation holds no rule. |
| 9. Interfaces | `src/los/api/`, `src/los/web/`, `src/los/commands/`, `src/los/cli.py` | The HTTP API, the screens and the commands. The API and the screens import from the product only `los.operations`. The commands are operator tools (`los init-db`, `los load`, `los daily`); they can call services. |

Tests mirror the folders: `tests/<layer folder>/test_<module>.py`. End-to-end tests of §11 are in `tests/acceptance/`. Control tests of §10 are in `tests/controls/`. Tests that call the API with no screen are in `tests/api/`; each one names its operations with `pytest.mark.operation(...)`.

## 4. Traceability markers

- Code: `from los.spec import implements`, then `@implements("AR-05", "128", "129")` on the function or class. IDs are rule-like IDs (AR, DL, DL-R, G, N, N-R, IC, F, MI, DT, CD, WF, CAL, RR) and requirement IDs (three digits).
- Data: a CSV file in `data/reference/` with a column `spec_id`. A row implements the IDs in that cell. Use this for a deadline, a notice or an attribute that is a data row.
- Tests: `pytestmark = pytest.mark.spec("AR-05")` for a file, or `@pytest.mark.spec("AT-08")` for one test.
- Not built: a row `id,reason` in `docs/spec/deferred.csv`. Only the steps that name this file may add a row.
- Check: `python3 scripts/trace.py require AR-05` (one or more IDs), `coverage --strict`, `reqs --strict`.

## 5. Value types (§0.3) and their text form

`src/los/types.py` holds the types and two functions, `encode(value, type_name) -> str` and `decode(text, type_name)`. The text form is what the fact table and the CSV files hold.

| Type | Python | Text form | Rule |
| --- | --- | --- | --- |
| `Id` | `str` | as it is | New IDs come from `new_id()`: 32 hexadecimal characters with no meaning. Seed data may use short readable IDs. |
| `Code` | `str` | the code | Must be in its code set. |
| `Money` | `Decimal` | `1234.50` | Exactly 2 places. Reject more places; do not round silently. |
| `Rate` | `Decimal` | `8.050` | Percent. At least 3 places. Keep all digits given. |
| `Ratio` | `Decimal` | `0.8000` | At least 4 places. Keep all digits given. |
| `Int`, `Year` | `int` | `12` | |
| `Decimal` | `Decimal` | `160.5` | |
| `Date` | `datetime.date` | `2027-03-01` | |
| `Timestamp` | `datetime.datetime` with offset | `2027-03-01T09:30:00-06:00` | A value with no offset is an error. |
| `Tri` | `str` | `Y`, `N`, `Unknown` | `Unknown` is a value. It is never changed to `N`. An absent fact is "not collected". |
| `Bool` | `bool` | `true`, `false` | |
| `Text` | `str` | as it is | |
| `Record`, lists of records | `dict`, `list` | JSON with sorted keys | Only where §3 says `Record` and no child entity exists in section 6 below. |

## 6. Entities

Each entity is one table with a text primary key `id`, its parent keys and `created_at`, `created_by`. All other attributes are facts (section 7). `data/reference/entities.csv` lists them; step `a01-catalog` writes it from this table and §3.

| Entity | Parent keys (columns) | §  |
| --- | --- | --- |
| `party` | none | 3.1 |
| `address` | `party_id` | 3.1 |
| `party_relationship` | `from_party_id`, `to_party_id` | 3.2 |
| `application` | none | 3.3 |
| `application_party` | `application_id`, `party_id` | 3.3 |
| `credit_request` | `application_id` | 3.4 |
| `purpose_allocation` | `credit_request_id` | 3.4 |
| `collateral` | none | 3.5 |
| `structure` | `collateral_id` | 3.5 |
| `collateral_link` | `credit_request_id`, `collateral_id` | 3.5 |
| `prior_lien` | `collateral_link_id` | 3.5 |
| `valuation` | `collateral_id` | 3.5 |
| `financial_statement` | `party_id` | 3.6 |
| `income_line` | `financial_statement_id` | 3.6 |
| `repayment_source` | `credit_request_id` | 3.6 |
| `credit_report` | `party_id` | 3.6 |
| `credit_score` | `credit_report_id` | 3.6 |
| `pricing_terms` | `credit_request_id` | 3.7 |
| `fee` | `credit_request_id` | 3.7 |
| `stock_purchase` | `credit_request_id` | 3.7 |
| `monitoring_information` | `application_id`, `party_id` | 3.8 (restricted) |
| `flood_determination` | `collateral_id` | 3.12 |
| `insurance_policy` | `collateral_id` | 3.12 |
| `credit_decision` | `application_id` | 3.11 |
| `loan` | `credit_request_id` | 3.13 |
| `disbursement` | `loan_id` | 3.13 |
| `document` | none | 3.10 |

These tables are records, not fact-pattern entities. Their rows are written once and never changed, except the columns named: `event`, `determination` (`superseded_at`), `determination_override`, `deadline` (`status`, `satisfied_by_event_id`), `communication`, `task` (`status`), `origination_snapshot`, `access_log`, `parameter` (section 8), `app_user`, `delegation`.

In a rule context, `ctx.parent("credit_request", id, "application")` and `ctx.children("application", id, "credit_request")` follow the parent keys of this table. The name of a parent is the key column without `_id`. For `application_party`, `collateral_link` and `monitoring_information`, each key is a parent: `ctx.parent("collateral_link", id, "collateral")`. A `party_relationship` has the parents `from_party` and `to_party`; `ctx.children("party", id, "party_relationship")` returns the rows in which the party is on one of the two sides.

§3 gives some child records as a description and not as attribute names. These names are fixed:

| Entity | Attributes (type) |
| --- | --- |
| `address` | `address_type` (Code: `residence`, `mailing`, `headquarters`, `operations`), `line1`, `line2`, `city` (Text), `state` (Text, postal abbreviation), `postal_code` (Text), `county_fips` (Text) |
| `structure` | `structure_kind` (Code: `building`, `mobile_home_permanent_foundation`, `other`), `residential_use` (Tri), `detached_from_primary_residence` (Tri), `insurable_value` (Money) |
| `prior_lien` | `holder` (Text), `balance` (Money), `balance_as_of` (Date) |
| `income_line` | `source_category` (Text), `amount` (Money), `agricultural` (Bool), `recurring` (Bool), `ownership_share_pct` (Ratio), `public_assistance_income` (Bool) |
| `repayment_source` | `rank` (Int), `description` (Text), `depends_on_collateral_sale`, `depends_on_refinancing`, `depends_on_real_estate_rental`, `depends_on_future_income_of_property` (Tri) |
| `credit_score` | `score` (Int), `model_name`, `model_version` (Text), `score_date` (Date), `range_low`, `range_high` (Int), `key_factors` (Record) |

A `county_fips` value is always the 5-digit code (2 digits of the state, 3 of the county), on an address, on a collateral and in `territory.csv`.

Code sets that §3 names without their values are fixed here (the states of `AppStatus` are in section 11): `party.formation_jurisdiction` is `us_federal`, `us_state`, `tribal`, `foreign`. `valuation.appraisal_exemption_basis` is `business_loan_not_real_estate_dependent`, `abundance_of_caution`, `lien_not_required_other_reasons`, `subsequent_transaction`, `us_agency_guaranteed`.

## 7. The fact pattern (§0.4, F-1 to F-4)

One table holds every collected or derived value.

```text
fact(fact_id INTEGER PRIMARY KEY, entity, entity_id, attribute, value,
     as_of_date, source, collected_at, collected_by, verification_status, supporting_document_id,
     superseded_at, changed_by, change_reason)
```

- `source` is one of `applicant_stated`, `document`, `third_party`, `system_derived`, `staff_observed`, `seed`.
- One current row for each (`entity`, `entity_id`, `attribute`): the row with `superseded_at IS NULL`. A unique partial index enforces it.
- A change inserts a new row and sets `superseded_at`, `changed_by`, `change_reason` on the old row in the same transaction. A trigger refuses `DELETE` and refuses a change of any other column (F-2).
- For each entity a generated view `<entity>_current` shows the current facts as columns. Reports and people read the views. Step `a04-db` generates the views from the catalog.
- `src/los/facts.py` has class `FactStore`:

```python
store = FactStore(conn, catalog, clock)
fact = store.set("party", "P1", "legal_name", "Ada Farm LLC", source="document", collected_by="u-officer",
                 as_of_date=None, verification_status="documented", supporting_document_id=None, change_reason=None)
store.get("party", "P1", "legal_name")      # -> Fact or None (the current version)
store.current("party", "P1")                # -> {attribute: Fact}
store.history("party", "P1", "legal_name")  # -> [Fact, ...] oldest first
```

- `set` checks the attribute against the catalog (it exists, the type decodes, a code is in its code set). A derived attribute (class D) can be set only with `source="system_derived"` (F-3).
- `set` returns the new `Fact`. When the value is equal to the current value, nothing is written.
- After a change, `FactStore` calls each function in `store.listeners` with the old and the new fact. The rule engine registers a listener for re-evaluation (F-4). `FactStore` itself knows nothing about rules.

## 8. Catalog files in `data/reference/`

Every file is UTF-8 CSV with a header line. Step `a01-catalog` writes the first three from the specification. Other steps add the rest. Column names are fixed here so that parallel steps agree.

| File | Columns | Written by |
| --- | --- | --- |
| `entities.csv` | `entity,parents,spec_section,restricted,description` | a01-catalog |
| `attributes.csv` | `entity,attribute,type,code_set,obligation_class,spec_id,spec_section,label,help` | a01-catalog |
| `code_sets.csv` | `code_set,code,label,external_scheme,external_code,sort_order,spec_section` | a01-catalog |
| `parameters/base.csv` | `parameter,scope,value,type,unit,effective_from,effective_to,mark,source,decision` | a03-institution |
| `parameters/<step-id>.csv` | the same columns: parameters that one later step adds | that step |
| `attributes.d/<step-id>.csv` | the columns of `attributes.csv`: attributes that one later step adds | that step |
| `catalog_differences.csv` | `spec_name,where_it_went,reason`: names of §3 that are, on purpose, not attributes | a01-catalog |
| `code_sets.d/<step-id>.csv` | the columns of `code_sets.csv`: code sets that one later step adds | that step |
| `holidays.csv` | `date,name,observed_date` (the federal legal holidays, 2026 to 2028; `BD-P` uses `date`, `BD-G` uses `observed_date`) | a03-institution |
| `office_closed.csv` | `date,reason` (week days on which the office is closed; holidays are added by code) | a03-institution |
| `territory.csv` | `state_fips,county_fips,county_name` (`county_fips` is the 5-digit code) | a03-institution |
| `annual_tables.csv` | `table_name,year,key,value,source` (conforming limit, HPML appraisal exemption, NFIP limits) | a03-institution |
| `apor.csv` | `table_date,rate_type,term_years,apor` (a small sample table for demonstrations) | a03-institution |
| `event_types.csv` | `spec_id,event_type,definition` | c02-events |
| `deadline_rules/<step-id>.csv` | `spec_id,title,trigger,stops_on,applies_when,method,days,calendar,obligation_class,cite,part_i` | c04-deadlines-engine, c05-deadlines-notice-clocks, c06-deadlines-conditions |
| `notices.csv` | `spec_id,title,template,cite,event_on_send,event_on_receipt,retention_class` | c09-notices-core, c10-notices-rest |
| `retention_rules.csv` | `spec_id,record_type,period_value,period_unit,runs_from,mark,cite` | c15-retention |
| `delegations.csv` | `role,max_exposure,max_risk_rating,may_approve_exceptions` | c08-decision |

`attributes.csv` rules: `spec_id` holds the requirement IDs of the **Req** column of §3, with spaces between them (`003 004`). `obligation_class` is `M`, `E`, `D` or `O`. `type` is a type name of section 5. An attribute that §3 gives as a list of records and that has a child entity in section 6 is not an attribute of the parent; its columns are attributes of the child.

Parameter rules: the loader reads every CSV file in `data/reference/parameters/`. `scope` is `institution` or `regulatory`. `mark` is `V`, `U` or `P` as in §0.1. `decision` is the ID of the institution decision (for example `OI-03a`) or empty. A parameter value is never typed in code. Code reads it with `ctx.param(name)` or `Params.get(name, as_of)`. The parameter names are fixed in the appendix of this file. A value of `annual_tables.csv` is read as a parameter with the name `<table_name>.<year>.<key>`, for example `conforming_limit.2027.baseline_1_unit`. The tables and their keys are fixed: `conforming_limit` (`baseline_1_unit`), `hpml_appraisal_exemption` (`amount`), `nfip_limit` (`residential_1_4_building`, `other_residential_building`, `non_residential_building`). The parameter `chartered_territory` has the type `Set`: its value is the frozen set of the 5-digit county codes of `territory.csv`.

Shared files and parallel steps: two steps that run at the same time must not change the same file. A step that needs an attribute that §3 does not have adds it in its own file `data/reference/attributes.d/<step-id>.csv` and writes a specification issue of kind `gap` (section 15). A step that needs a new parameter adds it in its own file `data/reference/parameters/<step-id>.csv`. The catalog loader reads `attributes.csv` and then every file in `attributes.d/`, and `code_sets.csv` and then every file in `code_sets.d/`. `python3 scripts/check_rule_reads.py` fails when a rule reads an attribute or a parameter that is in no catalog file.

## 9. Rules (§5)

- The contract is `plans/los-poc/reference/rules_base.py`. Step `a09-rules-base` copies it to `src/los/rules/base.py`. Do not change its public names.
- One rule is one module `src/los/rules/arNN_<name>.py` and one test file `tests/rules/test_arNN.py`. The worked example is `plans/los-poc/reference/ar03_reg_z_coverage.py` with `test_ar03.py`.
- A rule module has: a docstring with the rule text in short form, the outcome constants, a tuple `OUTCOMES`, and one function with `@rule(...)` and `@implements(...)`.
- A rule reads data only through its `RuleContext`. It never imports `sqlite3`, `los.db`, `los.facts` or `los.clock`. "Today" is `ctx.as_of`.
- A rule never holds a threshold. It reads `ctx.param("name")`.
- The rules need facts that §3 does not name (for example: is the loan a reverse mortgage). They are fixed in `plans/los-poc/reference/rule_attributes.csv` and `rule_code_sets.csv`. Step `a09-rules-base` copies the two files to `data/reference/attributes.d/a09-rules-base.csv` and `data/reference/code_sets.d/a09-rules-base.csv`. A rule uses these names. It adds a name of its own only when none of them fits.
- A `Bool` flag that claims an exemption or a special product (`reverse_mortgage`, `qualified_mortgage`, `temporary_financing` and the like) counts as false when it is absent: read it with `default=False`. This is the more restrictive reading, because no exemption applies. Every other fact is read without a default, so that an absent or `Unknown` fact gives `indeterminate`.
- To go from a credit request to its collateral: `for link_id in ctx.children("credit_request", cr_id, "collateral_link")`, then `ctx.parent("collateral_link", link_id, "collateral")`. To read the result of a rule on another subject: `ctx.outcome("AR-02", collateral_id)`; its `details` hold the flags.
- The principal applicant of an application is the party of `notice_recipient_party_id`. When that fact is absent, it is the party of the first `application_party` row (in ID order) with the role `applicant` or `borrower`. AR-10, AR-11 and AR-12 classify the principal applicant.
- A borrower row is an `application_party` row with a role in `applicant`, `co_applicant`, `borrower`, `co_borrower`.
- The loan amount of a credit request is the first of `note_amount`, `commitment_amount`, `approved_amount`, `requested_amount` that has a fact. The loan transaction date is `expected_closing_date`, else `ctx.as_of`.
- A rule that produces several flags (AR-02, AR-14) returns one summary outcome and puts the flags in `Result.details`. Keys of `details` are fixed in the step file of the rule, because gates and screens read them.
- `Result.rationale` is plain English for the file. `Result.cites` names the paragraphs.
- Tests build the context with `RuleContext.for_test(...)`. Each row of a decision table in the specification gets a test. Each boundary value gets a test on both sides.
- The engine (`src/los/rules/engine.py`, step `c07-rule-engine`) runs the rules in dependency order for an application, stores a `determination` row for each result with the facts, parameters and outcomes read, and runs the affected rules again when a fact changes.

Subjects of the rules:

| Rule | Subject | Depends on |
| --- | --- | --- |
| AR-01 Primary purpose | credit_request | |
| AR-02 Dwelling flags | collateral | |
| AR-03 Regulation Z coverage | credit_request | AR-01 |
| AR-04 TRID | credit_request | AR-03 |
| AR-05 HPML | credit_request | AR-03, AR-02 |
| AR-06 Regulation B notice regime | application | AR-01 |
| AR-07 Appraisal copies and monitoring information | credit_request | AR-01, AR-02 |
| AR-08 HMDA | credit_request | AR-01, AR-02 |
| AR-09 FCA effective interest rate disclosure | credit_request | AR-03 |
| AR-10 Eligibility class | application | AR-01 |
| AR-11 Scope of financing | application | AR-10 |
| AR-12 Territory | application | |
| AR-13 Collateral evaluation type | collateral_link | AR-01, AR-05 |
| AR-14 YBS | credit_request | AR-10 |
| AR-15 Lending limit | application | |
| AR-16 Flood | collateral_link | AR-01, AR-02 |
| AR-17 FCRA adverse action | application | |
| AR-18 Risk-based pricing | credit_request | AR-01 |
| AR-19 HVCRE | credit_request | AR-01 |

## 10. Calendars and deadlines (§7)

- `src/los/calendars.py`: `add_days(start, n, calendar)`, `is_business_day(day, calendar)` for `CD`, `BD-G`, `BD-P`; counting starts the day after the trigger (CAL-1); `presumed_receipt(sent)` (CAL-2); `stricter(...)` for CAL-3. Holidays come from `holidays.csv`, office closures from `office_closed.csv`.
- A deadline rule is a row in a file of `data/reference/deadline_rules/` plus, where a row can not say it, a small function in `src/los/deadlines/` with the decorator `@deadline("DL-04")`.
  - `trigger`: the event type that starts the clock (`EV-03`). `stops_on`: the event type that meets the deadline (`EV-05`), or empty.
  - `applies_when`: empty, or conditions with spaces between them. `AR-04=covered` means: a current determination of AR-04 for the application or one of its credit requests has that effective outcome. `AR-05.escrow_required=true` reads a key of `details`. All conditions must hold.
  - `method`: `days_after` (a day count from the trigger), `not_before` (the earliest date for a later act, for example consummation), `condition` (must be true before an act; a gate checks it; no date), `function` (the decorated function computes the date and the state).
  - `days` and `calendar`: a number, or the name of a parameter (`prompt_decision_notice_days`); `CD`, `BD-G`, `BD-P` or `REG-B` (CAL-3: the stricter of the two business-day counts).
- The deadline engine is `sync(rt, application_id)`. It is idempotent. For each rule row and each trigger event of the application: when the row applies and no `deadline` row exists, it inserts one, computed from the time of the trigger event (also when the event is old); when a stop event exists, it sets `met`; when the row no longer applies, it sets an open row to `not_applicable`. The engine runs after every event. A daily job marks `missed`.
- Class O warnings (DL-R1) are separate rows with `class = O`. They are never shown as the legal deadline.

## 11. Workflow, gates, notices

- Events are append-only rows with `occurred_at` and `recorded_at` (§3.10). `record_event(rt, application_id, event_type, ...)` in `src/los/workflow/events.py` writes the row and then calls each function that carries `@on_event("EV-03")` or `@on_event("*")`. Event types without a number in §6.2 have plain names (`state_changed`, `determinations_changed`, `notice_sent`).
- Application states are the code set `AppStatus`: `inquiry`, `received`, `incomplete`, `closed_incomplete`, `complete`, `underwriting`, `approved`, `counter_offered`, `denied`, `approved_not_accepted`, `closing_prep`, `consummated`, `funded`, `booked`, `under_review`, `withdrawn`. No code sets an application status directly: a transition is a function in `src/los/workflow/states.py` that checks the state diagram of §6.1, writes the event and then the status (WF-1).
- A gate is a function with the decorator `@gate("G-03")` in `src/los/workflow/gates/`: `(rt, application_id, **context) -> GateResult(passed, blockers)`. Each blocker has a code, a plain text and the specification ID behind it. Screens show the blockers. A gate never raises for a business reason. An `indeterminate` determination that a gate reads is a blocker (DT-1).
- A notice is a Jinja2 text template in `src/los/notices/templates/<ID>.txt.j2` plus a row in `notices.csv`. `render(notice_id, data)` returns the text and the data snapshot. The rendered text is stored as a `communication` row and is never changed. Each template has a test that looks for every content item that §8 requires.
- Plug-in by decorator: the rule registry (`@rule`), the event handlers (`@on_event`), the deadline functions (`@deadline`), the gates (`@gate`) and the start-up hooks (`@on_startup`) fill a registry when their module is imported. `open_runtime` in `src/los/runtime.py` imports every module of the package `los` except `los.web`, `los.api` and `los.commands`, so a new module is found without an edit to a shared file. The operations of section 13 register in the same way (`@operation`).

## 12. Users, roles and the demonstration sign-in

There is no real authentication. `data/seed/00-institution/users.csv` lists demonstration users. The sign-in page lets a person choose one. The user ID is in a signed cookie. An API client names the acting user in the request header `X-LOS-User`. The cookie and the header are claims, not proof: a real system replaces the two. Each operation and each service function takes the acting user. Roles: `loan_officer`, `underwriter`, `approver`, `closer`, `funding_authorizer`, `funding_releaser`, `compliance`, `administrator`. The controls of §10 (IC-2) and the restricted store (MI-2) depend on the acting user, so tests pass users explicitly.

## 13. Operations, the API and the screens

The product runs with no screens ("headless"). A client that speaks HTTP and JSON can do each thing that a person can do in the browser. Three rules make that true by construction, and `python3 scripts/check_api_parity.py` proves them from the source text:

1. Each thing that a client can do is one **operation**: a function in `src/los/operations/` with the decorator `@operation`.
2. The API (`src/los/api/`) gives one HTTP route to each operation. It holds no logic.
3. The screens (`src/los/web/`) reach the product only through operations. A module in `src/los/web/` imports from the package `los` only `los.operations`, `los.api` and `los.web`, and it does not import `sqlite3`. A module in `src/los/api/` imports only `los.operations` and `los.api`.

A screen step that needs data or an act that no operation gives does not go around rule 3. It adds the operation in its own file `src/los/operations/extra_<dNN>.py` with an API test in `tests/api/test_extra_<dNN>.py`, and names it in its record.

### 13.1 Operations (`src/los/operations/`)

`src/los/operations/registry.py` is the frame (step `h01-api-core`). Its public names are also exported by `los.operations`:

- `operation(name, method, path, *, summary, roles=(), public=False, body=None)`: the decorator. Write the name, the method, the path and each keyword value as plain text in the source: the check script reads the source and does not run it.
  - `name`: `area.verb`, for example `applications.create`. The area is the name of the module: `src/los/operations/applications.py`.
  - `method`: `GET` for a query, `POST` for a command. A query changes no business data. (A read of the restricted store writes its access log; that is not business data.)
  - `path`: the path below `/api/v1`, with `{name}` for a path parameter: `/applications/{application_id}`.
  - `roles`: the roles that can call the operation. Empty means each user.
  - `public=True`: no user is necessary (the health check, the list of demonstration users).
  - `body`: for a command, a dict from each field to its type as text. The types are the value types of section 5 and `Text`, `Object` (a JSON object, given to the handler as it is) and `List`. A `?` at the end makes the field optional: `{"channel": "Code", "received_at": "DateTime?"}`.
- A handler is `def handler(call: Call) -> value`. `Call` has `rt` (the runtime), `user` (a dict with `user_id`, `display_name` and `roles`; `None` for a public operation with no user), `path`, `query` (dicts of text) and `body` (a dict of decoded values). The result is data that `to_json` can turn into JSON.
- `call_operation(session, user_id, name, *, path=None, query=None, body=None) -> Outcome` is the one way in. In this order: find the operation; load the user; check the roles; check and decode the body; run the handler; turn the result into JSON-ready data. `Outcome` has `status` (an HTTP status number), `data`, and `ok` (true for 200). `call_operation` does not raise for a business reason.
- `open_session(db_path=None, reference_dir=None)` is a context manager. It opens the runtime (with the demonstration clock, when the table `app_setting` holds the key `demo_now`) and closes it.
- `all_operations()` gives the registry, sorted by name. `to_json(value)`: a `Decimal` becomes text, a date or a time becomes ISO text, a dataclass becomes a dict, a set becomes a sorted list.
- `parse_body(text)` reads a JSON object. A number with a fraction (`1250.5`) is refused at each depth: money, rates and ratios travel as text (`"1250.50"`), never as a binary float. An `Int` can be a JSON integer. A `Bool` is JSON `true` or `false`. A `Tri` is the text `Y`, `N` or `Unknown`.

Results and errors:

| Case | Status | `error.code` | More fields of `error` |
| --- | --- | --- | --- |
| Success | 200 | (no `error`; the body is the result) | |
| The body is not a JSON object, has a field that the operation does not name, lacks a required field, or holds a number with a fraction | 400 | `bad_request` | `fields`: field to message |
| No user, or a user that does not exist | 401 | `no_user` | |
| The user lacks the role | 403 | `role` | |
| A `ControlError` (authority, separation of duties) | 403 | `control` | `spec_ids` |
| The restricted store refuses (MI-2). The store writes its access log first. | 403 | `restricted` | |
| The operation or the thing does not exist (a handler raises `NotFound`) | 404 | `not_found` | |
| A `WorkflowError` (the state diagram does not allow the act) | 409 | `workflow` | |
| A gate blocks (a handler raises `GateBlocked(result)`) | 409 | `gate_blocked` | `blockers`: each with `code`, `text`, `spec_id` |
| A `FactError`, or a body value that does not decode to its type | 422 | `invalid_fact` | `fields`: attribute to message |

An error body is `{"error": {"code": ..., "message": ..., ...}}`. The mapping from the error classes of the product to this table is in `registry.py` and nowhere else. A program fault is not caught: it is a 500, and a test shows the trace.

Rules for an operation:

- It is thin: read the call, call one service function or one process function with `by=call.user["user_id"]`, return the result. It holds no rule and no threshold.
- A query uses the query function of the layer that owns the data (`deadlines_of`, `tasks_of`, `fact_history`). Where a screen needs a joined list that no layer gives (the work list), the operation module has a small SELECT function with the comment `# read model`.
- An operation on the restricted store does not test the role itself. It gives the roles of the user to `los.monitoring`, which refuses and writes the access log (MI-2, acceptance test AT-22). So an attempt through the API is logged like an attempt through a screen.
- One module for each area. A step adds modules; it does not edit the module of another step.
- Each operation has a test in `tests/api/` that calls it over HTTP on the API application, with no screen, and that carries `pytest.mark.operation("<name>")`. A command has a test of the success and a test of one refusal.

### 13.2 The API (`src/los/api/`)

- `src/los/api/app.py`: `api_router(db_path=None, reference_dir=None) -> APIRouter` makes one route for each operation: the method and `/api/v1` plus the path. `create_api_app(db_path=None, reference_dir=None) -> FastAPI` is the headless application: that router and nothing else. It does not import `los.web`.
- A request: the acting user in the header `X-LOS-User`; path parameters; the query string; for a command a JSON object as the body. The route gives them to `call_operation` and answers with `Outcome.status` and `Outcome.data` as JSON.
- `GET /api/v1/openapi.json` is the OpenAPI document that FastAPI makes. Each route has the operation name as `operationId`, the summary, the roles and the body fields. The interactive documentation pages of FastAPI are off (they load scripts from another host).
- `GET /api/v1/operations` (the operation `system.operations`) lists each operation. A client can find what it can do.
- Commands: `los serve-api [--db PATH] [--host 127.0.0.1] [--port 8000]` serves the API with no screens. `los api list` prints the operations. `los api call NAME [--user ID] [--path key=value]... [--query key=value]... [--body JSON] [--db PATH]` calls one operation in this process, with no server, and prints `{"status": ..., "data": ...}`; the exit code is 0 for status 200.

### 13.3 The screens (`src/los/web/`)

- The command `los` finds each module in `src/los/commands/` by itself and calls its `register(subparsers)`. No step edits `cli.py` to add a command.
- `src/los/web/app.py` has `create_app(db_path) -> FastAPI`. It finds each module in `src/los/web/routes/` by itself and includes its `router`. It also includes `api_router(...)`, so `los serve` gives the screens and the API on one port. A route module can export `NAV = [("Label", "/path", roles)]`. No step edits a shared file to add a page.
- `los.web.deps.operate(request, "area.verb", *, path=None, query=None, body=None) -> Outcome` calls `call_operation` with the session of the request and the signed-in user. A route gives the operation name as plain text. A page reads through queries. A POST calls one command (or a short sequence of commands), then redirects (post, redirect, get).
- When an outcome is not `ok`, the route shows the page again with `error.message`; it puts each message of `error.fields` at its field and shows `error.blockers` as a list with the specification ID of each blocker. A screen never shows a stack trace.
- Templates: `src/los/web/templates/<area>/<page>.html`, all extend `base.html`. One style sheet: `src/los/web/static/los.css`.
- A form for an entity is generated from the result of the operation `catalog.entity`: label, input type from the value type, a select for a code set, a three-way choice for `Tri`. Beside each field: the obligation class, the requirement IDs and a link to "why is this field here" (the specification text and the history of the fact). The form posts the text of each field; the operation `facts.record` decodes it.
- Tests use `fastapi.testclient.TestClient` against a temporary database that is loaded from the seed files.

## 14. Coding rules

- Docstrings and comments are Simplified Technical English, as `AGENTS.md` says. Explain why, not what.
- Functions are short. A function that carries out a rule reads in the same order as the rule in the specification.
- No global state except the registries that section 11 names and `los.spec.REGISTRY`.
- Errors that a user can cause are values (a gate result, a validation message). Exceptions are for program faults.
- SQL uses parameters, never string formatting of values. Table and column names come only from the catalog or from constants.
- Run `python3 scripts/dev.py fmt` before the gate. The gate runs `python3 scripts/dev.py lint`.

## 15. When the specification is wrong, silent or unclear

Do not guess silently, and do not change the specification in a normal step. Write one file `docs/spec/issues/<step-id>-<short-name>.md`:

```markdown
---
id: <step-id>-<short-name>
spec_ids: [AR-05, DL-16]
kind: gap | contradiction | error | unclear | improvement
status: open
---
## What the specification says
## The problem
## What this step did (the working assumption, the more restrictive reading)
## Proposed change to the specification
```

Then build the working assumption and name the issue ID in a comment at that place in the code. The steps `c20-spec-revision-1` and `g01-spec-revision-2` apply the open issues to the specification. After each one, an operator step copies the specification to the public gist (`python3 scripts/spec_sync.py push`).

## Appendix: parameter names

Institution scope (from §1.1 and the institution decisions): `institution_name`, `institution_type`, `lending_limit_base`, `lending_limit_base_as_of`, `outstanding_loans_prior_fye`, `hmda_reporter_closed_end`, `hmda_reporter_open_end`, `hmda_lei`, `hpml_small_creditor_escrow_exempt`, `offers_differential_rates`, `ecoa_agency_name_address`, `internal_hold_limit_pct`, `prompt_decision_notice_days`, `flood_notice_lead_days`, `regime_c_notice_days`, `incomplete_cure_days`, `deadline_warning_lead_days`, `stock_requirement_pct`, `stock_requirement_cap`, `eir_allocation_method`, `qualified_mortgage_lending`, `flood_cap_at_insurable_value`, `reduced_approval_is_adverse`, `business_day_rule_reg_b_appraisal`, `retention_policy_years_after_payoff`, `rural_home_loans_outstanding`, `chartered_territory`.

Regulatory scope (from §1.2): `hpml_spread_first_lien_conforming`, `hpml_spread_first_lien_jumbo`, `hpml_spread_subordinate`, `hpml_second_appraisal_days_1`, `hpml_second_appraisal_pct_1`, `hpml_second_appraisal_days_2`, `hpml_second_appraisal_pct_2`, `trid_aggregate_tolerance_pct`, `reg_b_business_revenue_breakpoint`, `hmda_closed_end_threshold`, `hmda_open_end_threshold`, `hmda_minimum_amount`, `fca_appraisal_licensed_threshold`, `fca_appraisal_certified_threshold`, `fca_business_loan_appraisal_exemption`, `lending_limit_pct`, `attribution_control_ownership_pct`, `attribution_control_voting_pct`, `attribution_interdependence_pct`, `rural_area_max_population`, `farm_related_service_income_pct`, `ybs_young_max_age`, `ybs_beginning_max_years`, `ybs_small_max_income`, `hvcre_contributed_capital_pct`, `hvcre_small_loan_exclusion`, `hvcre_start_date`, `hvcre_risk_weight_pct`, `flood_small_loan_amount`, `flood_small_loan_term_months`, `rural_home_portfolio_cap_pct`, `review_request_days`, `committee_meeting_notice_days`, `committee_decision_days`.

A step that needs a parameter that is not in this list adds it in `data/reference/parameters/<step-id>.csv` with a source, and names it in its record.
