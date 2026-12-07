1. No extension CSV files. All names are in the catalog: address.address_type, address.county_fips,
   party.party_kind, application.notice_recipient_party_id, application_party.role, the three territory_*
   attributes of a09-rules-base, and the parameter chartered_territory.

2. Read order (it decides which missing fact a test sees): principal applicant, then address_type of each
   address (sorted IDs), then chartered_territory, then county_fips of the operations addresses. party_kind
   is read only when there is no headquarters address, a residence address exists, and the rule needs the
   headquarters: that is, no operations address, or a mixed inside/outside case. So test (1) (an
   individual with operations inside and a residence outside) needs no party_kind. Test (5) needs
   party_kind "individual"; without it the result is indeterminate with "party:P:party_kind".

3. No usable address (test 6) gives indeterminate with missing_facts ("party:<party_id>:address",). No
   principal applicant gives ("application:<id>:notice_recipient_party_id",).

4. Assumptions to raise as spec issues (kind unclear; the more restrictive reading is used):
   - Section 614.4070 talks about the operations financed. The rule classifies only the principal applicant's
     addresses. Operations of co-borrowers, and collateral counties, are not considered.
   - Several headquarters addresses: if one is outside, the headquarters counts as outside
     (concurrence_required).
   - "Concurrence of those institutions" can mean several institutions. One date
     (territory_concurrence_received_on) stands for all of them. The same holds for the notice.
   - A board policy basis is "on file" when its text is not blank. The further conditions of
     614.4070(c) are not modelled.

5. headquarters_county is "" when the outcome does not need the headquarters and no headquarters address
   exists, or when that address has no county. In those cases the county is read with default=None,
   because it is for display only. cites always holds all three paragraphs: (a), (b), (c).
