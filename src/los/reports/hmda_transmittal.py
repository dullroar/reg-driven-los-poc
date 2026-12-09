"""Reporting-year institution data for the HMDA transmittal sheet."""

from __future__ import annotations

from los.runtime import Runtime

PROFILE_PARAMETERS = {
    "institution_name": "institution_name",
    "contact_name": "hmda_contact_name",
    "contact_phone": "hmda_contact_phone",
    "contact_email": "hmda_contact_email",
    "contact_street": "hmda_contact_street",
    "contact_city": "hmda_contact_city",
    "contact_state": "hmda_contact_postal_abbreviation",
    "contact_zip": "hmda_contact_zip",
    "federal_agency": "hmda_federal_agency",
    "tax_id": "hmda_tax_id",
    "lei": "hmda_lei",
}


def profile(rt: Runtime, year: str) -> dict[str, str]:
    """Return recorded institution values effective on December 31 of the reporting year.

    Missing and blank values are omitted; callers report the corresponding field gaps.
    Parameter versions retain their source and approval history.
    """
    as_of = f"{year}-12-31"
    result = {}
    for field, parameter in PROFILE_PARAMETERS.items():
        found = rt.params.get(parameter, as_of)
        if found and found[0] is not None and str(found[0]).strip() not in ("", "Unknown"):
            result[field] = str(found[0]).strip()
    return result
