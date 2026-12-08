# Walk findings: Appraiser

The walk `docs/job-aids/walks/appraiser.json` passes. No finding stops a task.
Each finding is for step `k01-walk-findings`. Sign in as Vera Valmont (`u-appraiser`) on a new demonstration.

## F1: Empty places on the order page

- **What I did:** I opened the appraiser desk and clicked **Record the value** for "Farm real estate".
- **What I expected:** each fact with no value shows "Not recorded" (screen standard, part 3).
- **What the product did:** **Legal description**, **Acres**, **Dwelling units** and **Construction method** show an empty place.
- **Address:** `/appraiser/{valuation_id}`.
- **Probable cause:** `src/los/web/templates/appraiser/item.html` reads keys that `collateral_facts` does not have. The filter `or_not_recorded` and the filter `label` then show nothing.
- **Job aid:** "Known problem:" under "Open one order".

## F2: The appraiser cannot identify the property of the open order

- **What I did:** I opened the only order to complete.
- **What I expected:** an address or a legal description of the farm property.
- **What the product did:** the address shows "Not recorded", and there is no legal description or count of acres.
- **Address:** `/appraiser` and `/appraiser/{valuation_id}`.
- **Probable cause:** `data/demo/portfolio/03-valuation-ordered.json` records no address, legal description or acres for the collateral. The product permits the order without them.
- **Job aid:** "Known problem:" under "Open one order".

## F3: The completed order does not show all of the credential

- **What I did:** I recorded a value with the issuer `IA` and the expiry date 2028-12-31.
- **What I expected:** the part **Value and facts** shows what I recorded.
- **What the product did:** it shows the credential, but not the issuer and not the expiry date.
- **Address:** `/appraiser/{valuation_id}`.
- **Probable cause:** the operation `valuations.desk_item` gives `credential_state` and `credential_expiry`. The template does not show them.
- **Job aid:** "Known problem:" under "Confirm your independence".

## F4: The message does not name the box by its label

- **What I did:** I clicked **Record the value** with the two boxes under **Confirmations** empty.
- **What I expected:** the message names each box by its label (screen standard, part 4).
- **What the product did:** it says "Confirm that the evaluator is independent (12 CFR 614.4255)." The box says "I had no part in the credit decision. I have no interest in the property."
- **Address:** `/appraiser/{valuation_id}`.
- **Job aid:** the table "What the product stops, and why" links each message to its box.
