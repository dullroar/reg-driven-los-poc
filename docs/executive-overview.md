# Executive Overview: Proving Regulation-Driven Development

## The problem every regulated institution knows too well

If you have ever sponsored a core system replacement or loan origination modernization in a heavily regulated industry, you already know how the movie ends.

The project kicks off with energy and "blue-sky" design workshops. Teams spend months mapping the happy golden path—streamlined intake, clean dashboards, modern workflows. Whenever someone raises a messy regulatory requirement—HMDA data dependencies, TRID business-day clocks, Flood Insurance notice timing, Borrower Rights, HVCRE capital classification, or last year's examiner MRA—the room nods and puts it in the parking lot for "Phase 2" or "the reporting layer."

Nine months later, the project dashboard turns amber, then red. The system is **"80% complete with 80% left to go."** The data model lacks fields needed to determine whether a regulation even applies. Deadlines were coded on calendar days instead of Regulation Z business days. Disclosures lack the underlying facts they must print. Now the project burns its budget retrofitting compliance onto a foundation never built to carry it—and examiners still find gaps after go-live.

## The reframe: don't say "Regulations" anymore—say "Requirements"

Regulation-Driven Development (RDD) starts from one pragmatic observation: **the regulations are not the reporting tail wagging the project dog. They are the cleanest, most stable requirements document you will ever get.**

External regulations sit in plain sight. They specify data elements, formats, clocks, decision boundaries, required notices, separation of duties, and retention rules. Past Matters Requiring Attention (MRAs) are ready-made acceptance test cases that tell you exactly what "Done" looks like.

This four-repository suite grew out of two LinkedIn articles and an initial 225-item requirements inventory:

