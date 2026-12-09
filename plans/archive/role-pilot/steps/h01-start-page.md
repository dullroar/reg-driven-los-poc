---
id: h01-start-page
status: done
depends_on: [c06-home-work-lists, g01-openapi]
touches:
  - src/los/web/routes/start.py
  - src/los/web/routes/help.py
  - src/los/web/templates/start
  - src/los/web/templates/help
  - src/los/web/static/start.css
  - src/los/web/routes/home.py
  - src/los/web/templates/home/sign_in.html
  - src/los/web/app.py
  - tests/web/test_start.py
  - tests/web/test_help.py
  - tests/web/test_text_start.py
  - tests/web/test_shell.py
  - data/reference/system_tables.d/h01-start-page.csv
  - tests/api/operation_roles.d/h01-start-page.csv
lane: none
gate: python3 scripts/dev.py test tests/web && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T01:01:51Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Add the start page that lets a person choose a job role, and the help pages that show the job aids

## Why

A tester who is not technical must get to the work of one job role with no instruction. Today the first page is a list of eleven users with role codes.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md` and `plans/archive/role-pilot/reference/decisions.md`, D-1.
- `src/los/web/routes/home.py` (sign-in and sign-out), `src/los/web/templates/home/sign_in.html`, `src/los/web/app.py`, `src/los/web/markdown.py` and `src/los/web/routes/spec.py` (how a page shows a Markdown document).
- The operations `users.list` and `system.roles`.

## Change

- Write the tests first.
- Add the page `/start`. It needs no sign-in. It shows:
  - the name of the institution, and two sentences: the product is a demonstration, the data is fictional, nothing is legal advice;
  - one large tile for each of the six job roles of D-1, in this order: Loan Officer, Customer Service Representative, Credit Analyst, Appraiser, Compliance Specialist, Examiner. A tile has the label, one sentence on the work, a button "Start as <display name>" and a link "Read the job aid";
  - a smaller list "Other roles" with a button for each other user;
  - the demonstration date.
- The button is a form with the method `POST` that signs in as that user and goes to the home page. Where a role has two users, the tile lets the person choose.
- Add the address `/start/<role>`: it shows the tile of that role alone, so that a person can send a link to a tester. The role in the address is the role code with `-` for `_`.
- A person who is not signed in and opens a page goes to `/start`. "Sign out" goes to `/start`. The page `/sign-in` stays, with a link to `/start`.
- Add the pages `/help` and `/help/<job aid>`: `/help` lists the job aids, and the second shows one job aid as a page, with its images. The job aids are the files `Job Aid-*.md` in a folder that the application gets when it starts: the default is `docs/job-aids` below the working folder, and the environment variable `LOS_DOCS_DIR` changes it. When the folder has no job aid, `/help` says so in one sentence. Serve an image only from the folder `images` of that folder. Refuse a path that goes out of the folder.
- The header of each page has a link "Help" that opens the job aid of the role of the user.
- Add the pages to the text test.

## Do not change

- The signed cookie and the rule that sign-in has no password (`docs/extending.md` says what a real system replaces). Files outside `touches`. The `gate` command.

## Done when

- A test proves that one click on a tile signs a person in and shows the home page of that role.
- A test proves that `/help/<name>` refuses a path outside the folder.
- The gate passes.

## Record

Date: 2026-12-07. `python3 scripts/dev.py fmt` ran first. Then the three parts of the gate ran, each as one command:

- `python3 scripts/dev.py test tests/web`: 340 passed.
- `python3 scripts/check_api_parity.py`: 0 problems.
- `python3 scripts/dev.py check`: lint passed and 2681 tests passed.

Decisions that later steps need:

- Start page: `/start` and `/start/<role>`. `<role>` is the role code with `-` for `_`, for example `/start/loan-officer`, `/start/underwriter`, `/start/compliance`. Each role code works, also the other roles. A launcher (`h04`) uses these addresses.
- A role with two users has one button for each user. A button posts `user_id` to `/sign-in`.
- Job aid addresses: `/help/<name>`. `<name>` is the part of `Job Aid-<Role>.md` after `Job Aid-`, in small letters, with `-` for each space. The tiles expect `loan-officer`, `customer-service-rep`, `credit-analyst`, `appraiser`, `compliance-specialist`, `examiner` and `other-roles`. The job aid steps use the file names in their `touches`, which give these names.
- `LOS_DOCS_DIR` is the folder of the job aids itself (default `docs/job-aids`), not its parent. The application reads the variable when it starts. The container (`h04`) must set it, or start in a folder that holds `docs/job-aids`.
- Images: `/help/images/<path>`, PNG and JPEG only, from `images/` of that folder. A job aid links an image as `images/<role>/<name>.png`.
- The header link "Help" is a navigation entry of `routes/help.py` to `/help/mine`. That address goes to the job aid of the role of the user, or to `/help` when there is none. The link of the home page still goes to `/help`, which marks the job aid of the user.
- `deps.current_user` still names `/sign-in`. `app.py` changes that redirect to `/start`, because `deps.py` is not in `touches`.
- No new operation, table or column. Thus the two CSV files in `touches` do not exist.

Open point for `k01` (and the job aid steps):

- The help page serves only the job aids and their images. A link in a job aid to a document outside that folder, for example the link of the part "Words" to the glossary, does not open. Decide how the help pages show the glossary.

## Resume notes

(none)
