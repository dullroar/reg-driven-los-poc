---
id: d04-scorecard
spec_ids: ["3.11", "023", "042", "IC-1", "199", "173"]
kind: gap
status: applied
---
## What the specification says

Section 3.11 describes the credit decision and its adverse reasons. The reasons are specific and ranked. "Failed to score" is not a reason. Requirement 042 asks for a risk rating and a supporting analysis. IC-1 gives the decision to a user with delegated authority. Section 4 says that `DenialReason` is an internal set that holds seven codes or more, with a link to the key factors of the FCRA.

## The problem

The specification has no scored decision. It does not say who may decide with a score, which score counts, which reasons a scored denial gives, or where the analysis of a judgmental decision is.

## What this step did (the working assumption, the more restrictive reading)

The institution decision P-15 gives the parameters. This step built these rules:

- A scored recommendation is not a decision. A user with delegated authority records each decision. IC-1, IC-2, CD-1 and gate G-03 do not change.
- The scorecard gives `approve`, `refer`, `decline` or `not_scored`. The lowest score of the borrowers decides. A borrower is a party with a borrower role or a primary liability.
- The total amount of all credit requests of the application counts against the limit. Thus a large loan in parts is not scored. Debt that the borrowers already owe does not count against this limit. It counts for the delegated authority, as before.
- Only a score of the score model and version of the bureau parameters counts. The limits of P-15 have no meaning for another model. The latest report that has such a score counts. The step sets no maximum age of a report.
- A `scored` decision is `approve` or `deny`, equal to the recommendation. A reduced approval and a counteroffer are `judgmental`.
- A scored denial gives only reasons of the lowest score. If two borrowers have the same lowest score, the first one gives the reasons.
- Each key factor of the bureau is a code of `DenialReason` with the same words. The step added these codes. One general code, such as "Credit history", is not specific. The step set no HMDA code and no sample form words for the new codes.
- A scored decision names the reports that the scorecard read as used in the decision.
- A decision has a basis, `scored` or `judgmental`, and can have a credit narrative. The analyst can write the narrative before the decision. An absent narrative does not block a decision.
- The narrative before the decision is an attribute of the application with the class `D`, so that the generic fact operation can not write it. Its source is thus `system_derived`, although a person wrote the text.

## Proposed change to the specification

- Add a scored path to section 3.11: the recommendation, the basis of a decision, the score that counts and its maximum age.
- Add `decision_basis` and `credit_narrative` to the credit decision, with requirement 042.
- Say that each key factor that the lender relies on has its own `DenialReason` code, with its HMDA code and its sample form words.
- Give a way to keep a draft text of a person that only one operation can write.

## Resolution

Applied in revision 3, as a working answer of the institution (P-15). Section 3.11, the new attributes and "Scored path". Section 4, `DenialReason`. See `s01-spec-revision-3-code-followups`, items 6 and 7.

The follow-up adds the demo reason mapping for all nine synthetic score factors. N-01 keeps the specific words of each actual adopted reason. The HMDA register reports only the actual ranked decision for the credit request and keeps the mapping version with the evidence. It does not treat a bureau factor as a decision reason merely because the bureau sent it. A legacy reason too broad to choose the correct FIG category or specific Other text remains for review.

The pre-decision draft is human evidence. It keeps `staff_observed` and the authenticated writer in `collected_by`. A decision that inherits the draft keeps its writer. If the decider supplies new text, that text records the decider. Older draft facts and their historical source stay unchanged.

The institution has not set a maximum age of a credit report for a score. The specification marks it open. Owner to decide, if the owner wants a limit.
