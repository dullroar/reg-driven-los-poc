# Scripts index

<!-- IMMUTABLE HEADER: do not edit the text above the BEGIN marker. -->

This folder holds deterministic scripts for agents and CI: run, test, debug and build. CI scripts start here.

- Each script starts with a comment block that has a line `Run me when: <situation>` in its first 25 lines.
- Scripts must give the same result for the same input. Print clear errors and use exit code 0 only for success.
- Do not put secrets or personal paths in a script, because Git tracks scripts. Read them from the environment.
- This file is generated. Run `python3 scripts/build_indexes.py` after any change. Do not edit the list below by hand.

Read the list. Run only the scripts whose "Run me when" line matches your task.

<!-- BEGIN GENERATED INDEX -->

* [build_indexes.py](./build_indexes.py)
  Run me when: I added, renamed, deleted or changed the gist of a memory, a plan or a script, and before every pull request.
* [check_api_parity.py](./check_api_parity.py)
  Run me when: I added or changed an operation, a web route or an API route, or a step gate names this script.
* [check_catalog.py](./check_catalog.py)
  Run me when: I changed a catalog file in `data/reference/` or section 3 or 4 of the specification.
* [check_ci.py](./check_ci.py)
  Run me when: I changed `.github/workflows/test.yml`.
* [check_context.py](./check_context.py)
  Run me when: I changed any context file, and before every pull request.
* [check_docs.py](./check_docs.py)
  Run me when: I changed `README.md`, a file in `docs/walkthrough/`, or one of the reader documents in `docs/`.
* [check_exec_brief.py](./check_exec_brief.py)
  Run me when: I change the executive overview, outline, deck or released directory.
* [check_issues.py](./check_issues.py)
  Run me when: I wrote or closed a specification issue, or a gate names `scripts/check_issues.py`.
* [check_parameters.py](./check_parameters.py)
  Run me when: I changed a file in `data/reference/parameters/`, a reference table of the institution, or
* [check_rdd_coverage.py](./check_rdd_coverage.py)
  Run me when: I inventory LOS setting evidence or check its reader migration.
* [check_rdd_issues.py](./check_rdd_issues.py)
  Run me when: checking the frozen issue accounting for the joined proof.
* [check_review.py](./check_review.py)
  Run me when: a review triage step gate names `scripts/check_review.py`.
* [check_rule_reads.py](./check_rule_reads.py)
  Run me when: I wrote or changed a rule in `src/los/rules/`, or a gate names `scripts/check_rule_reads.py`.
* [check_ste.py](./check_ste.py)
  Run me when: I wrote or changed a job aid, a help text or another new document for people, or a word in
* [check_terms.py](./check_terms.py)
  Run me when: I wrote or changed a screen, a job aid, a help text or the glossary, or a term in
* [controls-requirements.txt](./controls-requirements.txt)
  Run me when: I change the pinned version of the controls library.
* [ctx_common.py](./ctx_common.py)
  Run me when: never directly. Other scripts in this folder import it.
* [dev.py](./dev.py)
  Run me when: I must test, lint, format or start the project, or a step gate names `scripts/dev.py`.
* [gen_api_docs.py](./gen_api_docs.py)
  Run me when: I added or changed an operation, its path, its roles, its body fields or its summary.
* [gen_data_dictionary.py](./gen_data_dictionary.py)
  Run me when: I changed a catalog file (entities, attributes, code sets), a file in `src/los/db/schema/`, or
* [import_rdd.py](./import_rdd.py)
  Run me when: I install or check a verified offline Foundation release.
* [install_hooks.sh](./install_hooks.sh)
  Run me when: I cloned a repository, or the hooks are missing (check with --check).
* [plan_preflight.py](./plan_preflight.py)
  Run me when: I wrote or changed a plan, before its first run, and in CI.
* [prit-01-check.sh](./prit-01-check.sh)
  Run me when: the user says "PR it" or runs /prit, as the first step, and again after you commit, discard or stash.
* [prit-02-push.sh](./prit-02-push.sh)
  Run me when: step 1 of /prit reported a clean tree, and the branch is not on the remote or has new commits.
* [prit-03-open-pr.sh](./prit-03-open-pr.sh)
  Run me when: step 2 of /prit pushed the branch, and you have a PR title and a PR body file.
* [prit-04-merge.sh](./prit-04-merge.sh)
  Run me when: step 3 of /prit opened or found the PR, and the user wants it merged.
* [prit-05-cleanup.sh](./prit-05-cleanup.sh)
  Run me when: step 4 of /prit merged the PR, or the user asks to remove obsolete branches.
* [prit-lib.sh](./prit-lib.sh)
  Run me when: never directly. The prit-*.sh scripts source it.
* [project_rdd.py](./project_rdd.py)
  Run me when: I check or restore LOS reference inputs from the pinned release.
