# Demonstration portfolio

This folder holds the demonstration portfolio: one loan application in each stage of the work,
and the applications that show each compliance mark.
Each person and each business in it is invented.

## How to use it

```bash
python3 scripts/dev.py los load --reset
python3 scripts/dev.py los demo-data
```

`los demo-data` takes `--db` for another database file. It runs only on a database that `los load` made.
It refuses a database that holds a person or a business of the portfolio already.
If a step fails, the command stops. The database then holds a part of the portfolio. Load it again.

## The applications

| File | What it shows |
| --- | --- |
| `01-new-home-loan` | A consumer home loan that the customer service representative took yesterday. Data is missing. |
| `02-incomplete-notice` | An incomplete application. The notice of incompleteness is sent. |
| `03-valuation-ordered` | A farm real estate loan in underwriting. The valuation is ordered and is not complete. |
| `04-scored-approve` | A small consumer loan with a score of 760. The scorecard recommends `approve`. No decision yet. |
| `05-judgmental` | An operating loan over the scorecard limit. It waits for the analysis and the credit narrative. |
| `06-approved-commitment` | An approved loan. It waits for the answer of the applicant. |
| `07-closing` | A consumer home loan in the closing stage. One condition before closing is open. |
| `08-booked-home` | A booked consumer home loan, with its disclosures and its HMDA register row. |
| `09-booked-farm` | A booked loan of a limited liability company with two owners. One owner is a young farmer. |
| `10-denied-scored` | A scored denial with a score of 610. |

The sample loan is the example loan for documents and demonstrations. Its number is `A-2026-0002`.

| File | What it shows |
| --- | --- |
| `20-sample-loan` | John and Mary Smith buy a farm with a home for 425000.00. The loan is approved and waits for closing. The flood insurance is not in force. [The sample loan page](../../SAMPLE_LOAN.md) describes it. |

The sample loan is received on 2026-12-30. The product gives a new number for each year, so the loan does not change the number of an application of 2027. Keep its first step in 2026.

These applications show the compliance marks. Some are not in order on purpose.

| File | What it shows | Mark |
| --- | --- | --- |
| `11-late-loan-estimate` | The Loan Estimate did not go out in three business days. | Truth in Lending: out of compliance |
| `12-late-action-notice` | A denied application with no notice of action after the legal deadline. | Equal credit opportunity: out of compliance |
| `13-flood-no-insurance` | A home in a flood hazard area with no insurance policy. The closing gate blocks. An override of the flood rule waits. | Flood insurance: attention |
| `14-deadline-near` | A consumer home loan. The Loan Estimate is due in two days. | Truth in Lending: attention |
| `15-missing-fact` | A farm loan with no year in which farming began. A task asks for it. | Young, beginning and small farmers: attention |
| `16-hpml` | A higher-priced mortgage loan with the added appraisal duties. | Higher-priced mortgage loan: in compliance |
| `17-over-lending-limit` | A loan of related companies that is over the lending limit. An override of the limit rule waits. | Lending limit: attention |
| `18-override-waits` | An override of the scope of financing rule waits for the second user. | Eligibility: attention |

The portfolio runs the daily job (`jobs.run_daily`) on the demonstration date. The job sets a late deadline to `missed`.

The demonstration date is `2027-03-03T09:00:00-06:00`. The command sets the clock to this date at the end.

## Form of a file

A file in `portfolio/` is a JSON list of steps. A step is one call of one operation.

| Key | Necessary | Meaning |
| --- | --- | --- |
| `at` | yes | The time of the demonstration clock, as an ISO timestamp with an offset. |
| `user` | yes | The acting user. The role of the user must permit the act. |
| `op` | yes | The name of the operation, for example `applications.create`. |
| `path` | no | The path values. |
| `query` | no | The query values. |
| `body` | no | The body. |
| `save` | no | Names for values of the answer: `{"name": "dotted.path"}`. |
| `expect` | no | `{"status": 200, "answer": {"dotted.path": value}}`. The default status is 200. |

Rules:

- A later step of the same file uses a saved value as `{name}` in `path`, `query` or `body`.
  A key of an object can use it too. Each file has its own names.
- A part of a dotted path is a key, a number of a list item, or `key=value` to find a list item.
- The times in one file do not go back.
- The runner puts the steps of all files in the order of their times. Steps with the same time run in
  the order of the file names, then in the order in the file. Thus the clock only goes forward.
- The runner stops at the first answer that is not the one that the step expects.

## Limits to keep in mind when you change a file

- The table of average prime offer rates starts on 2027-02-22. Set the rate of a consumer home loan on that date or later.
- A legal deadline must not be late on the demonstration date, but in files 11 and 12. A test checks this.
- The daily job reads each application. A new late deadline in any file becomes `missed`.
- A Loan Estimate must go out after the sixth element of the application, for example the value of the property.
- Each build gives the same IDs to the records of the portfolio. The Loan Estimate shows the ID of the credit request as its loan ID. Thus the notices and the images of the walks are the same in each build. If you add, remove or move a step, the IDs of the later records change. Then run the walks again and keep the new images.

The Loan Estimates in files 07, 08, 13, 16 and 20 use generated disclosure schedules.
The monthly payment worksheet treats regular months as equal. The separate ACT/365
stub uses the estimated settlement date and the start of the first scheduled accrual
period. The dated APR input uses those same scheduled payment amounts. The generator
does not rewrite the approved or executed terms or change delivery dates.

After changing pricing, term or projected settlement in one of those files, refresh
the checked-in schedule inputs with `python3 data/demo/generate_loan_estimate_schedules.py`.
Use `--check` to verify the schedules without rewriting the files. An estimated
escrow or insurance line in these cases is not an established account or a policy.
