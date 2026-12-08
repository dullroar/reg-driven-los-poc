# Architecture

This page describes the product as built. It is for a person who wants to understand the design, or who wants to replace one layer and keep the others.

The product is a proof of concept of a loan origination system for a Farm Credit System direct lender. The specification in `docs/spec/regulation-driven-loan-origination-requirements.md` decides what it does. "§" means a section of that specification.

## Design goals

- **Teach.** Code is teaching material. Plain code is better than clever code. Each module starts with a docstring that says which part of the specification it carries out.
- **Replaceable layers.** A layer imports only from the layers below it in the diagram. A team can replace the database or the screens and keep the rest.
- **No screens needed.** Each thing that a client can do is one operation. The HTTP API and the screens are two clients of the same operations.
- **Trace.** Each rule, deadline, gate and notice names the specification ID that it carries out. Each has a test that names the same ID.

## The layers

```mermaid
flowchart TD
    subgraph clients["9. Interfaces"]
        web["web: screens (Jinja2)"]
        api["api: HTTP and JSON"]
        cmd["commands: los init-db, load, demo, serve, daily"]
        demo["demo: the demonstration portfolio"]
    end
    ops["8. Operations: one registered function per client act"]
    svc["7. Services: one function per user act"]
    proc["6. Process: workflow, gates, notices, retention, controls, reports"]
    rules["5. Rules: rules, calc, calendars, deadlines (pure functions)"]
    facts["4. Facts: fact store, parameters, runtime"]
    store["3. Storage: SQLite, schema files, generated views, CSV loader"]
    cat["2. Catalog: entities, attributes, code sets (data/reference)"]
    found["1. Foundation: types, spec markers, clock, errors"]
    web --> ops
    api --> ops
    demo --> ops
    cmd --> svc
    ops --> svc
    svc --> proc
    proc --> rules
    rules --> facts
    facts --> store
    store --> cat
    cat --> found
```

A layer may import only from layers below it. The API and the screens import from the product only `los.operations`. The commands are operator tools and may call services.

### 1. Foundation

`src/los/types.py`, `src/los/spec.py`, `src/los/clock.py` and `src/los/errors.py`. The value types of §0.3 (`Money`, `Rate`, `Ratio`, `Tri` and others) with `encode` and `decode` to and from text. The `implements` marker that ties code to a specification ID. The clock: all code gets the time from `los.clock`, so a test or a demonstration can set it. The error classes. Money, rates and ratios are `Decimal`, never `float`.

### 2. Catalog

`src/los/catalog.py` and the CSV files in `data/reference/`. The catalog is the specification as data: the entities, the attributes with their types and obligation classes, the code sets and the parameters. The forms, the views and the facts all read it. A new attribute is a CSV row.

### 3. Storage

`src/los/db/`. SQLite through the standard `sqlite3` module. The SQL is in `.sql` files in `src/los/db/schema/` and in small repository functions. There is no ORM. The views are generated from the catalog. The loader copies the reference CSV files and the seed scenarios into the database. The database file is never tracked.

### 4. Facts

`src/los/facts.py`, `src/los/params.py` and `src/los/runtime.py`. See "The fact pattern" below. Parameters are effective-dated values that regulations or the institution set. The `Runtime` object carries the connection, the catalog, the clock, the fact store, the parameters and the calendars.

### 5. Rules

`src/los/rules/`, `src/los/calc/`, `src/los/calendars.py` and `src/los/deadlines/`. Pure functions. A rule reads data only through its rule context and never imports the database. It never holds a threshold: it reads a parameter. The rule engine runs the rules in dependency order and stores one determination for each result, with the facts and the parameters that the rule read. The deadline engine turns events and calendar rows into dated deadlines.

### 6. Process

`src/los/workflow/`, `src/los/notices/`, `src/los/retention.py`, `src/los/controls.py`, `src/los/monitoring.py` and `src/los/reports/`. Events and states (§6), gates (§7.3), notices (§8), retention (§9), internal controls (§10), the restricted store for monitoring information and the regulatory reports. A state changes only through a function in `src/los/workflow/states.py`.

### 7. Services

`src/los/services/`. One function for each user act that joins several process modules: take an application, record facts and run the rules, price, decide, review. A service opens one transaction.

### 8. Operations

`src/los/operations/`. Each query and each command that a client can do, as a function with the decorator `@operation`. Input and output are JSON-ready. An operation holds no rule. See `docs/api.md`.

### 9. Interfaces

`src/los/api/` gives one HTTP route to each operation. `src/los/web/` renders pages with Jinja2 and calls operations. `src/los/commands/` holds the `los` subcommands. `src/los/cli.py` finds each command module by itself.

## The fact pattern

One table, `fact`, holds every collected or derived value. Each row has the entity, the entity ID, the attribute, the value as text, the source, the date it is true as of, who collected it, and its verification status.

- There is one current row for each (entity, entity ID, attribute): the row with no `superseded_at`.
- A change inserts a new row and marks the old row as superseded, in one transaction. A trigger refuses a delete and refuses a change of any other column. So the history of a value is never lost.
- Each entity has a generated view `<entity>_current` that shows the current facts as columns. Reports read the views.
- `Unknown` is a value. An absent fact means "not collected". The two are never mixed.
- A fact has a source: `applicant_stated`, `document`, `third_party`, `system_derived`, `staff_observed` or `seed`. A derived attribute can only be set with `system_derived`. So a person cannot key in a regulatory classification. A rule produces it.
- When a fact changes, the fact store calls its listeners. The rule engine uses one to run the affected rules again.

`docs/walkthrough/01-fact-pattern.md` follows one fact through this design.

