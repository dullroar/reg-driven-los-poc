# reg-driven-los-poc

This is a proof of concept of a loan origination system (LOS) for a Farm Credit System direct lender. It is built from one specification that comes from the regulations: the data model, the rules, the deadlines, the notices and the screens follow from that specification. It is teaching material and a starting point for a team, not a product, and it is not legal advice.

**Nothing here is legal advice.** No lawyer and no compliance officer reviewed the specification or the decisions that this project made in place of an institution.

A reader can follow one sentence of a regulation to a requirement, to a data attribute, to a rule, to a test and to a screen. The [walkthrough](./docs/walkthrough/README.md) shows how. [What this proves](./docs/what-this-proves.md) says what the project shows and what it does not show.

The compliance dashboard groups the implemented rules into 15 live regimes. The source audit reviewed 18 sibling regimes and a cross-regime auditor. These counts describe different catalogs. The [reporting guide](./docs/regulatory-reporting.md) explains the two report families and their limits.

All data is fictional. The product has no authentication or tax ID encryption. Keep it on your own computer. The disclosures present modeled content in a demo layout. The HMDA register file stays in draft until filing validation passes.

## Why this exists

A lender can follow a recorded fact through the authority, rule, test and decision to an independent review. The purpose is to expose evidence and gaps, not to automate legal judgment. Start with the [executive overview](docs/executive-overview.md), [editable briefing](docs/executive-briefing.pptx) and [accessible slide outline](docs/executive-briefing.md). See [the tour](docs/demo-script.md), [setup](GETTING_STARTED.md), [Foundation](https://github.com/dullroar/rdd-foundation) and [Compliance reviewer](https://github.com/dullroar/compliance_poc).

```mermaid
sequenceDiagram
    participant Officer as Loan officer or examiner
    participant LOS
    participant Review as Local Compliance reviewer
    Officer->>LOS: Request review of selected file
    LOS->>Review: Bounded evidence and matching release identity
    Review-->>LOS: Requested role view and decision commitment
    LOS-->>Officer: Actions or findings, with limits
```

The 15 legacy dashboard groups are not the 18-domain shared directory. The separate policy auditor checks actual sibling results and missing agents. HMDA and YBS reporting remain drafts or partial, not filing assurance. The [recorded March proof](test-cases/results/cycle-11-march-booked.md) covers a synthetic booked case; it does not complete every domain or lender decision.

## Try it with Docker

You need Docker. You do not need Python. [Run the demonstration with Docker](./docs/run-with-docker.md) gives each step: get the folder `launch`, start the launcher, and choose your job role on the start page.

The launcher gets a published image. If the image is not published yet, build it from this repository. The last part of that page shows how.

## Quick start

You need Python 3.12 and [`uv`](https://docs.astral.sh/uv/). Run each command from the root of the repository.

```bash
uv sync                    # install the locked dependencies
uv run los demo            # make the demonstration database and serve the screens and the API
```

Then open the start page at <http://127.0.0.1:8000/start>. Choose your job role. There is no password: the users are demonstration users. The demonstration date is 2027-03-03.

`uv run los demo` makes the database `var/demo.sqlite3` the first time and keeps your work after that. `uv run los demo --reset` makes it again. [The demonstration tour](./docs/demo-script.md) takes 20 minutes. The [job aids](./docs/job-aids/README.md) tell a person in each role what to do.

To run the steps one at a time, use these commands. They use the database `var/los.sqlite3`.

```bash
uv run los init-db         # create the database with its tables and views
uv run los load            # load the reference data and the ten demonstration scenarios
uv run los demo-data       # optional: add the demonstration applications
uv run los serve           # serve the screens and the API
```

Use `--db`, `--host` and `--port` to change the database, the address and the port. `uv run los load --reset` deletes the database and loads it again.

In this repository, agents run every tool through `python3 scripts/dev.py`, for example `python3 scripts/dev.py los demo`. It calls `uv` with the locked dependencies.

## Use with no screens

The product works with no screens. Each thing that the screens can do is also an API call.

```bash
uv run los serve-api       # serve the HTTP API alone, on http://127.0.0.1:8000/api/v1
```

Call one operation with `curl`. The header `X-LOS-User` names the acting user. It is a claim, not authentication.

```bash
curl -s http://127.0.0.1:8000/api/v1/applications -H 'X-LOS-User: u-officer'
```

Or call one operation with no server at all:

```bash
uv run los api call applications.list --user u-officer
```

With `los serve` or `los demo`, the Swagger page at <http://127.0.0.1:8000/api/docs> describes each operation. [docs/api.md](./docs/api.md) says how values travel and what the errors mean. [examples/](./examples/README.md) has a small client.

## Tests and checks

```bash
python3 scripts/dev.py check       # lint and all tests in parallel (needs uv)
python3 scripts/dev.py test tests/rules   # the tests of one folder
python3 scripts/check_context.py   # the repository controls
python3 scripts/trace.py coverage  # which specification IDs have code and tests
python3 scripts/spec_sync.py check # the specification is equal to its last copy to or from the gist
python3 test-cases/run.py          # the system test: whole loan files through the API (see test-cases/README.md)
```

`check` selects the number of test processes automatically. Set `LOS_TEST_PROCESSES` to a number to choose the count, or to `1` to run in one process. `test` uses the arguments that you give it.

## Map of the repository

| Path | What it holds |
| --- | --- |
| [docs/](./docs/README.md) | Documents for humans. The specification is in [docs/spec/](./docs/spec/regulation-driven-loan-origination-requirements.md). |
| [docs/job-aids/](./docs/job-aids/README.md) | One job aid for each job role and one for the other roles, with images and browser walks. |
| [docs/data-dictionary.md](./docs/data-dictionary.md) | Each table of the database: its columns, types, keys and meaning. |
| [docs/openapi.json](./docs/openapi.json) | The OpenAPI description of the API. The running product shows it at `/api/docs`. |
| `src/los/` | The product, in layers. `operations/` is the one way in. `api/` and `web/` are clients of it. |
| `tests/` | The tests. Each test that proves a specification ID names it. |
| `data/reference/` | The catalog, the parameters, the calendars and the rule tables, as CSV. |
| `data/seed/` | The demonstration scenarios, as CSV. |
| `data/demo/` | The demonstration applications, as lists of operation calls. |
| `launch/` | The launchers that start the demonstration with Docker. |
| `examples/` | A client that uses the API only. |
| [test-cases/](./test-cases/README.md) | The system test: the test plan, the test cases, synthetic loan files and the result of each test run. |
| `scripts/` | Scripts for agents and CI. |
| `tools/` | Tools for the operator and the plan driver. |
| [AGENTS.md](./AGENTS.md) | Rules for agents. `CLAUDE.md` points to it. |
| `memory/` | Facts for agents. One file for each fact. |
| The folder `plans` | Work plans that agents run. |

## Where to read next

1. [docs/what-this-proves.md](./docs/what-this-proves.md): what the project shows, and its limits.
2. [docs/walkthrough/README.md](./docs/walkthrough/README.md): seven pages, from a regulation to working code.
3. [docs/architecture.md](./docs/architecture.md): the layers, the fact pattern and the request path of one act.
4. [docs/demo-script.md](./docs/demo-script.md): a 20-minute tour.
5. [docs/extending.md](./docs/extending.md): what to replace to build a real system, and recipes to extend this one.
6. [docs/traceability.md](./docs/traceability.md): each specification ID with its code and its tests.

## Directory

The 18 entries below are the sealed directory. CEV and FZD are local suite abbreviations. Each link navigates to primary authority; the dated evidence and assumptions are recorded separately in [the demonstration assumptions](docs/rdd-demo-assumptions.md).

### ELIG

**ELIG — Borrower Eligibility and Scope of Financing**. Who can borrow and what financing is in scope. [Primary authority](https://www.ecfr.gov/current/title-12/part-613)

### TERR

**TERR — Chartered Territory**. Whether financing falls within chartered territory. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4070)

### LLIM

**LLIM — Lending and Leasing Limit**. Limits on lending and leasing exposure. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4353)

### BRR

**BRR — Borrower Rights and Effective Interest Rate Disclosures**. Borrower rights and effective interest rate notices. [Primary authority](https://www.ecfr.gov/current/title-12/part-617)

### CEV

**CEV — Collateral Evaluation**. Collateral valuation and evaluator independence. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4260)

### YBS

**YBS — Young, Beginning, and Small Farmers and Ranchers**. Young, beginning and small producer reporting. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4165) · [FCA YBS guidance](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers)

