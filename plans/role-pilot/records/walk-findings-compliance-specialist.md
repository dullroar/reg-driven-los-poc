# Walk findings: Compliance Specialist

Found by step `j05-aid-compliance-specialist` on the demonstration database. The user was Colette Compton.
Step `k01-walk-findings` repairs the product and removes the "Known problem:" lines of the job aid.

## 1. No link to the compliance file or to the lineage

- Did: looked for the compliance file on the dashboard, the application page and the reports page.
- Expected: a link to the compliance file of the application.
- Got: no screen has a link. The only link to a lineage page is on the compliance file.
- Address: `/applications/{application_id}/compliance-file`, `/lineage/{determination_id}`.
- Walk: task 4 ends at the application page. After the repair, add images of the compliance file and the lineage.

## 2. The retention report cannot be made

- Did: opened the retention report on a new demonstration database.
- Expected: a list of records.
- Got: status 422. "A record has a retention class that the retention rules do not hold."
- Address: `/reports/retention`.

## 3. No act to refuse an override

- Did: opened a determination with an override that waits.
- Expected: approve or refuse.
- Got: only "Approve the override". No operation refuses an override.
- Address: `/applications/{application_id}/determinations/{determination_id}`.

## 4. No file of the HMDA register

- Did: looked for a download on the register of 2027Q1.
- Expected: the register as a file.
- Got: no command. Step `e05-hmda-lar-file` can supply it.
- Address: `/reports/hmda/2027Q1`.

## 5. The quarter 2027Q1 cannot be locked

- Did: stored the rows of 2027Q1, then clicked "Lock the register".
- Expected: a locked quarter, or a message that leads to the record to correct.
- Got: a gate names "Rural home loan, 180,000.00 USD" with no application and no link.
  The credit request is not in the list of exclusions.
- Address: `/reports/hmda/2027Q1`.

## 6. The monitoring form: party and fields

- Did: recorded the monitoring information of A-2027-0015.
- Expected: only applicants in "Party", in a fixed order. Fields for ethnicity, race and sex.
  A refusal of a record with no answer.
- Got: "Party" also lists the appraisal company. The order changes between database builds, so the company can be
  selected first. The values then go to the company. The form has only "Sex" and "Marital status",
  but its basis names the categories of Regulation C Appendix B. A record with no answer shows "recorded".
- Address: `/applications/{application_id}/monitoring/record`.

## 7. The dashboard shows no counts

- Did: read the compliance dashboard.
- Expected: the count of applications for each mark.
- Got: a legend, two views and the table. No count and no filter by mark or regime.
- Address: `/compliance/dashboard`.

## 8. "Rule: Not found" in a reason

- Did: read the reasons of A-2027-0010.
- Expected: the name and the ID of each rule.
- Got: the reason for "Notify applicant of action taken (regime B)" shows "Rule: Not found".
  The same application also shows missed deadlines of regime A and regime C.
- Address: `/compliance/dashboard`.

## 9. Text that breaks the screen standard

- Dashboard, A-2027-0023: the rule name is "YBS [V for the small test and entity look-through; U for exact age and
  experienc (AR-14)". It is cut and holds marks of the specification.
- Compliance file: reasons show codes, for example "AR-05 gives 'not hpml'" and "AR-06 gives 'regime a'".
- Compliance file and reports page: "Regulator: to verify" and "to verify" as the receiver.
- Trace page `/trace/DL-18`: the "Rule text" is a raw table row with `|` signs.
- Lineage page: the heading shows the number of the determination, and "Approved by" shows "reference-load".
- Determination page: parameter names such as "Reg b business revenue breakpoint" and "Hpml spread first lien
  conforming".

## 10. The parameters have no link for this role

- Did: looked for the parameters as the Compliance Specialist.
- Expected: a link to read the parameters and their sources.
- Got: only the Administrator has the link "Administration". The address `/admin/parameters` works.

## 11. The override reports do not name the application

- Did: read the report of overrides and the report to the board.
- Expected: the application of each item.
- Got: "Subject" can show only a collateral or a credit request, with no application and no link.
- Address: `/reports/overrides`, `/reports/board`.
