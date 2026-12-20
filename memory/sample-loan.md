---
gist: "Read me when: you need an example loan for a document, a test or a demonstration. The sample loan is application A-2026-0002 (John and Mary Smith)."
---

# The sample loan is the example loan

Use the sample loan when a document, a test or a demonstration needs one loan. Do not invent another example.

- Application number: `A-2026-0002`. John and Mary Smith buy a farm with a home for 425000.00.
- Page for people: `SAMPLE_LOAN.md` in the root. It links to the narrative of the Compliance repository.
- Steps that make the loan: `data/demo/portfolio/20-sample-loan.json`. Test: `tests/demo/test_sample_loan.py`.
- Images: the walk `docs/job-aids/walks/sample-loan.json` makes `docs/job-aids/images/sample-loan/`.

Rules that keep it stable:

- Keep the first step of the loan in 2026. The product gives numbers by year, so no number of 2027 changes.
- The loan is in closing preparation on the demonstration date, and the flood insurance is open. A walk must not change it: other walks and the page read it.
- Make images on Linux. The images in the repository come from Linux.
- The Compliance repository holds copies of the images in `assets/sample-loan/`. Copy them again after a change.