### HVCRE

**HVCRE — High Volatility Commercial Real Estate**. Commercial real estate exposure classification. [Primary authority](https://www.ecfr.gov/current/title-12/section-628.2)

### TILA / Reg Z

**TILA / Reg Z — Truth in Lending Act** is the umbrella for TRID, ATR/QM and HPML. [12 CFR part 1026](https://www.ecfr.gov/current/title-12/part-1026).

### TRID

**TRID — Truth in Lending Act - Real Estate Settlement Procedures Act Integrated Disclosure**. Loan Estimate and Closing Disclosure duties. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.19)

### ATR/QM

**ATR/QM — Ability to Repay and Qualified Mortgages**. Repayment ability and qualified mortgage conditions. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.43)

### HPML

**HPML — Higher-Priced Mortgage Loans**. Pricing triggers and related mortgage protections. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.35)

### ECOA

**ECOA — Equal Credit Opportunity Act**. Credit decisions, notices and valuation copies. [Primary authority](https://www.ecfr.gov/current/title-12/part-1002) · [Valuation copies, §1002.14](https://www.ecfr.gov/current/title-12/section-1002.14)

### VMI

**VMI — Voluntary Monitoring Information**. Permissible requests for monitoring information. [Primary authority](https://www.ecfr.gov/current/title-12/section-1002.13)

### HMDA

**HMDA — Home Mortgage Disclosure Act**. Mortgage data collection and reporting. [Primary authority](https://www.ecfr.gov/current/title-12/part-1003)

### FCRA

**FCRA — Fair Credit Reporting Act**. Consumer report access, use and notices. [Primary authority](https://www.ecfr.gov/current/title-12/part-1022/subpart-H) · [FCRA §615](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title15-section1681m&num=0&edition=prelim)

### E-SIGN

**E-SIGN — Electronic Signatures in Global and National Commerce Act**. Conditions for electronic records and signatures. [Primary authority](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap96-subchapI-sec7001.htm)

### RESPA

**RESPA — Real Estate Settlement Procedures Act**. Settlement services and related disclosures. [Primary authority](https://www.ecfr.gov/current/title-12/part-1024)

### FZD

**FZD — Flood Zone Determination and Flood Insurance**. Flood determinations, notices and insurance. [Primary authority](https://www.ecfr.gov/current/title-12/part-614/subpart-S)

### MLA

**MLA — Military Lending Act**. Protections for covered service members. [Primary authority](https://www.ecfr.gov/current/title-32/part-232)

### AUD

**AUD — Cross-Regime Audit** is an institution policy check of actual results and missing siblings, not a regulation. [Audit policy](https://github.com/dullroar/compliance_poc/blob/2878a0cb6e3abfe352712c4ed22a962b335e15ef/compliance_mcp/auditor/pack/audit-policy.yaml).


## License

MIT. See [LICENSE](./LICENSE).
