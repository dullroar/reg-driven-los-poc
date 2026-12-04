---
id: a03-institution
status: done
depends_on: []
touches:
  - docs/institution/decisions.md
  - docs/institution/decisions.csv
  - data/reference/parameters/base.csv
  - data/reference/holidays.csv
  - data/reference/office_closed.csv
  - data/reference/territory.csv
  - data/reference/annual_tables.csv
  - data/reference/apor.csv
  - docs/spec/issues/a03-institution-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_parameters.py && python3 scripts/check_context.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:40:47Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Record the institution decisions and write the parameter files

Part III of the specification lists questions that only the institution, its counsel and its compliance officer can answer. For this proof of concept the project plays those three roles. The owner's research record gives a working answer for each question, modelled on what real institutions and agencies published, with the source of each. This step turns that record into documents and parameter data. A real counsel will review the answers later; nothing here is legal advice.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 1 (all), section 7.1, and Part III (all).
- `plans/los-poc/records/institution-decisions.md`: the research record. It is the only source for decisions and for source links. Do not invent a source, a link or a quote. Where the record says that no published example was found, say the same.
- `plans/los-poc/architecture.md`: section 8 and the appendix (the fixed parameter names).

## Change

- `docs/institution/decisions.csv`: columns `id,question,decision,value,unit,basis,source_name,source_url,accessed_on,confidence,review_needed`. One row for each `OI-` ID of Part III of the specification and one for each profile item (`P-1` and so on) of the record. A decision with several sources repeats `id` on a second row with the other source and an empty `decision`.
- `docs/institution/decisions.md`: line 1 says that these are working assumptions of a proof of concept, made without a lawyer, and that a counsel and a compliance officer must review each one. Then: the profile of the fictional institution (name, type, territory, size) from the record; then one section for each decision with the question, the answer, the basis and the sources as links. Use the fictional institution name of the record. Never present the fictional institution as a real one.
- `data/reference/parameters/base.csv`: one row for each name in the appendix of the architecture, with the columns of section 8. Regulatory values come from specification section 1.2 with its mark and its citation in `source`. Institution values come from the decisions; put the decision ID in `decision`. `effective_from` is `2026-01-01` unless the record gives another date. A value that changes each year (see `annual_tables.csv`) is not a row here.
- `data/reference/holidays.csv` (`date,name,observed_date`): the 11 federal legal public holidays of 5 U.S.C. 6103(a) for each of 2026, 2027 and 2028. `date` is the legal holiday itself (July 4). `observed_date` is the week day on which offices close when the holiday is a Saturday (the Friday before) or a Sunday (the Monday after); else it is equal to `date`. The two calendars of the specification use different columns (see step a08). `data/reference/office_closed.csv`: the header and no rows (the acceptance tests assume no closure).
- `data/reference/territory.csv`: the chartered territory of the fictional institution from the record (real FIPS codes of real counties; `county_fips` is the 5-digit code). The parameter `chartered_territory` is one row of `base.csv` with the type `Set` and the value `territory.csv`.
- `data/reference/annual_tables.csv`: the tables `conforming_limit`, `hpml_appraisal_exemption` and `nfip_limit` with the keys that architecture section 8 fixes, for each year that the record gives and at least for 2026 and 2027, with the source. `data/reference/apor.csv`: a small sample table. It must hold the row that acceptance test AT-08 needs: fixed rate, 30 years, an APOR of 6.550 for a table date in the week of 2027-03-01. Mark the file as sample data in `decisions.md`.
- `python3 scripts/check_parameters.py` is the check of this step. Read its docstring first: it fixes the columns of each file, the parameter names and what each table must hold.
- Write `docs/spec/issues/a03-institution-<id>.md` (kind `improvement`) for each group of answered questions. Propose the text to add to Part III: the working answer that the proof of concept adopted, and that a counsel must confirm it.

## Do not change

- `plans/los-poc/records/institution-decisions.md`.
- `scripts/check_parameters.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- Each parameter that the specification marks **[P]** has a value and a decision.
- No source link appears that is not in the research record.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

Gate: `python3 scripts/dev.py check && python3 scripts/check_parameters.py && python3 scripts/check_context.py`. Result on 2026-12-04: passed (91 tests, 0 parameter problems, all context checks ok).

Notes for later steps:
- `base.csv` has 27 institution rows and 34 regulatory rows. Rates `hpml_spread_*` are `Rate` with 3 decimals; percent values are `Decimal`.
- `committee_decision_days` is 30 (specification requirement 079). `rural_home_portfolio_cap_pct` is 15.
- `institution_name` is quoted in the CSV because it has a comma.
- `apor.csv` has rows for table dates 2027-02-22 and 2027-03-01. `office_closed.csv` has only the header.
- Three issue files: `docs/spec/issues/a03-institution-{legal-interpretation,institution-facts,institution-choices}.md`.

## Resume notes

(none)
