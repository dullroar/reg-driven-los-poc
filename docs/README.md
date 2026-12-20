# Documents

This folder holds documents for humans: design notes, references and guides.
Edit this index by hand. Add one line each time you add a file.

| File | What it is for |
| --- | --- |
| [executive-overview.md](./executive-overview.md) | Executive story, evidence limits, pilot decision and authority directory. |
| [executive-briefing.pptx](./executive-briefing.pptx) | Editable executive slide deck with visible authority links. |
| [executive-briefing.md](./executive-briefing.md) | Accessible text outline in slide order. |
| [architecture.md](./architecture.md) | The design as built: the layers, the fact pattern, the catalog, the plug-in by decorator, the operations and the request path of one act. |
| [extending.md](./extending.md) | For a team that builds a real system: what to replace first, where the seam is, and recipes to add an attribute, a rule, a deadline, a notice, a gate, an operation, a screen or a parameter. |
| [api.md](./api.md) | The product with no screens: what an operation is, how to call it, how values travel, the errors, and the table of operations. |
| [data-dictionary.md](./data-dictionary.md) | Each table of the database: its columns, types, keys and meaning. Made by `python3 scripts/gen_data_dictionary.py`. |
| [glossary.md](./glossary.md) | The terms that the screens and the job aids use, with the meaning of each one. |
| [what-this-proves.md](./what-this-proves.md) | For a person who decides about more money: the claim, the proof with numbers, the limits, the next work and what the project refused to build. |
| [run-with-docker.md](./run-with-docker.md) | For a tester: start, end and reset the demonstration with Docker. |
| [job-aids/](./job-aids/README.md) | One job aid for each job role and one for the other roles, with the images and the browser walks that make them. |
| [regulatory-reporting.md](./regulatory-reporting.md) | The two report families, their boundaries and recipients, and the examiner evidence for the 15 live regimes. |
| [rdd-acceptance.md](./rdd-acceptance.md) | Dated local acceptance evidence, authority-link observations and release limits. |
| [rdd-demo-assumptions.md](./rdd-demo-assumptions.md) | Source citations, decisions and evidence limits for the joined origination and Compliance demonstration. |
| [mapping/](./mapping/README.md) | Recorded sources and limitations for the independent review input. |
| [rdd-issues.md](./rdd-issues.md) | Disposition, source revision and remaining work for each LOS issue in the frozen inventory. |
| [openapi.json](./openapi.json) | The OpenAPI description of the API, which the Swagger page `/api/docs` shows. Made by `scripts/gen_api_docs.py`. |
| [../SAMPLE_LOAN.md](../SAMPLE_LOAN.md) | The sample loan `A-2026-0002`: its facts, its source in the Compliance repository, and its screens in each job role. |
| [demo-script.md](./demo-script.md) | A 20-minute tour of the demonstration portfolio: who you are, where to go, what to point at. |
| [walkthrough/](./walkthrough/README.md) | Seven pages that follow a regulation to code, a test and a screen. |
| [traceability.md](./traceability.md) | Each specification ID with its code and its tests. Made by `python3 scripts/trace.py matrix`. |
| [batch-waves.md](./batch-waves.md) | How the batch tool works and what its four waves made and cost in this plan. |
| [institution/](./institution/decisions.md) | The working answers to the questions that the specification leaves to the institution. |
| [spec/](./spec/regulation-driven-loan-origination-requirements.md) | The regulation-driven specification of the loan origination system. `gist-sync.json` records its last copy to or from the public gist. The folder `spec/issues/` holds one file for each issue found in the specification. |
| [prit.md](./prit.md) | The `/prit` skill: commit check, push, PR, merge and cleanup in five scripts. |
| [ralph-looper.md](./ralph-looper.md) | How agents run a plan with the `ralph-looper` tool. |
| [plan-preflight.md](./plan-preflight.md) | How to run the plan preflight checker on one plan or on all plans. |
| [routing.md](./routing.md) | Which executor does which kind of work. |
