# Demonstration portfolio

This folder holds the demonstration portfolio: one loan application in each stage of the work.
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
- A legal deadline must not be late on the demonstration date. A test checks this.
- A Loan Estimate must go out after the sixth element of the application, for example the value of the property.
