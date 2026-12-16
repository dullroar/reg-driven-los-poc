## Stop treating regulations as the reporting tail

- **Key takeaway:** Regulation-Driven Development (RDD) flips regulated system builds by turning external obligations into Day-1 requirements before kickoff.
- Grounded in two December 2026 articles: [*Why I Have Learned to Love "The Regs"*](https://www.linkedin.com/pulse/why-i-have-learned-love-regs-jim-lehmer-t6qhc/) and [*Getting Specs From "The Regs"*](https://www.linkedin.com/pulse/getting-specs-from-regs-jim-lehmer-lenjc/).
- Fictional lender: **Demonstration Farm Credit, ACA** (Farm Credit System, regulated by the FCA). Fictional data only; not legal advice.

## The "80% done with 80% left to go" trap

- **Key takeaway:** Deferring regulatory decisions during "happy-path" design forces expensive late-stage rewrites and leaves exam gaps hidden until go-live.
- Teams map streamlined workflows first and push HMDA, TRID clocks, Flood notices, Borrower Rights, and past MRAs to "Phase 2" or reporting.
- Right before launch, missing applicability data, calendar-vs-business-day bugs, and disclosure gaps stall delivery.
- Every project pays vendors again to rediscover the same federal regulations.

## Don't say "Regulations." Say "Requirements."

- **Key takeaway:** External regulations are stable, plain-sight specifications—and past exam MRAs are ready-made acceptance test cases that define "Done."
- Regulations already specify required data elements, formats, clocks, hard stops, notices, separation of duties, and retention schedules.
- Clearing the regulatory floor on Day 1 frees teams to focus on borrower experience and credit quality instead of compliance retrofits.

## The four-piece RDD proof suite

- **Key takeaway:** Four linked repositories prove RDD end-to-end for one fictional lender (**Demonstration Farm Credit, ACA**).
- **Primary showcase (`reg-driven-los-poc`):** Working Loan Origination System built directly from regulatory requirements.
- **Methodology (`rdd-playbook`):** Eight-phase build order, 9-state result vocabulary, templates, and lessons learned.
- **Shared baseline (`rdd-foundation`):** Pinned federal authorities, annual reference tables, and 25 fictional lender policy decisions (D01–D25).
- **Independent reviewer (`compliance_poc`):** Deterministic second-line compliance review across 18 regulatory domains plus cross-domain policy audit.

## Primary showcase: from 225 reg items to a working LOS

- **Key takeaway:** Starting from a 225-item inventory derived directly from federal rules, we built a working 11-role LOS before holding a single requirements interview.
- **240 structured requirements** (213 built, 27 explicitly deferred with documented reasons) driving **22 applicability rules, 45 computable clocks, and 21 notice templates**.
- **11 operational roles**, **29 realistic applications**, **7 browser-verified job aids**, **70 end-to-end lifecycle test cases**, and **5,200+ automated checks**.
- Explicit deferrals give leadership a real denominator—no hidden "80% done" blind spots.

## Demo moment 1: hard-stop controls prevent exam findings

- **Key takeaway:** Instead of catching errors months later in QC, the LOS enforces mandatory legal gates and data firewalls inside daily workflows.
- **Fee gate (`G-01`):** Physically stops a Loan Officer from charging an appraisal fee before Loan Estimate delivery and intent to proceed.
- **Closing gate (`G-05`):** Holds closing when required flood notices, borrower-rights notices, or Closing Disclosure waiting periods remain open.
- **Data firewall (`MI-2`):** Segregates Voluntary Monitoring Information from credit decisioning with an immutable access log of every read and refused attempt.

## Demo moment 2: three-click examiner lineage

- **Key takeaway:** Any compliance determination on screen traces in three clicks back to loan facts, dated thresholds, automated tests, and the exact paragraph of law.
- Examiner opens booked loan `A-2027-0014` → clicks rule determination (`AR-05`) → opens **Lineage** → inspects facts, dated parameter, rule text, tests, and `12 CFR 1026.35`.
- Examiners read every record and change no credit data—turning days of spreadsheet assembly into seconds of direct inspection.

## Supporting proof: independent second-line review

- **Key takeaway:** An independent reviewer (`compliance_poc`) checks loan files across 18 domains plus cross-domain audit where **code decides and AI only explains**.
- **387 traced requirements** (340 quotes verified verbatim against pinned statutes and regulations) evaluated deterministically.
- **Two audiences from one verified record:** a plain-language **Loan Officer Action Sheet** (*Get / Do / With others*—never asking borrowers to fix bank mistakes) and concise **Examiner Findings** citing exact CFR/U.S.C. paragraphs.
- AI is restricted to short, guard-checked summaries and replaced automatically by code if it invents any fact or citation.

## Why "Compliant" is the wrong word (the audit lesson)

- **Key takeaway:** Even when 100% of automated checks were green, an independent read-the-law-first audit caught **65 wrong answers** across 18 domains.
- Zero domains passed clean: the December 2026 audit surfaced **65 wrong answers, 65 omitted duties, and 146 wording/citation faults**—each converted into a permanent regression test.
- Binary "Compliant / Non-Compliant" banners hide missing evidence, future deadlines, and unknown coverage.
- Replace green lights with nine explicit states: *Satisfied, Not yet due, Evidence missing, Coverage not known, Policy exception, Regulatory failure, Review required, Not applicable, Not run*.

## One shared baseline: separating law from lender policy

- **Key takeaway:** Running two independent builds on the same loan caught real date and threshold bugs—leading to one shared library (`rdd-foundation`) separating law from policy.
- **Binding legal floor:** Pinned federal text and official interpretations cannot be weakened by institution policy.
- **Dated reference tables:** Annual FHFA limits and FFIEC APOR rates apply only inside verified date windows; missing future data holds instead of silently passing.
- **Policy is not evidence:** Setting a 10-day internal flood-notice target (Decision D11) does not prove a borrower actually received the notice.

## Walking into vendor kickoff ready to decide

- **Key takeaway:** The real business output of RDD is a kickoff package of pinned specs, executable tests, and **150 open questions pre-sorted for Institution, Counsel, and Vendor**.
- Replaces months of paid vendor "discovery" with a Day-1 decision agenda.
- Every unresolved regulatory reading is tagged for **Counsel**; every internal operating standard for **Institution**; every system behavior for **Vendor**.
- Prospective vendors can run the executable test suite before contract signature.

## Recommended next step: a bounded 4–6 week offline pilot

- **Key takeaway:** Test RDD safely on one high-friction lending product with four named owners and let Counsel, Compliance, and Operations judge the evidence firsthand.
- **Step 1:** Charter one product line and walk the 20-minute live showcase in `reg-driven-los-poc`.
- **Step 2:** Pin applicable sources and confirm top lender policy decisions with Legal Counsel.
- **Step 3:** Encode 5–10 past MRAs as executable tests and run paired origination + independent review on synthetic files.
- **Boundaries:** Offline synthetic data only; not production software; Counsel owns all legal sign-off.

## Appendix 1 of 3: Farm Credit regulatory domains

- **ELIG — Borrower Eligibility and Scope of Financing**. Who can borrow and what financing is in scope. [Primary authority](https://www.ecfr.gov/current/title-12/part-613)
- **TERR — Chartered Territory**. Whether financing falls within chartered territory. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4070)
- **LLIM — Lending and Leasing Limit**. Limits on lending and leasing exposure. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4353)
- **BRR — Borrower Rights and Effective Interest Rate Disclosures**. Borrower rights and effective interest rate notices. [Primary authority](https://www.ecfr.gov/current/title-12/part-617)
- **CEV — Collateral Evaluation**. Collateral valuation and evaluator independence. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4260)
- **YBS — Young, Beginning, and Small Farmers and Ranchers**. Young, beginning and small producer reporting. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4165) · [FCA YBS guidance](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers)

