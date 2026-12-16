"""Read the institution name effective on the consumer's date."""

from datetime import date

from los.rules.sources import DatabaseSource
from los.runtime import Runtime
from los.suite_data import read_los_setting, select_approved_local_parameter


def institution_name(rt: Runtime, as_of: date | None = None) -> str | None:
    """Use a checked release name or an independently approved native version."""
    day = as_of if as_of is not None else rt.clock.today()
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    binding = source.binding_status()
    if binding == "legacy":
        found = rt.params.get("institution_name", day)
        value = found[0] if found else None
    elif binding == "matched":
        selected = read_los_setting(
            rt.conn, "policy.native.institution_name", day, unit="none", selector="effective_date", value_type="text"
        )
        if selected is None or selected.bundle_id != source.matched_release():
            return None
        local = select_approved_local_parameter(
            rt.conn, name="institution_name", as_of=day, baseline=selected, observed_at=rt.clock.now()
        )
        value = local.value if local.status != "review" else None
    else:
        return None
    return value.strip() if isinstance(value, str) and value.strip() not in ("", "Unknown") else None
