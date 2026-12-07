---
id: h01-start-page
status: pending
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
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Add the start page that lets a person choose a job role, and the help pages that show the job aids

## Why

A tester who is not technical must get to the work of one job role with no instruction. Today the first page is a list of eleven users with role codes.

## Read first

- `plans/role-pilot/reference/screen-standard.md` and `plans/role-pilot/reference/decisions.md`, D-1.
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

(none yet)

## Resume notes

(none)
