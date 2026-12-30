# Regulation-Driven Loan Origination System (Primary RDD Showcase)

A working demonstration of a Loan Origination System (LOS) built directly from federal lending regulations for a fictional Farm Credit System direct lender (**Demonstration Farm Credit, ACA**). Instead of designing screens first and bolting compliance on at the end, the data model, business rules, hard-stop controls, legal deadlines, notices, and screens all flow from one regulation-derived specification.

**This demonstration is not legal advice.** All data is fictional. No lawyer and no compliance officer reviewed the specification or the working assumptions made in place of an institution. The demonstration has no authentication or tax ID encryption; keep it on your own computer.

## Why we are here

Large system implementations in heavily regulated industries almost always follow the same script: teams spend months designing the happy golden path, defer the hard regulatory rules, and arrive near go-live "80% complete with 80% left to go."

Regulation-Driven Development (RDD) flips the order. Treat external regulations—and past exam findings (MRAs)—as stable, plain-sight **requirements** from day one. This suite grew out of two LinkedIn articles and an initial 225-item requirements inventory:

- **Article 1:** [Why I Have Learned to Love "The Regs"](https://www.linkedin.com/pulse/why-i-have-learned-love-regs-jim-lehmer-t6qhc/) — *"Don't say 'Regulations' anymore. Say 'Requirements.'"*
- **Article 2:** [Getting Specs From "The Regs"](https://www.linkedin.com/pulse/getting-specs-from-regs-jim-lehmer-lenjc/) — Deriving 225 initial LOS requirements across 15 business capabilities before kickoff.
- **Origin Gist:** [Initial 225-Item Regulatory Requirements Inventory](https://gist.github.com/dullroar/52eb08c42e9eead4e39e08e4fe37d2dd)

## The four-repository RDD suite

| Repository | Role in the Suite | Start Here If You Want To… |
| --- | --- | --- |
| **[reg-driven-los-poc](https://github.com/dullroar/reg-driven-los-poc)** *(You are here — Primary Showcase)* | Working Loan Origination System built from regulatory requirements | See RDD working end-to-end across 11 lending roles, screens, hard-stop controls, and audit trails |
| **[rdd-playbook](https://github.com/dullroar/rdd-playbook)** | The methodology, templates, and lessons learned | Understand the business case, build order, result vocabulary, and how to run RDD on a real program |
| **[rdd-foundation](https://github.com/dullroar/rdd-foundation)** | Shared library of pinned regulatory texts and lender policy decisions | See how law, official interpretations, and institution policy stay separated and dated |
| **[compliance_poc](https://github.com/dullroar/compliance_poc)** | Independent compliance reviewer across 18 regulatory domains | See how deterministic rules, adversarial audits, and two-audience reports catch silent compliance gaps |

## What this showcase proves

- **From regulatory text to working software:** The initial 225-item inventory expanded into **240 structured requirements** (213 built, 27 explicitly deferred with documented reasons), driving **22 applicability rules, 45 computable deadlines, and 18 notice duties (21 templates)**. The [API](docs/api.md) exposes **231 operations**. The screens use **156** of them. See the [verification history](docs/what-this-proves.md) for the scope of the tests.
- **Built for real operational roles:** Switch cleanly across **11 lending roles** (Loan Officer, Customer Service Representative, Credit Analyst, Appraiser, Compliance Specialist, Examiner, Approver, Closer, Funding roles, and Administrator) over **30 fictional applications** from inquiry to booked loan or denial, backed by **7 browser-verified illustrated job aids**.
- **Hard-stop controls that prevent exam findings in real time:** Gates refuse unlawful actions (such as charging an appraisal fee before Loan Estimate delivery and intent to proceed, or closing with unmet flood, borrower-rights, or Closing Disclosure waits). Voluntary Monitoring Information is strictly firewalled from credit decisioning, with an immutable access log of every read and refused attempt.
- **Three-click examiner lineage:** Follow any compliance determination on screen directly to its underlying loan facts, dated threshold, rule version, automated test, and governing regulatory citation.
- **Paired independent second-line review:** From any credit request, staff or examiners can trigger a read-only independent review against the shared [rdd-foundation](https://github.com/dullroar/rdd-foundation) baseline via [compliance_poc](https://github.com/dullroar/compliance_poc)—exposing evidence gaps and cross-domain checks without altering the operational loan record.

```mermaid
sequenceDiagram
    participant Officer as Loan officer or examiner
    participant LOS as Loan Origination System (LOS)
    participant Review as Independent Compliance Reviewer
    Officer->>LOS: Request review of selected application
    LOS->>Review: Bounded evidence + shared Foundation release
    Review-->>LOS: Role-specific actions or findings + citations
    LOS-->>Officer: Inspectable results and evidence limits
```

## What this showcase does not prove

- **Not legally validated:** Every legal reading and lender working assumption requires review by your institution's counsel and compliance leadership.
- **Not production-ready:** No authentication, tax ID encryption, credit bureau/vendor integrations, loan servicing, general ledger, or regulatory filing submission. Modeled Loan Estimate and Closing Disclosure outputs use a demonstration layout, and HMDA/YBS reports remain drafts.
- **Scoped to origination:** OFAC, SAFE Act licensing, SCRA, and state-specific lending laws are explicitly left outside this demonstration.

See [What this proof of concept proves, and what it does not](docs/what-this-proves.md) for full measurements and boundaries.

## Where to go next

| If you are… | Read or try this next |
| --- | --- |
| **An executive or sponsor** | [Executive overview](docs/executive-overview.md), [editable briefing deck](docs/executive-briefing.pptx), and [accessible slide outline](docs/executive-briefing.md) |
| **A business, ops, or compliance leader** | [20-minute guided tour](docs/demo-script.md), [role-based job aids](docs/job-aids/README.md), and [the sample loan in each job role](SAMPLE_LOAN.md) |
| **An examiner or auditor** | [What this proves](docs/what-this-proves.md), [regulatory reporting boundaries](docs/regulatory-reporting.md), and the [shared 18-domain authority directory](https://github.com/dullroar/rdd-foundation/blob/main/docs/coverage.md) |
| **A business analyst or product lead** | [Regulatory specification](docs/spec/regulation-driven-loan-origination-requirements.md) and [glossary](docs/glossary.md) |
| **A developer or technical evaluator** | **[GETTING_STARTED.md](GETTING_STARTED.md)** (Docker launch, local Python/API setup, tests, repository map, and paired reviewer setup) and the [7-page technical walkthrough](docs/walkthrough/README.md) |

> *Note on domain counts:* The live LOS compliance dashboard organizes active origination rules into **15 operational views**; the broader suite standardizes on **18 regulatory domains** plus a **Cross-Domain Policy Audit** in [rdd-foundation](https://github.com/dullroar/rdd-foundation) (summarized in the appendix of [docs/executive-overview.md](docs/executive-overview.md)). See [docs/regulatory-reporting.md](docs/regulatory-reporting.md) for how they map.

## License

MIT. See [LICENSE](./LICENSE).