## The catalog

The files in `data/reference/` define the entities, the attributes, the code sets, the parameters, the holiday and office calendars, the event types, the deadline rules, the notices, the retention rules and the delegations of authority. Other files add to them without edits to shared files: a step or a team adds its own file in `attributes.d/`, `code_sets.d/`, `entities.d/` or `parameters/`. The loaders read each file in these folders.

## The plug-in by decorator

The product finds its parts by their decorators. A module registers its parts when it is imported. At start-up, `open_runtime` in `src/los/runtime.py` imports every module of the package `los` except the interfaces. So a new module needs no edit to a shared list.

| Decorator | What it registers |
| --- | --- |
| `@rule("AR-05", ...)` | An applicability rule, with its subject and the rules it depends on. |
| `@on_event("EV-03")` | A function that runs when an event of that type is recorded. `"*"` means every event. |
| `@deadline("DL-04")` | A function that computes a deadline that a CSV row cannot describe. |
| `@gate("G-05")` | A gate: a function that returns passed or blocked, with a list of blockers. |
| `@on_startup` | A hook that runs when the runtime opens. |
| `@operation(...)` | A client act. The API and the screens find it. |
| `@implements("AR-05")` | A marker for traceability. It registers nothing at run time. |

## The operations are the one way in

Three rules make the API and the screens equal. A script proves them from the source text:

1. Each client act is one function with `@operation`.
2. The API gives one route to each operation and holds no logic.
3. The screens import from the product only `los.operations`.

`python3 scripts/check_api_parity.py` fails the build if a screen goes around the operations. `docs/api.md` has the full list.

## The request path of one act

The act: "take a new application". A screen and an API client reach the same code.

**From a screen.**

1. A person signs in. The page `/sign-in` puts the user ID in a signed cookie.
2. The person submits the form at `/applications/new`.
3. The route in `src/los/web/routes/applications.py` calls `operate(request, "applications.create", body=...)`.
4. `operate` calls `call_operation` with the session and the signed-in user.
5. The route then redirects to the application page (post, redirect, get).

**From an API client.**

1. The client sends `POST /api/v1/applications` with the header `X-LOS-User` and a JSON body.
2. The route in `src/los/api/app.py` calls `call_operation` with the same operation name.

**Then both paths are the same.**

1. `call_operation` finds the operation, loads the user, checks the roles, checks and decodes the body, and runs the handler.
2. The handler calls one service function with the acting user.
3. The service opens a transaction, records the facts through the fact store, and records the event. The event handlers and the rule engine run.
4. The result goes back as JSON-ready data in an `Outcome` with a status. A business error is a value in the outcome, with a status and a code. It is not an exception.

The screen shows an error message at its field, or the list of blockers with the specification ID of each. The API client reads the same fields in the JSON body.

## Users and roles

There is no real authentication. A person chooses a user on the start page (`/start`) or the sign-in page. The user ID is in a signed cookie. An API client names the user in the header `X-LOS-User`. Both are claims, not proof.

`data/seed/00-institution/users.csv` lists 15 demonstration users. The role file `data/reference/roles.csv` lists 11 roles, with the label, the read-only mark and the order of each one. The loader copies it into the table `app_role`.

| Role code | Label on screens |
| --- | --- |
| `loan_officer` | Loan Officer |
| `customer_service_rep` | Customer Service Representative |
| `underwriter` | Credit Analyst |
| `appraiser` | Appraiser |
| `compliance` | Compliance Specialist |
| `examiner` | Examiner (reads only) |
| `approver` | Approver |
| `closer` | Closer |
| `funding_authorizer` | Funding Authorizer |
| `funding_releaser` | Funding Releaser |
| `administrator` | Administrator |

- Each operation that changes data names the roles that can call it. `call_operation` checks them.
- A user whose roles are all read-only cannot call a `POST` operation. The one exception is a short list in `src/los/operations/registry.py`, for the feedback of a tester.
- A user of the role `appraiser` can be linked to an evaluator party. The product then shows that user the valuations of that party, and not the amount, the pricing or the decision.
- Controls check the separation of duties.

The roles are a choice of the institution (`docs/institution/decisions.md`, P-13). `docs/extending.md` says what to replace.

## The demonstration package

`src/los/demo/` makes the demonstration portfolio. It reads the JSON files in `data/demo/portfolio/`. Each step in a file is one call of one operation by one user at one time of the demonstration clock. The package imports only `los.operations`, so the demonstration goes through the same door as a person. It writes no row into the database directly.

The command `los demo` loads the reference data, runs the portfolio and serves the product. `Dockerfile.demo` and the launchers in `launch/` put the same command in a container.

The credit bureau of the demonstration is a simulator in the product. It is fictional.

## Compliance marks

A regime is a group of rules and deadlines of one regulation. `data/reference/regimes.csv` names each regime. `data/reference/regime_outcomes.csv` says, for each outcome of each rule, if the regime applies. `src/los/reports/regimes.py` reads the determinations, the deadlines, the gates and the overrides. It gives one mark for each regime of an application. The marks are "Out of compliance", "Attention", "In compliance" and "Does not apply". It writes nothing.

The operations `regimes.status` and `regimes.dashboard` give the marks. The compliance dashboard (`/compliance/dashboard`), the compliance file of one application and the home pages show them. A mark is a choice of the institution (P-16). No regulation defines it.

## Where to read next

- `docs/extending.md`: what to replace to build a real system, and the recipes to extend this one.
- `docs/api.md`: the operations.
- `docs/walkthrough/README.md`: the seven-page walkthrough.
- `docs/traceability.md`: each specification ID with its code and tests.
