# Standard for screens, job aids and other text for people

Each step that writes text for a person follows this file: a screen, a help text, a label, an error message, a report, a job aid. It does not apply to code, to the specification, or to the text of a notice that a regulation gives.

## 1. Language

Write in Simplified Technical English (ASD-STE100).

- One instruction in one sentence. Not more than 20 words in a sentence of a procedure. Not more than 25 words in a sentence that describes.
- Active voice. Start an instruction with the verb: "Click **Save**."
- One word for one thing. Use the term of the glossary (`docs/glossary.md`, made by step `t01-terms`). Do not use a second word for style.
- No idiom, no slang, no abbreviation that the glossary does not hold.
- A technical name stays as it is. An ID of the specification (AR-05, DL-01) is a technical name.

## 2. Terms

Step `t01-terms` writes the glossary from this list and adds the terms that it finds on the screens.

| Term | Meaning | Do not use |
| --- | --- | --- |
| application | The record of one request for credit, from the first contact to the final action. | file, deal, case |
| credit request | One loan that an application asks for. An application has one or more. | request (alone), loan (before booking) |
| loan | A credit request after booking. | |
| party | A person or a legal entity with a role on an application. | customer, client |
| determination | The stored result of one rule for one subject. | result, finding |
| outcome | The value of a determination, for example "covered". | result |
| legal deadline | A date that a regulation sets (class M). | due date (alone) |
| internal warning | A date that the institution sets to warn the staff (class O). | deadline |
| condition before closing | A thing that must be true before the loan closes. | requirement, stip |
| gate | A check that stops an act until its conditions are met. | block, stop |
| notice | A document that the institution must give to a party. | letter, communication |
| sent notice | One copy of a notice that went out, with its date and method. | communication |
| disclosure | A notice that gives the terms of the credit: Loan Estimate, Closing Disclosure, effective interest rate disclosure. | |
| valuation | A value of a collateral, of each kind. | evaluation |
| appraisal | A valuation by an appraiser who has a state licence or certificate. | |
| evaluator | The party that makes a valuation. | |
| status | The state of an application, a task, a deadline or a disbursement. | state |
| citation | The place in a regulation, for example "12 CFR 1026.19(e)". | spec, reference |
| requirement | A numbered item of the specification. | spec |
| regime | A group of rules of one regulation, for example "flood insurance". | |
| credit narrative | The text of the credit analyst that supports a decision. | memo, write-up |
| scored decision | A decision that is equal to the recommendation of the scorecard. | automatic decision |

## 3. Values on a screen

| Kind | Show | Example |
| --- | --- | --- |
| Code value | The label of the code set. Never the code. | "In person", not `in_person` |
| Role | The label of the role (D-1). | "Loan Officer" |
| User | The display name. | "Olivia Oakridge" |
| Application | The application number and the name of the principal applicant. | "A-2027-0012 Rowan Meadowbrook" |
| Party, collateral, credit request, loan | A name or a short description. The ID is in the link, not in the text. | "Dwelling, 1 to 4 units, first lien" |
| Money | Two decimals and a separator of thousands, with `USD`. | "250,000.00 USD" |
| Rate | Three decimals and a percent sign. | "6.625 %" |
| Date | ISO form. | "2027-03-03" |
| Time | Date, hour and minute. No seconds. | "2027-03-03 09:00" |
| No value | The words "Not recorded". Never `None` and never an empty place. | |
| Yes, no, not known | "Yes", "No", "Not known". | |
| ID of the specification | The name first, then the ID as a link to its trace page. | "Loan Estimate (DL-01)" |
| Obligation class | Words: "Legal requirement", "Election", "Derived", "Internal". | not "M" |

A screen shows no token in `snake_case`, no 32-character ID as text, no code of a blocker (`G03_STATUS`) and no Python value.

## 4. Acts on a screen

- A screen shows an act only when the role of the user may do it and the status of the application allows it.
- Where it helps a tester, show the act as text that is not active, with the reason: "Only a Closer can book a loan."
- An error says what is wrong and what to do, in the words of the screen: "Select a channel." It shows one time. It names the field by its label.
- A blocked gate lists each blocker in one sentence, with the name of the rule and the citation.

## 5. Compliance marks

Use the four marks of decision D-5 in each place that shows compliance. A mark is a shape, a colour and a text.

| Mark | Shape | Text |
| --- | --- | --- |
| `out_of_compliance` | red square | Out of compliance |
| `attention` | yellow triangle | Attention |
| `in_compliance` | green circle | In compliance |
| `not_applicable` | grey dash | Does not apply |

Draw the shape with inline SVG or a CSS shape. Do not use a font of icons, an image from another host or an emoji.

## 6. Job aids

A job aid tells a person in one job role how to do the work on the screens. The reader is not technical.

- File: `docs/job-aids/Job Aid-<Role>.md`. Images: `docs/job-aids/images/<role>/<nn>-<name>.png`, one folder for each role. Walk: `docs/job-aids/walks/<role>.json`.
- Parts, in this order: "Your work in this role" (three to five sentences); "Before you start" (how to open the product and choose the role); one part for each task; "What the product stops, and why"; "What you cannot do in this role"; "Words" (a link to the glossary).
- A task has a title that starts with a verb, one sentence that says when to do it, and numbered steps. One act in one step. After the steps: "Result:" and what the screen shows.
- Each main screen of the role has one image or more. An image shows the screen after the step that names it.
- Each image comes from the walk of the job aid. Step `g05-capture-tool` makes the tool that runs a walk in a browser and stores the images. Do not make an image by hand.
- A job aid says which regulation is the cause when the product stops an act. Use the citation that the screen shows.
- A job aid never says that the data is real. The first part says: "The data is fictional. Nothing here is legal advice."
