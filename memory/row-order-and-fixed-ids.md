---
gist: "Read me when: you write a query with ORDER BY, a list shows rows in a new sequence, or an image of a walk changes with no cause."
---
# Row order and the fixed IDs of the portfolio

An `Id` is random (specification Part II section 0.3). Two rules keep the screens the same in each build.

## Rows that tie come in the sequence of the inserts

- Do not sort a list by `id` or by another random ID. Rows of the same time then come in another sequence in each database.
- Use `ORDER BY rowid`, or `ORDER BY <column>, rowid`. For an alias, use `c.rowid`.
- The test `tests/test_row_order.py` reads the source and stops a sort by `id`.
- Three places keep the sequence of the IDs: `src/los/rules/`, `src/los/deadlines/` and `src/los/services/intake.py`. Their tests fix that sequence. The RDD inventory (`scripts/check_rdd_coverage.py`) holds the text of the rule and deadline sources, so a changed text there needs a new review.
- The HMDA register and the interface reports sort by the ID of the loan or of the credit request. That ID is the key of the report.

## The portfolio has fixed IDs

- `los.demo.runner.run_portfolio` runs in `fixed_ids(ID_SEED)` (`src/los/types.py`). Each build gives the same IDs to the records of the portfolio.
- The cause: the Loan Estimate shows the ID of the credit request as "Loan ID #". A random ID changes the notice, its hash and the images in each build.
- A record that a user makes after the build has a random ID.
- The exception is the server of a walk. `tools/capture_screens.py` sets `LOS_ID_SEED` to `walk-<name>` for that server, and `los serve` then gives the IDs of a fixed sequence. The cause: the rule engine sorts by ID, so a rule can name one of two new parties first.
- Do not set `LOS_ID_SEED` for other work. Use it only with a new database: a second server with the same seed gives the same IDs again.
- If you add, remove or move a step of a portfolio file, the IDs of the later records change. Run the walks again.

## How to prove that the images are stable

Run `python3 scripts/dev.py run -- python tools/capture_screens.py --all` two times on Linux. After the second run, `git status` must show no changed image.
