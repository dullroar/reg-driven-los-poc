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


def profile(rt: Runtime, year: str, *, include_demo_identity: bool = False) -> dict[str, str]:
    """Return recorded institution values effective on December 31 of the reporting year.

    Missing and blank values are omitted; callers report the corresponding field gaps.
    Parameter versions retain their source and approval history.
    """
    as_of = f"{year}-12-31"
    from datetime import date

    from los.rules.sources import DatabaseSource
    from los.services.institution import institution_name
    from los.suite_data import read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params) if hasattr(rt, "conn") and hasattr(rt, "catalog") else None
    result = {}
    for field, parameter in PROFILE_PARAMETERS.items():
        if source is not None and parameter == "institution_name":
            name = institution_name(rt, date.fromisoformat(as_of))
            if name is not None:
                result[field] = name
            continue
        if source is not None and source.binding_status() != "legacy" and parameter.startswith("hmda_"):
            selected = read_los_setting(
                rt.conn,
                "policy.native." + parameter,
                date.fromisoformat(as_of),
                unit="none",
                selector="effective_date",
                value_type="text",
            )
            if (
                selected is None
                or source.binding_status() != "matched"
                or selected.bundle_id != source.matched_release()
                or (selected.authority_class == "synthetic_demo_profile" and not include_demo_identity)
            ):
                continue
            value = str(selected.value).strip()
            if value and value != "Unknown":
                result[field] = value
            continue
        found = rt.params.get(parameter, as_of)
        if found and found[0] is not None and str(found[0]).strip() not in ("", "Unknown"):
            result[field] = str(found[0]).strip()
    return result