## Appendix 2 of 3: Capital, TILA / Reg Z, and fair lending domains

- **HVCRE — High Volatility Commercial Real Estate**. Commercial real estate exposure classification. [Primary authority](https://www.ecfr.gov/current/title-12/section-628.2)
- **TILA / Reg Z — Truth in Lending Act** covers TRID, ATR/QM and HPML. [12 CFR part 1026](https://www.ecfr.gov/current/title-12/part-1026)
- **TRID — Truth in Lending Act - Real Estate Settlement Procedures Act Integrated Disclosure**. Loan Estimate and Closing Disclosure duties. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.19)
- **ATR/QM — Ability to Repay and Qualified Mortgages**. Repayment and qualified mortgage rules. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.43)
- **HPML — Higher-Priced Mortgage Loans**. Pricing triggers and related mortgage protections. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.35)
- **ECOA — Equal Credit Opportunity Act**. Credit decisions, notices and valuation copies. [Primary authority](https://www.ecfr.gov/current/title-12/part-1002) · [Valuation copies, §1002.14](https://www.ecfr.gov/current/title-12/section-1002.14)
- **VMI — Voluntary Monitoring Information**. Permissible requests for monitoring information. [Primary authority](https://www.ecfr.gov/current/title-12/section-1002.13)

## Appendix 3 of 3: Reporting, settlement, protection, and audit

- **HMDA — Home Mortgage Disclosure Act**. Mortgage data collection and reporting. [Primary authority](https://www.ecfr.gov/current/title-12/part-1003)
- **FCRA — Fair Credit Reporting Act**. Consumer report access, use and notices. [Primary authority](https://www.ecfr.gov/current/title-12/part-1022/subpart-H) · [FCRA §615](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title15-section1681m&num=0&edition=prelim)
- **E-SIGN — Electronic Signatures in Global and National Commerce Act**. Conditions for electronic records and signatures. [Primary authority](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap96-subchapI-sec7001.htm)
- **RESPA — Real Estate Settlement Procedures Act**. Settlement services and related disclosures. [Primary authority](https://www.ecfr.gov/current/title-12/part-1024)
- **FZD — Flood Zone Determination and Flood Insurance**. Flood determinations, notices and insurance. [Primary authority](https://www.ecfr.gov/current/title-12/part-614/subpart-S)
- **MLA — Military Lending Act**. Protections for covered service members. [Primary authority](https://www.ecfr.gov/current/title-32/part-232)
- **AUD — Cross-Regime Audit** is an institution policy check, not a regulation. [Audit policy](https://github.com/dullroar/compliance_poc/blob/2878a0cb6e3abfe352712c4ed22a962b335e15ef/compliance_mcp/auditor/pack/audit-policy.yaml)