* [secret_guard.py](./secret_guard.py)
  Run me when: before a commit or a push (the hooks do it), in CI, before a merge, or to audit a repository for secrets.
* [spec_sync.py](./spec_sync.py)
  Run me when: the specification changed here or in the gist, or a gate must prove that the two copies are equal.
* [trace.py](./trace.py)
  Run me when: a step gate names `scripts/trace.py`, or I want the list of specification IDs and their coverage.
* [verify_rdd_browser.py](./verify_rdd_browser.py)
  Run me when: checking the joined review in the loan-officer and examiner screens.
* [verify_rdd_d01_prompt.py](./verify_rdd_d01_prompt.py)
  Run me when: comparing a scoped LOS decision and actual receipt with standalone D01 prompt evidence.
* [verify_rdd_d03.py](./verify_rdd_d03.py)
  Run me when: you need to verify joined counteroffer, withdrawal, and combined notice evidence.
* [verify_rdd_d04_withdrawal.py](./verify_rdd_d04_withdrawal.py)
  Run me when: checking recorded withdrawal and the paper fallback in the normal booking flow.
* [verify_rdd_d06_age.py](./verify_rdd_d06_age.py)
  Run me when: checking booked LOS YBS age timing and the private native-review boundary.
* [verify_rdd_d07.py](./verify_rdd_d07.py)
  Run me when: I verify the booked direct-owner evidence against the paired YBS reader.
* [verify_rdd_d08.py](./verify_rdd_d08.py)
  Run me when: you need to verify a recorded valuation revision and its joined limitations.
* [verify_rdd_d10.py](./verify_rdd_d10.py)
  Run me when: you need to verify scoped HPML resale dates and exact price boundaries.
* [verify_rdd_d10_iowa_threshold.py](./verify_rdd_d10_iowa_threshold.py)
  Run me when: I need the normal predecision two-unit Iowa county HPML threshold witness.
* [verify_rdd_d17_atr.py](./verify_rdd_d17_atr.py)
  Run me when: checking a recorded ATR conclusion against changed proposed terms.
* [verify_rdd_d19.py](./verify_rdd_d19.py)
  Run me when: I compare the synthetic disclosure clock across both products.
* [verify_rdd_d19_receipts.py](./verify_rdd_d19_receipts.py)
  Run me when: checking recorded Loan Estimate and Closing Disclosure receipt provenance.
* [verify_rdd_d20_comparison.py](./verify_rdd_d20_comparison.py)
  Run me when: checking same-source pricing and distinct counteroffer notice scope in both roles.
* [verify_rdd_d23.py](./verify_rdd_d23.py)
  Run me when: I verify redacted monitoring requests, context and review isolation.
* [verify_rdd_decisions.py](./verify_rdd_decisions.py)
  Run me when: I need a bounded paired replay of individual decision-evidence witnesses.
* [verify_rdd_escrow_account.py](./verify_rdd_escrow_account.py)
  Run me when: you need to verify booked escrow evidence and changed payment terms.
* [verify_rdd_flood.py](./verify_rdd_flood.py)
  Run me when: you need to verify joined flood notices at the nine- and ten-day boundaries.
* [verify_rdd_flood_contents.py](./verify_rdd_flood_contents.py)
  Run me when: you need to verify separate building and pledged-contents evidence.
* [verify_rdd_flood_source.py](./verify_rdd_flood_source.py)
  Run me when: you need to verify the scoped flood source and active policy evidence.
* [verify_rdd_hpml13.py](./verify_rdd_hpml13.py)
  Run me when: you need to replay a booked county-limit case on the optional 1.3 exchange.
* [verify_rdd_hpml13_boundary.py](./verify_rdd_hpml13_boundary.py)
  Run me when: you need to reproduce a county pricing boundary and its normal booking hold.
* [verify_rdd_hvcre_dates.py](./verify_rdd_hvcre_dates.py)
  Run me when: you need to verify dated HVCRE evidence and historical booking holds.
* [verify_rdd_join.py](./verify_rdd_join.py)
  Run me when: I witness or replay the explicitly scoped local RDD PoC.
* [verify_rdd_march.py](./verify_rdd_march.py)
  Run me when: I verify the March assumption demo through normal booking and joined review.
* [verify_rdd_mla_people.py](./verify_rdd_mla_people.py)
  Run me when: you need to verify that the joined MLA input limits simulated checks to borrower references.
* [verify_rdd_portfolio.py](./verify_rdd_portfolio.py)
  Run me when: I verify native booked and adverse-action evidence through both suite consumers.
* [verify_rdd_territory_peer.py](./verify_rdd_territory_peer.py)
  Run me when: you need to verify the documented peer notice in a synthetic territory case.

<!-- END GENERATED INDEX -->
