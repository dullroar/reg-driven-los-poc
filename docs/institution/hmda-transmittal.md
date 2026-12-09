# HMDA transmittal institution data

The transmittal sheet uses the institution parameter version effective on December 31 of the reporting year. Each parameter version retains its effective dates, source, approval and history. A later correction requires an appropriately effective approved version; it does not change stored quarterly register rows. The annual report is regenerated and is not itself a frozen filing record.

`institution_name` and `hmda_lei` supply the institution name and LEI. The remaining positions use `hmda_contact_name`, `hmda_contact_phone`, `hmda_contact_email`, `hmda_contact_street`, `hmda_contact_city`, `hmda_contact_postal_abbreviation`, `hmda_contact_zip`, `hmda_federal_agency`, and `hmda_tax_id`. Empty values mean the institution has not recorded the fact; they produce field-specific gaps. The placeholder LEI is invented for the demonstration and does not prove registration or filing readiness. No contact, agency, or tax identifier is assumed.

Annual reports remain drafts while filing edits await review. A locked quarter means its stored rows cannot be rebuilt, not that a report is ready for filing. Monitoring information withheld from a role is separately identified.
