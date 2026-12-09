# Glossary terms (step `r04-glossary-terms`)

## Status

The step added 101 terms to `data/reference/terms.csv` and made `docs/glossary.md` again. No existing row changed.
No lawyer reviewed these meanings. Nothing here is legal advice.

## Sources of the meanings

"Spec" is `docs/spec/regulation-driven-loan-origination-requirements.md`.
"General" means that no source in the repository defines the term. The meaning is the common meaning of the words. A person who knows the subject must confirm it.

| Terms | Source |
| --- | --- |
| BD-G, BD-P | Spec 7.1 |
| CD | Spec 7.1, and the notice ID N-08-CD |
| CD-1 | Spec 4 (CD-1) |
| DT-1, indeterminate, Not determined | Spec 3.9 (DT-1) |
| Regime A, Regime B, Regime C | Spec 5, AR-06 |
| Attention, Does not apply, In compliance, Out of compliance | Spec section on compliance marks, and `screen-standard.md` section 5 |
| Legal requirement, Election, Derived, Internal | Spec table of classes; `src/los/web/forms.py`; `src/los/operations/why.py` |
| Checked in the regulation, Choice of the project, Not settled, Mark (parameter) | `src/los/web/routes/admin.py` |
| Decision (parameter) | The column `decision` of `data/reference/parameters/` and the parameter pages |
| designated loan, SFHA | Spec 5, AR-16 |
| NFIP, SFHDF | Spec AR-16 and notice N-06; the long names are general |
| value basis, As is, As completed, As stabilized | Spec 3.5, `code_sets.csv`; the three meanings are general |
| sales comparison approach, income approach, cost approach | Spec 3.5 names the codes; the meanings are general |
| credential, credential issuer, Qualified internal, target value | Spec 3.5; the appraiser screen |
| relied-on valuation | `attributes.csv` (`relied_on_for_decision`); spec 7.4 |
| duty pair | Spec 10 (IC-2); `PAIRS` in `src/los/web/routes/decision.py` |
| decision basis | `attributes.d/d04-scorecard.csv` |
| existing exposure | `attributes.d/a09-rules-base.csv`; spec 3.14 |
| eligibility class, scope of financing | Spec 5, AR-10 and AR-11 |
| escalation task, closed as incomplete | `src/los/services/daily.py` |
| cure days, respond by | `src/los/notices/content.py` and `render.py`; spec DL-09a |
| Funded | `src/los/workflow/closing.py` |
| tolerance bucket | Spec 3.7; `code_sets.csv` |
| private policy basis | Spec 3.12; `attributes.csv` |
| risk rating scale | `src/los/workflow/decision.py` |
| CECL segment, Call Report, general ledger account, risk weight, accrual basis | `attributes.csv`; spec 3.13 and G-07; the closing screens |
| payee verification, mortgagee clause | `attributes.csv`; spec 3.12 and 3.13; the mortgagee clause meaning is general |
| collateral link | Spec 3, entity diagram |
| construction method, dwelling units, legal description | `code_sets.csv`; the appraiser screen; general |
| data snapshot, template version, fingerprint of the text, notice recipient of the application | The notice and application screens |
| evaluated at, older versions, rule version, trigger event, met by | The determination, compliance file and deadline screens |
| underwriting standard, measured value, threshold | Spec 3.11; the decision screen |
| rate spread | `attributes.csv` (the APR minus the APOR) |
| requirement number | The fact and "why" screens |
| to verify | `src/los/web/templates/reports/index.html`; `regimes.csv` |
| Regulation B, Regulation C, Regulation Z, Reg B, Reg Z | Spec and `regimes.csv` |
| ADC, AVM, PACE, GIIN, EIN, ITIN, SSN, FIPS code | Labels in `data/reference/`; the long names are general |
| ACA, LLC, HTML, SOFR, U.S.C. | Spec, job aids and reference data; the long names are general |
| USPAP, LTV, debt service coverage, LEI, CECL | General. The spec names USPAP, LTV, debt service coverage and CECL, but does not define them. It does not name LEI |

## Meanings that this step corrected

| Term | Draft meaning | Correction |
| --- | --- | --- |
| Election | A field that is there because the institution chose an option. | Wrong. The screens show "Election" for class E. The spec says that class E is Evidence. |
| escalation task | A task when work needs a second person. | The daily job opens it for a legal deadline on the day that it is due. |
| CD-1 | The rule for an exception to an underwriting standard. | The rule demands a record of compliance with the standards, or of compensating factors, for each loan. |
| Out of compliance | A duty of the regime is not met. | A missed legal deadline, or a gate that was passed with a condition not met. |
| In compliance | No problem in the regime. | Also says that the regime applies. |
| decision basis | The scorecard or the analysis of a person. | Names the two values, "Scored" and "Judgmental". |
| Decision (parameter) | The decision of the institution behind a parameter. | The column holds the ID of that decision. |
| requirement number | A number in brackets next to a field. | The screens show no brackets. The number is a link. |
| credential | The licence or certificate of an evaluator. | It can also be a qualified internal position. |
| scope of financing | How much and for what purpose. | The limits on what the institution can finance. The lending limit is a different rule. |
| closed as incomplete | The lender closed it because items stayed missing. | The daily job closes it after the period ends. |
| Funded | After a disbursement is released. | After the first release. |
| designated loan | A loan secured by a building. | Uses the spec test: the area, and NFIP insurance in the community. |
| BD-P | No screen name. | The screens show "Specific business days". |

## Rows to confirm from step r03

Checked against the spec, the reference data or the code:

- Election, Decision (parameter) and decision basis.
- Qualified internal, target value and private policy basis.
- Funded, escalation task and closed as incomplete.
- Existing exposure, scope of financing and cure days.
- Tolerance bucket, met by and risk weight.

These meanings are still general, wholly or in part (see the table of sources):

- USPAP, LTV, debt service coverage and NFIP.
- LEI, CECL and Call Report.
- The value bases and the approaches.

## Points for a later step

This step does not change the product. These points are outside its `touches`.

- The screens show "Election" for class E. The spec names that class "Evidence". `screen-standard.md` section 3 also says "Election".
- The deadline panel shows "Specific business days". The spec says "precise business day".