- **Article 1:** [Why I Have Learned to Love "The Regs"](https://www.linkedin.com/pulse/why-i-have-learned-love-regs-jim-lehmer-t6qhc/) — *"Don't say 'Regulations' anymore. Say 'Requirements.'"*
- **Article 2:** [Getting Specs From "The Regs"](https://www.linkedin.com/pulse/getting-specs-from-regs-jim-lehmer-lenjc/) — Deriving 225 initial LOS requirements across 15 business capabilities before kickoff.
- **Origin Gist:** [Initial 225-Item Regulatory Requirements Inventory](https://gist.github.com/dullroar/52eb08c42e9eead4e39e08e4fe37d2dd)

RDD changes the order of work: pin exact dated regulatory text first; derive core data, rules, deadlines, controls, notices, and tests before kickoff; separate law from institution policy; and keep every compliance decision deterministic—code decides, and AI only assists with drafting and plain-language summaries inside strict guardrails.

## What this four-repository suite proves

To test whether RDD works beyond theory, we built a public, four-repository demonstration suite for a fictional Farm Credit System direct lender (**Demonstration Farm Credit, ACA**), regulated by the Farm Credit Administration (FCA), using fictional data only.

### 1. Primary showcase: from 225 reg-derived items to a working LOS (`reg-driven-los-poc`)

Starting from the 225-item inventory across 15 business capabilities, we expanded it into a formal specification and built a working Loan Origination System directly from it:

- **Honest scope and denominator:** **240 specification requirements** (213 built, 27 explicitly deferred with documented reasons), driving **22 applicability rules, 45 computable legal and internal deadlines, and 18 notice duties (21 templates)**. The [API](./api.md) exposes **231 operations**. The screens use **156** of them.
- **Built for real operational roles:** **11 distinct lending roles** (Loan Officer, Customer Service Representative, Credit Analyst, Appraiser, Compliance Specialist, Examiner, Approver, Closer, Funding roles, and Administrator) across **30 fictional applications**, backed by **7 browser-verified illustrated job aids**, **70 end-to-end lifecycle test cases**, and **5,200+ automated checks**.
- **Hard-stop controls that prevent exam findings in real time:** The system blocks charging an appraisal fee before Loan Estimate delivery and intent to proceed; holds closing when flood, borrower-rights, or Closing Disclosure waits remain open; and firewalls Voluntary Monitoring Information from credit decisioning with an immutable access log of every read and refused attempt.
- **Three-click examiner lineage:** Any compliance determination on screen traces directly to its underlying loan facts, dated threshold, rule version, automated test, and governing paragraph of federal law.

### 2. Supporting proof: independent second-line review and the "green-light trap" (`compliance_poc`)

To prove RDD for second-line compliance and examination readiness, [compliance_poc](https://github.com/dullroar/compliance_poc) independently evaluates loan files across **18 regulatory domains plus a Cross-Domain Policy Audit** (**387 traced requirements**, including 340 verified verbatim against pinned statutes and regulations):

- **Code decides; AI only explains:** Deterministic evaluators decide every rule outcome. AI is walled off to short, guard-checked summaries (at most 80 words per domain), falling back automatically to code-written prose if it invents any number, date, or uncited rule.
- **Two audiences from one verified record:** Every review outputs a plain-language **Loan Officer Action Sheet** (*Get / Do / With others*—never asking a borrower to fix an internal bank error) alongside concise **Examiner Findings** citing exact CFR/U.S.C. paragraphs.
- **Catching silent defects early:** After every quote check and trace check passed across all 18 domains in December 2026, an independent read-the-law-first audit probed the rules—and **zero domains passed clean**, uncovering **65 wrong answers, 65 omitted duties, and 146 wording or citation faults**, each turned into a permanent regression test.
- **Day-1 kickoff readiness:** Produced **150 open questions** pre-sorted by decision owner (**Institution**, **Counsel**, or **Vendor**), replacing months of paid vendor "discovery" with a structured Day-1 agenda.

### 3. Shared baseline and repeatable method (`rdd-foundation` and `rdd-playbook`)

When the origination system and the independent reviewer evaluated the exact same synthetic loan facts, **they disagreed**—exposing subtle date-dependent threshold bugs, rounding edge cases, and missing future-dated benchmark evidence (such as a March 2027 APOR observation that was not yet published, which the reviewer rightly held instead of silently passing; see [assumptions and source dates](rdd-demo-assumptions.md)). That led to two shared assets:

- **[rdd-foundation](https://github.com/dullroar/rdd-foundation):** Pins dated legal authorities, annual reference tables (FHFA loan limits, FFIEC APOR benchmarks), and **25 documented lender policy decisions (D01–D25)** in one shared release—enforcing that institution policy may tighten a federal floor, never weaken it, and that a policy setting is never proof that an event occurred.
- **[rdd-playbook](https://github.com/dullroar/rdd-playbook):** Captures the 8-phase build order ("we built in the wrong order so your team doesn't have to"), a **9-state Result Vocabulary** replacing binary "Compliant / Non-Compliant" banners, and transparent delivery economics.

## Honest boundaries: what this does not prove

- **No legal validation:** No lawyer or compliance officer reviewed these specifications, working assumptions, or demonstrations. Counsel must confirm every reading before production reliance.
- **Not production software:** All data is fictional. Authentication, encryption, credit bureau and vendor integrations, loan servicing, general ledger posting, and regulatory filing submissions (HMDA and YBS remain drafts) are excluded.
- **Scoped to origination:** OFAC, SAFE Act licensing, SCRA, and state-specific lending laws remain outside this demonstration.

## Recommended next step for leadership

Sponsor a **bounded, 4–6 week offline RDD pilot** on one high-friction lending product using synthetic cases:

1. Assign four named owners: Operations/Lending, Compliance, Legal Counsel, and IT/Delivery.
2. Walk the [20-minute live showcase](demo-script.md) as a Loan Officer, Compliance Specialist, and Examiner.
3. Review a focused slice of the open questions and lender policy decisions with Counsel, test the rules against 5–10 past MRAs, and use the verified specification and acceptance tests to anchor your next vendor RFP or modernization charter.

---

## Appendix: Canonical 18-Domain Authority Directory

The 18 regulatory domains below (plus TILA / Reg Z as an umbrella and AUD as a separate institution policy audit) form the shared directory across all four repositories. CEV and FZD are suite abbreviations. Each link points to primary authority; dated evidence and demonstration assumptions are recorded separately in [the demonstration assumptions](rdd-demo-assumptions.md).

- **ELIG — Borrower Eligibility and Scope of Financing**. Who can borrow and what financing is in scope. [Primary authority](https://www.ecfr.gov/current/title-12/part-613)
- **TERR — Chartered Territory**. Whether financing falls within chartered territory. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4070)
- **LLIM — Lending and Leasing Limit**. Limits on lending and leasing exposure. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4353)
- **BRR — Borrower Rights and Effective Interest Rate Disclosures**. Borrower rights and effective interest rate notices. [Primary authority](https://www.ecfr.gov/current/title-12/part-617)
- **CEV — Collateral Evaluation**. Collateral valuation and evaluator independence. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4260)
- **YBS — Young, Beginning, and Small Farmers and Ranchers**. Young, beginning and small producer reporting. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4165) · [FCA YBS guidance](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers)
- **HVCRE — High Volatility Commercial Real Estate**. Commercial real estate exposure classification. [Primary authority](https://www.ecfr.gov/current/title-12/section-628.2)
- **TILA / Reg Z — Truth in Lending Act** is the umbrella for TRID, ATR/QM and HPML. [12 CFR part 1026](https://www.ecfr.gov/current/title-12/part-1026)
- **TRID — Truth in Lending Act - Real Estate Settlement Procedures Act Integrated Disclosure**. Loan Estimate and Closing Disclosure duties. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.19)
- **ATR/QM — Ability to Repay and Qualified Mortgages**. Repayment ability and qualified mortgage conditions. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.43)
- **HPML — Higher-Priced Mortgage Loans**. Pricing triggers and related mortgage protections. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.35)
- **ECOA — Equal Credit Opportunity Act**. Credit decisions, notices and valuation copies. [Primary authority](https://www.ecfr.gov/current/title-12/part-1002) · [Valuation copies, §1002.14](https://www.ecfr.gov/current/title-12/section-1002.14)
- **VMI — Voluntary Monitoring Information**. Permissible requests for monitoring information. [Primary authority](https://www.ecfr.gov/current/title-12/section-1002.13)
- **HMDA — Home Mortgage Disclosure Act**. Mortgage data collection and reporting. [Primary authority](https://www.ecfr.gov/current/title-12/part-1003)
- **FCRA — Fair Credit Reporting Act**. Consumer report access, use and notices. [Primary authority](https://www.ecfr.gov/current/title-12/part-1022/subpart-H) · [FCRA §615](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title15-section1681m&num=0&edition=prelim)
- **E-SIGN — Electronic Signatures in Global and National Commerce Act**. Conditions for electronic records and signatures. [Primary authority](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap96-subchapI-sec7001.htm)
- **RESPA — Real Estate Settlement Procedures Act**. Settlement services and related disclosures. [Primary authority](https://www.ecfr.gov/current/title-12/part-1024)
- **FZD — Flood Zone Determination and Flood Insurance**. Flood determinations, notices and insurance. [Primary authority](https://www.ecfr.gov/current/title-12/part-614/subpart-S)
- **MLA — Military Lending Act**. Protections for covered service members. [Primary authority](https://www.ecfr.gov/current/title-32/part-232)
- **AUD — Cross-Regime Audit** is an institution policy check of actual results and missing siblings, not a regulation. [Audit policy](https://github.com/dullroar/compliance_poc/blob/2878a0cb6e3abfe352712c4ed22a962b335e15ef/compliance_mcp/auditor/pack/audit-policy.yaml)

## Briefing deck maintenance

The editable slide deck ([executive-briefing.pptx](executive-briefing.pptx)) is generated from [executive-briefing.md](executive-briefing.md) using Pandoc (`--slide-level=2`) and checked with `python3 scripts/check_exec_brief.py`.
