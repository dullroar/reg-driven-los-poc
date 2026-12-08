# Findings of the walk `customer-service-rep`

User: Cora Sorrel (`u-csr`), role Customer Service Representative, on a new demonstration database.
An address with `{id}` stands for the ID of the record that the line names.
Step `k01-walk-findings` repairs the product and removes the lines "Known problem:" from the job aid.

## 1. No screen records a supporting document or asks for a verification

- Did: looked for the act on the application page, the party page and the entry forms.
- Expected: a form that records a document and a button that asks for a verification (task 5).
- The product: has no such form or button. The operations `documents.record` and `documents.request_verification` exist and have no screen. The edit form of a party has the field "Supporting document", which asks for an ID that no screen shows.
- Address: `/applications/{id}`
- Job aid: task "Record a supporting document and ask for a verification".

## 2. No link opens the record of the application, so the notice recipient cannot be recorded

- Did: took a new application with two parties, then read its open tasks.
- Expected: a way to record the notice recipient of the application.
- The product: opens tasks that say "Missing: Notice recipient of the application." The application page has no link to `/e/application/{id}`. No form asks for the notice recipient.
- Address: `/applications/{id}`
- Job aid: task "Enter a new application from a telephone call".

## 3. The application page does not show the missing items

- Did: marked A-2027-0027 incomplete with two items. Also read A-2027-0012, which is incomplete.
- Expected: the application page lists the missing items, so that the representative can call the applicant.
- The product: shows only the status "Incomplete". The home page shows only "Yes" in "Missing items". The events page does not show the items.
- Address: `/applications/{id}`
- Job aid: task "Record that the missing items arrived".

## 4. No link opens a sent notice again

- Did: opened the notices page of A-2027-0012, whose notice of incompleteness is sent.
- Expected: a list of the sent notices with a link to each one, to read it and to record its receipt.
- The product: removes the row of the sent notice. No page links to `/communications/{id}`. The receipt form is available only on the page that follows the send.
- Address: `/applications/{id}/notices`
- Job aid: task "Preview and send a notice, and record its receipt".

## 5. The recipient list of a notice offers the appraisal company

- Did: opened the notices page of A-2027-0026.
- Expected: only the parties that can receive the notice, with the notice recipient first.
- The product: offers "Prairie Benchmark Appraisal LLC" for the Loan Estimate and other notices to the applicant. The order of the list changes from one database to the next, so the company can be the first choice. A send to the company is refused.
- Address: `/applications/{id}/notices`
- Job aid: task "Preview and send a notice, and record its receipt".

## 6. The error for a wrong recipient breaks the standard

- Did: sent the Loan Estimate to a party that is not the notice recipient.
- Expected: one sentence that starts with a capital letter and names the field by its label (part 4 of the standard).
- The product: shows "the designated recipient of this application is Tobias N. Harkness" and "Recipient party id: not the recipient".
- Address: `/applications/{id}/notices/N-08-LE/send`

## 7. The record of a party shows the full tax ID

- Did: added a party, then clicked the name of the party.
- Expected: a masked tax ID. The help text of the field says "The tax ID is encrypted and masked in all displays."
- The product: shows all nine digits in the column "Value" to the Customer Service Representative.
- Address: `/e/party/{id}`

## 8. A task can name a fact that is not the missing one

- Did: read the open tasks of A-2027-0027. The demonstration data records the notice recipient of this application.
- Expected: each task names the fact that is missing now.
- The product: a task for AR-10 says "Missing: Notice recipient of the application." The determination of AR-10 says that "owns agricultural land" is not known.
- Address: `/applications/{id}/tasks`

## 9. Names and values that break the standard

- Did: read the application, events and tasks pages, and entered purposes with a wrong sum.
- Expected: complete names, labels and formatted money (part 3 of the standard).
- The product shows these texts:
  - The rule name "YBS [V for the small test and entity look-through; U for exact age and experienc".
  - The event name "Application received under the institution's procedures (oral or written request for credi".
  - Task titles such as "Resolve AR-10 for the application", with the ID and no name.
  - The reason "party:Tobias R. Kettleman:owns agricultural land is not known."
  - Money with no separator and no `USD`: "the purposes add up to 9000.00".
- Address: `/applications/{id}`, `/applications/{id}/events`, `/applications/{id}/credit-requests/new`

## 10. The order of the rows of the home page changes

- Did: ran the walk several times, each time on a new demonstration database.
- Expected: a fixed order, for example by the next date or by the application number.
- The product: shows the applications of the list in an order that changes. The parties of a list can change order too.
- Address: `/`
