# Executive overview: a traceable loan review

## Recommendation

Sponsor a bounded, offline pilot using synthetic cases. Assign business, compliance, legal and technical owners to inspect the remaining comparisons and source assumptions before deciding on real use. This proof of concept is not a legal certification, a filing system or an automated credit decision.

## The lender story

A fictional rural home purchase moves through application, valuation, decision, closing and booking. Regulation-driven development (RDD) connects a recorded fact to an authority, a test and a code-owned decision that a person can review. The Farm Credit Administration (FCA) regulates the Farm Credit System (FCS). The loan officer sees actions and next steps; the examiner sees findings, citations and evidence. The independent review does not change the operational decision or a loan gate.

The rate-set date and fixed loan terms select a comparable average prime offer rate (APOR). The difference between annual percentage rate (APR) and APOR goes to the Higher-Priced Mortgage Loans rule in [12 CFR 1026.35](https://www.ecfr.gov/current/title-12/section-1026.35). LOS computes the spread in [pricing.py](../src/los/services/pricing.py) and records its AR-05 determination; [the threshold tests](../tests/rules/test_ar05.py) check equality and values below it. [The March witness](../test-cases/results/cycle-11-march-booked.md) records the independent `HPML-SPREAD` result and the test evidence. The evidence remains inspectable; agreement is not legal approval.

## An evidence gap and its treatment

No published March 2027 APOR was available when the synthetic case was prepared, so the ordinary reviewer held that input. The explicit scenario carried the observed December 2026 7.280% value forward; it did not claim a March publication. With that assumption, LOS recorded `AR-05=not_hpml` and the reviewer `HPML-SPREAD=does_not_apply`. A later real observation could change the result. See [assumptions and source dates](rdd-demo-assumptions.md).

## What was measured

The March booked witness passed 141 HTTP assertions and exercised five browser roles. Both review roles shared commitments, and the review did not change the disposable database. The policy auditor reported missing agents. The separately staged [scoped witness](../test-cases/results/cycle-11-poc-summary.md) verified `HPML-SPREAD=applies` and `YBS-PERSON-BEGINNING-EXPERIENCE=eligible`; it did not prove closing gates. These are different synthetic cases, not a portfolio-wide pass. Joined evidence is synthetic; see the [cycle-11 summary](../test-cases/results/cycle-11-summary.md) after verification.

The separate [joined portfolio](../test-cases/results/cycle-11-portfolio-summary.md)
uses ordinary booking, denial, notice and counteroffer operations. It reports
native results for its evidenced domains and the remaining gaps. Its paired
review distinguishes the Regulation B intake observation from the TRID sixth-item
receipt. Both can share a calendar date.

## Directory

The 18 entries below are the sealed directory. CEV and FZD are local suite abbreviations. Each link navigates to primary authority; the dated evidence and assumptions are recorded separately in [the demonstration assumptions](rdd-demo-assumptions.md).

### ELIG

**ELIG — Borrower Eligibility and Scope of Financing**. Who can borrow and what financing is in scope. [Primary authority](https://www.ecfr.gov/current/title-12/part-613)

### TERR

**TERR — Chartered Territory**. Whether financing falls within chartered territory. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4070)

### LLIM

**LLIM — Lending and Leasing Limit**. Limits on lending and leasing exposure. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4353)

### BRR

**BRR — Borrower Rights and Effective Interest Rate Disclosures**. Borrower rights and effective interest rate notices. [Primary authority](https://www.ecfr.gov/current/title-12/part-617)

### CEV

**CEV — Collateral Evaluation**. Collateral valuation and evaluator independence. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4260)

### YBS

**YBS — Young, Beginning, and Small Farmers and Ranchers**. Young, beginning and small producer reporting. [Primary authority](https://www.ecfr.gov/current/title-12/section-614.4165) · [FCA YBS guidance](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers)

### HVCRE

**HVCRE — High Volatility Commercial Real Estate**. Commercial real estate exposure classification. [Primary authority](https://www.ecfr.gov/current/title-12/section-628.2)

### TILA / Reg Z

**TILA / Reg Z — Truth in Lending Act** is the umbrella for TRID, ATR/QM and HPML. [12 CFR part 1026](https://www.ecfr.gov/current/title-12/part-1026).

### TRID

**TRID — Truth in Lending Act - Real Estate Settlement Procedures Act Integrated Disclosure**. Loan Estimate and Closing Disclosure duties. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.19)

### ATR/QM

**ATR/QM — Ability to Repay and Qualified Mortgages**. Repayment ability and qualified mortgage conditions. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.43)

### HPML

**HPML — Higher-Priced Mortgage Loans**. Pricing triggers and related mortgage protections. [Primary authority](https://www.ecfr.gov/current/title-12/section-1026.35)

### ECOA

**ECOA — Equal Credit Opportunity Act**. Credit decisions, notices and valuation copies. [Primary authority](https://www.ecfr.gov/current/title-12/part-1002) · [Valuation copies, §1002.14](https://www.ecfr.gov/current/title-12/section-1002.14)

### VMI

**VMI — Voluntary Monitoring Information**. Permissible requests for monitoring information. [Primary authority](https://www.ecfr.gov/current/title-12/section-1002.13)

### HMDA

**HMDA — Home Mortgage Disclosure Act**. Mortgage data collection and reporting. [Primary authority](https://www.ecfr.gov/current/title-12/part-1003)

### FCRA

**FCRA — Fair Credit Reporting Act**. Consumer report access, use and notices. [Primary authority](https://www.ecfr.gov/current/title-12/part-1022/subpart-H) · [FCRA §615](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title15-section1681m&num=0&edition=prelim)

### E-SIGN

**E-SIGN — Electronic Signatures in Global and National Commerce Act**. Conditions for electronic records and signatures. [Primary authority](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap96-subchapI-sec7001.htm)

### RESPA

**RESPA — Real Estate Settlement Procedures Act**. Settlement services and related disclosures. [Primary authority](https://www.ecfr.gov/current/title-12/part-1024)

### FZD

**FZD — Flood Zone Determination and Flood Insurance**. Flood determinations, notices and insurance. [Primary authority](https://www.ecfr.gov/current/title-12/part-614/subpart-S)

### MLA

**MLA — Military Lending Act**. Protections for covered service members. [Primary authority](https://www.ecfr.gov/current/title-32/part-232)

### AUD

**AUD — Cross-Regime Audit** is an institution policy check of actual results and missing siblings, not a regulation. [Audit policy](https://github.com/dullroar/compliance_poc/blob/2878a0cb6e3abfe352712c4ed22a962b335e15ef/compliance_mcp/auditor/pack/audit-policy.yaml).

## Reproduce and check the briefing

The editable deck was generated from [the text outline](executive-briefing.md) with Pandoc 3.1.3 using `--slide-level=2` and `pptx` output. Run `python3 scripts/check_exec_brief.py` to compare each visible domain paragraph and link with the sealed directory. The checker does not replace visual inspection or validate the current legal effect of a live linked page.
