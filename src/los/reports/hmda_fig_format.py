"""Project stored register data into a published FIG layout, with explicit field gaps."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from typing import TYPE_CHECKING, Any

from los.reports.hmda_fig_layout import Field, Guide
from los.reports.hmda_fig_monitoring import PARTY_ORDER, Cell, role_cells

if TYPE_CHECKING:
    from los.reports.hmda import FileField

_LEI = re.compile(r"[A-Z0-9]{20}")
_NUMERIC = re.compile(r"[0-9]+")
_LOAN_AMOUNT = re.compile(r"[0-9]+(?:\.[0-9]{1,2})?")
_TRACT = re.compile(r"[0-9]{11}")
_WIDTH = re.compile(r"Width up to ([0-9]+) characters")
_FIELD_TEXT_PATTERN = {
    6: re.compile(r"[0-9]{3}-[0-9]{3}-[0-9]{4}"),
    7: re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+"),
    10: re.compile(r"[A-Z]{2}"),
    11: re.compile(r"[0-9]{5}(?:-[0-9]{4})?"),
    14: re.compile(r"[0-9]{2}-[0-9]{7}"),
    15: _LEI,
}
_NEEDS_LATER_SOURCE = {
    73: "No applicable closing disclosure total loan costs are recorded (plan step t10-hmda-cost-fields).",
    74: "No applicable Regulation Z total points and fees are recorded (plan step t10-hmda-cost-fields).",
    75: "No applicable borrower-paid origination charges are recorded (plan step t10-hmda-cost-fields).",
    76: "No discount points amount or affirmative no-points record is present (plan step t10-hmda-cost-fields).",
    77: "No lender credit amount or affirmative no-credit record is present (plan step t10-hmda-cost-fields).",
    80: "No decision-time debt-to-income ratio or evidence that none was used is recorded (plan step t11-dti).",
    95: "No originator NMLSR ID or evidence that none was required is recorded (plan step b03-organization).",
}


def _missing(reason: str) -> Cell:
    return "", reason


def _date_value(value: Any) -> str:
    try:
        parsed = date.fromisoformat(str(value))
    except ValueError:
        return ""
    return f"{parsed.year:04d}{parsed.month:02d}{parsed.day:02d}"


def _check_cell(record: int, field: Field, cell: Cell, *, supported_na: bool = False) -> Cell:
    text, reason = cell
    if not text or reason:
        return "", reason
    if not text.strip() or any(ord(character) < 32 for character in text) or "|" in text:
        return _missing("The recorded value contains a field separator, a control character or only whitespace.")
    if record == 2 and text == "NA" and (field.na != text or not supported_na):
        return _missing("The register does not establish that this field is not applicable.")
    if record == 2 and (field.exempt == text or text == "Exempt"):
        return _missing("This export has no established institution eligibility and authorization for the exemption.")
    if field.codes and text not in (*field.codes, *field.sentinels):
        return _missing("The recorded code is not allowed at this position in the selected FIG.")
    if field.kind.startswith("Numeric"):
        shape = _LOAN_AMOUNT if (record, field.number) == (2, 10) else _NUMERIC
        if not shape.fullmatch(text):
            return _missing("The recorded value is not a number in the format of this FIG field.")
    if (width := _WIDTH.search(field.kind)) and len(text) > int(width[1]):
        return _missing(f"The recorded text exceeds the FIG limit of {width[1]} characters.")
    return cell


def _sheet_cell(item: FileField, sheet: Mapping[str, str]) -> Cell:
    text = item.codes.get("") or sheet.get(item.source, "")
    if not text:
        return _missing(f"No institution value for {item.name} is recorded for this reporting year.")
    shape = _FIELD_TEXT_PATTERN.get(item.number)
    if shape and not shape.fullmatch(text):
        return _missing(f"The institution value for {item.name} is not in the FIG format.")
    return text, ""


def _party_cells(row: Mapping[str, Any], withheld: bool) -> dict[int, Cell]:
    slots = row.get("applicant_slots")
    slots = slots if isinstance(slots, Mapping) else {}
    monitored = {} if withheld else row.get("monitoring", {})
    monitored = monitored if isinstance(monitored, Mapping) else {}
    reason = slots.get("reason") or PARTY_ORDER
    known_channel = slots.get("application_channel") or ""
    result: dict[int, Cell] = {}
    for co, key in ((False, "applicant"), (True, "co_applicant")):
        party = slots.get(f"{key}_id")
        stored = monitored.get(party) if isinstance(party, str) else None
        no_coapplicant = co and slots.get("co_applicant_state") == "none" and not party
        kind = slots.get(f"{key}_kind")
        result.update(
            role_cells(
                stored if isinstance(stored, Mapping) else None,
                co=co,
                channel=known_channel,
                not_applicable=bool(party and kind == "legal_entity"),
                no_coapplicant=no_coapplicant,
                missing_role=reason if not party and not no_coapplicant else "",
                withheld=withheld,
            )
        )
    return result


def _row_cell(
    item: FileField,
    row: Mapping[str, Any],
    lei: str,
    action: str,
    check_uli: Callable[[str], bool],
    deferred: Mapping[str, str],
) -> tuple[Cell, bool]:
    """Return one stored or logically applicable value and whether its NA is proved."""
    number, source = item.number, item.source
    uli = str(row.get("uli") or "")
    if number == 1:
        return ("2", ""), False
    if number == 2:
        if not lei:
            return _missing("No valid transmittal LEI is recorded for this reporting year."), False
        if check_uli(uli) and uli[:20] != lei:
            return _missing("The LEI in the stored ULI does not match the transmittal LEI for this year."), False
        return (lei, ""), False
    if number == 3:
        if not check_uli(uli):
            reason = "No ULI is recorded." if not uli else "The stored ULI has an invalid format or check digit."
            return _missing(reason), False
        return (uli, ""), False
    if number == 4 and action == "6":
        return ("NA", ""), True
    if number == 11 and not action and row.get("action_taken_external"):
        return _missing("The stored action and its FIG code do not agree."), False
    if number == 7:
        if action in {"7", "8"}:
            return ("1", ""), False
        if action in {"3", "4", "5", "6"} or row.get("loan_purpose") in {"home_improvement", "refinancing", "other"}:
            return ("2", ""), False
    if action in {"2", "3", "4", "5", "7", "8"}:
        if number == 58:
            return ("0", ""), False
        if number == 60:
            return ("3", ""), False
        if 73 <= number <= 77:
            return ("NA", ""), True
    if number in {80, 81} and action in {"4", "5", "6"}:
        return ("NA", ""), True
    if number == 74 and action == "6":
        return ("NA", ""), True
    if number == 79 and action == "6":
        return ("NA", ""), True
    if number in {59, 78} and action in {"3", "4", "5", "7"}:
        return ("NA", ""), True
    if number == 59 and action == "6":
        return ("NA", ""), True

    projected = row.get("fig_values")
    cell = projected.get(str(number)) if isinstance(projected, Mapping) else None
    if isinstance(cell, (tuple, list)) and len(cell) == 2 and all(isinstance(part, str) for part in cell):
        return (cell[0], cell[1]), cell[0] == "NA"

    value = row.get(source) if source else None
    if value is None or value == "":
        default = f"No reportable source value for {item.name} is recorded in this register row."
        return _missing(_NEEDS_LATER_SOURCE.get(number) or deferred.get(item.requirement) or default), False
    if number in (4, 12):
        text = _date_value(value)
        return ((text, "") if text else _missing(f"The stored {item.name} is not a valid date.")), False
    if number == 18 and not _TRACT.fullmatch(str(value)):
        return _missing("The census tract in the register row does not have 11 digits."), False
    if number == 61 and isinstance(value, int) and not isinstance(value, bool) and value > 0:
        value = min(value, 2)
    if item.codes:
        token = str(value).lower() if isinstance(value, bool) else str(value)
        text = item.codes.get(token, "")
        return ((text, "") if text else _missing(f"The stored {item.name} has no unambiguous FIG code.")), False
    if isinstance(value, (str, int)) and not isinstance(value, bool):
        return (str(value), ""), False
    return _missing(f"The stored {item.name} does not have an exportable FIG value."), False


def render_guide(
    guide: Guide,
    mapping: Mapping[int, Sequence[FileField]],
    profile: Mapping[str, str],
    rows: Sequence[Mapping[str, Any]],
    deferred: Mapping[str, str],
    *,
    withheld: bool,
    check_uli: Callable[[str], bool],
) -> tuple[str, list[dict[str, Any]]]:
    """Format ordered cells. Keep a permitted empty slot separate from an unavailable value."""
    lei = profile.get("lei", "").upper()
    lei = lei if _LEI.fullmatch(lei) else ""
    sheet = {**profile, "year": str(guide.year), "entries": str(len(rows)), "lei": lei}
    gaps: dict[tuple[int, int], dict[str, Any]] = {}

    def keep(record: int, field: Field, item: FileField, cell: Cell, *, supported_na: bool = False) -> str:
        text, reason = _check_cell(record, field, cell, supported_na=supported_na)
        if reason:
            key = (record, field.number)
            if key not in gaps:
                gaps[key] = {
                    "record": record,
                    "field_number": field.number,
                    "name": item.name,
                    "requirement": item.requirement,
                    "deferred": item.requirement in deferred,
                    "reason": reason,
                }
            elif reason not in gaps[key]["reason"]:
                gaps[key]["reason"] = f"{gaps[key]['reason']} {reason}"
        return text

    mapped = {record: {item.number: item for item in items} for record, items in mapping.items()}
    lines = [
        [
            keep(1, field, mapped[1][field.number], _sheet_cell(mapped[1][field.number], sheet))
            for field in guide.fields[1]
        ]
    ]
    for row in rows:
        party_cells = _party_cells(row, withheld)
        action = mapped[2][11].codes.get(str(row.get("action_taken")), "")
        if row.get("action_taken_external") not in (None, "", action):
            action = ""
        line = []
        for field in guide.fields[2]:
            item = mapped[2][field.number]
            if field.number in party_cells:
                line.append(keep(2, field, item, party_cells[field.number]))
            else:
                cell, supported_na = _row_cell(item, row, lei, action, check_uli, deferred)
                line.append(keep(2, field, item, cell, supported_na=supported_na))
        lines.append(line)
    return "".join("|".join(line) + "\n" for line in lines), [gaps[key] for key in sorted(gaps)]
