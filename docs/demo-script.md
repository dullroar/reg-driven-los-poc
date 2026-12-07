# Demonstration script: 20 minutes

This script shows the product with the demonstration scenarios. Each stop says who signs in, which page to open, what to click and what to point at. The total time is about 20 minutes.

Each stop was followed with the test client or the command line against a database loaded from the seed files. The data is fictional. Nothing here is legal advice.

## Before you start

1. Load the database and start the server. See the quick start in `README.md`. Use a new database: `uv run los load --reset`.
2. Open `http://127.0.0.1:8000/sign-in`.
3. Set the demonstration clock. Sign in as **Adrian Aldridge** (`u-admin`, administrator). Open **Administration**. In the clock form, choose the action "set", the date `2027-03-03` and the time `09:00`. Then sign out. The page header now shows `demonstration date: 2027-03-03`.

The scenarios are in `data/seed/`. Each one has a file `expected.csv` that lists the outcome that each rule must give. The demonstration uses these scenarios:

| Scenario | Application | What it shows |
| --- | --- | --- |
| `s10-hpml-purchase` | `s10-app-1` | A consumer rural home loan with a higher-priced mortgage loan (HPML) outcome. |
| `s01-rural-home` | `s01-app-1` | The same kind of loan before any act. Gates stop the first acts. |
| `s05-lending-limit-group` | `s05-app` | An agricultural loan that is over the lending limit. |
| `s07-denied-review` | `s07-app` | A denied application. |

## Stop 1: the list (1 minute)

**Sign in as** Olivia Oakridge (`u-officer`, loan officer).

**Open** Applications.

**Point at** the ten applications. All are in the state `inquiry`, except `s07-app`, which is `denied`. The "Next deadline" column is empty: no rule has run yet.

## Stop 2: the rules run (4 minutes)

**Open** `s10-app-1`, then the page Determinations. Click the button "Run the rules again".

**Point at**

- The list of rules AR-01 to AR-19, each with an outcome. For `s10-app-1`: AR-01 is `consumer`, AR-03 is `covered`, AR-05 is `hpml`, AR-14 is `indeterminate`.
- That `indeterminate` is a value. A fact is missing, so the rule does not guess. A gate treats `indeterminate` as the most restrictive outcome (DT-1).
- The rules ran in dependency order: AR-03 before AR-04 and AR-05.

**Click** the determination of AR-05. **Point at** the facts and the parameters that the rule read, with their sources. This is the record of why the rule gave this answer. No threshold is in the code: the spread limits are parameters.

**Open** `/lineage/6` (the lineage page takes the number of the determination: it is in the address of the determination page). **Point at** the way back from the determination to the facts, their sources and their documents.

## Stop 3: why is this field here (2 minutes)

**Open** the credit request `s10-cr-1` (the link on the application page).

**Click** "why" beside an attribute. **Point at** the obligation class, the requirement IDs and the text of the specification. Then open the page Specification, and the trace page of `AR-05` (`/trace/AR-05`). **Point at** the code file and the tests that carry out the ID.

This is the main idea of the project: a sentence of a regulation, a requirement, an attribute, a rule, a test and a screen, all linked.

## Stop 4: deadlines and the first gate (3 minutes)

**Go back** to the application page of `s10-app-1`. **Point at** the panels "Legal deadlines", "Internal warnings (not legal deadlines)", "Earliest consummation date" and "Conditions before closing". A legal deadline is a class M obligation. An internal warning is never shown as the legal deadline.

**Open** `s01-app-1`. Open its page Fees. Fill the form with a fee of type `appraisal` for 500.00 on the credit request `s01-cr-1`, then click "Charge the fee".

**Point at** the answer. The act is blocked and the screen lists each blocker with its specification ID. Without the rules run, the blocker is `AR-04` (the determination is not on file). Run the rules, then try again. Now two blockers of gate G-01 remain: the consumer has not received the Loan Estimate (EV-05), and has not said that they intend to proceed (EV-06). A fee before these events is not allowed on a TRID loan.

## Stop 5: the closing gate (2 minutes)

**Sign in as** Corin Cedar (`u-closer`, closer).

**Open** `s01-app-1`, then the page Closing.

**Point at** the blockers of gate G-05. There are 14 for this scenario: the earliest consummation date (DL-02), the Closing Disclosure receipt (DL-05), each pre-closing condition (DL-13 to DL-17 and DL-24 to DL-29), and the missing approved terms. Each blocker has its ID. A gate never raises an exception for a business reason. It gives a list.

## Stop 6: over the lending limit (1 minute)

**Sign in as** Olivia Oakridge again. **Open** `s05-app`, then Determinations, and run the rules.

**Point at** AR-15: `over_limit`. The loan, with the loans of related borrowers that the rule attributes to it, is over the limit that the institution parameters give. Also AR-03 is `exempt_business_or_agricultural_purpose`: the loan is for an agricultural purpose, so Regulation Z does not cover it. AR-09 is `required`: the Farm Credit effective interest rate disclosure applies instead.

## Stop 7: a denial (3 minutes)

**Sign in as** Avery Ashford (`u-appr1`, approver).

**Open** `s07-app`, then the page Decision. **Point at** the decision `deny` with no ranked reasons.

**Click** "Send the notice of action" (N-01), with the method `us_mail`. The methods are `in_person`, `us_mail`, `courier`, `electronic` and `oral`. **Point at** the blockers of gate G-04: the decision has no ranked reasons, no reviewer confirmed the reasons against the file, and the determination AR-17 is not on file. The product does not send an adverse action notice that lacks its reasons.

## Stop 8: restricted data (2 minutes)

**Sign in as** Olivia Oakridge. **Open** `s10-app-1`, then the page Monitoring information. **Click** the party `s10-party-1`.

**Point at** the refusal. A loan officer may not read monitoring information (MI-2). Now sign in as Colette Compton (`u-comp`, compliance). **Open** Monitoring information, then Access log. **Point at** the entry: the time, the user, the role, the party, `no`, and the reason "the role 'compliance' is required". The refused attempt was logged.

The same happens through the API. See `docs/api.md`.

## Stop 9: the same through the API (1 minute)

In a terminal, run one operation with no server:

```bash
uv run los api call gates.check --user u-officer --path application_id=s01-app-1 --path gate_id=G-05
```

**Point at** the JSON: the same blockers that the Closing page showed. The screens use the same operations as the API. `docs/api.md` explains this.

## Close (1 minute)

Open the page Specification and then Decisions. **Say** that the institution answers to the questions that the specification leaves open are working assumptions, and that they are marked. **Say** that no lawyer reviewed the specification or the code. Point to `docs/extending.md` for what a team replaces to build a real system.

## If you want to run more

- Run the walkthrough pages in `docs/walkthrough/README.md`.
- Set the clock to `2027-05-05` and open `s07-app`. The scenario file `data/seed/s07-denied-review/README.md` lists the events that the review path needs.
- Run the daily job from the Administration page after you move the clock: missed deadlines, warnings, cure periods and escalations.
