#!/usr/bin/env python3
"""Check the parameter files, the reference tables and the institution decisions.

Run me when: I changed a file in `data/reference/parameters/`, a reference table of the institution, or
`docs/institution/decisions.csv`.

Parameters are configuration (specification Part II section 1). An institution parameter comes from a
decision that the institution, its counsel or its compliance officer made (specification Part III). For this
proof of concept the project made working decisions, each with a published source. This check fails when:

1. a parameter name of the fixed list has no row in `data/reference/parameters/*.csv`;
2. a row has other columns than the fixed ones, a value that does not parse for its type, a scope that is
   not `institution` or `regulatory`, a mark that is not V, U or P, or no effective date;
3. a row with the mark P names no decision, or the decision has no row in `docs/institution/decisions.csv`;
4. an `OI-` item of the specification has no row in `decisions.csv`;
5. a decision row has no `source_url`, and its `basis` does not say `no published example`;
6. `holidays.csv`, `annual_tables.csv`, `apor.csv` or `territory.csv` lacks what the design fixes.

Usage: check_parameters.py [--root DIR]. Standard library only. It reads files; it changes nothing.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_NAME = "docs/spec/regulation-driven-loan-origination-requirements.md"
PARAMETER_COLUMNS = [
    "parameter",
    "scope",
    "value",
    "type",
    "unit",
    "effective_from",
    "effective_to",
    "mark",
    "source",
    "decision",
]
DECISION_COLUMNS = [
    "id", "question", "decision", "value", "unit", "basis", "source_name", "source_url", "accessed_on", "confidence",
    "review_needed",
]  # fmt: skip
INSTITUTION = (
    "institution_name institution_type lending_limit_base lending_limit_base_as_of "
    "outstanding_loans_prior_fye hmda_reporter_closed_end hmda_reporter_open_end hmda_lei "
    "hpml_small_creditor_escrow_exempt offers_differential_rates ecoa_agency_name_address "
    "internal_hold_limit_pct prompt_decision_notice_days flood_notice_lead_days regime_c_notice_days "
    "incomplete_cure_days deadline_warning_lead_days stock_requirement_pct stock_requirement_cap "
    "eir_allocation_method qualified_mortgage_lending flood_cap_at_insurable_value "
    "reduced_approval_is_adverse business_day_rule_reg_b_appraisal retention_policy_years_after_payoff "
    "rural_home_loans_outstanding chartered_territory"
).split()
REGULATORY = (
    "hpml_spread_first_lien_conforming hpml_spread_first_lien_jumbo hpml_spread_subordinate "
    "hpml_second_appraisal_days_1 hpml_second_appraisal_pct_1 hpml_second_appraisal_days_2 "
    "hpml_second_appraisal_pct_2 trid_aggregate_tolerance_pct reg_b_business_revenue_breakpoint "
    "hmda_closed_end_threshold hmda_open_end_threshold hmda_minimum_amount "
    "fca_appraisal_licensed_threshold fca_appraisal_certified_threshold "
    "fca_business_loan_appraisal_exemption lending_limit_pct attribution_control_ownership_pct "
    "attribution_control_voting_pct attribution_interdependence_pct rural_area_max_population "
    "farm_related_service_income_pct ybs_young_max_age ybs_beginning_max_years ybs_small_max_income "
    "hvcre_contributed_capital_pct hvcre_small_loan_exclusion hvcre_start_date hvcre_risk_weight_pct "
    "flood_small_loan_amount flood_small_loan_term_months rural_home_portfolio_cap_pct "
    "review_request_days committee_meeting_notice_days committee_decision_days"
).split()
ANNUAL_KEYS = {
    "conforming_limit": ["baseline_1_unit"],
    "hpml_appraisal_exemption": ["amount"],
    "nfip_limit": ["residential_1_4_building", "other_residential_building", "non_residential_building"],
}
YEARS = (2026, 2027, 2028)
HOLIDAYS_IN_A_YEAR = 11  # 5 U.S.C. 6103(a), without Inauguration Day


def read_csv(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def is_date(text: str) -> bool:
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def is_decimal(text: str, places: int | None = None, least: int | None = None) -> bool:
    try:
        value = Decimal(text)
    except InvalidOperation:
        return False
    digits = -value.as_tuple().exponent if value.is_finite() else -1
    if places is not None and digits != places:
        return False
    return least is None or digits >= least


def value_parses(value: str, type_name: str) -> bool:
    """True when the text is a valid value of the type (the text forms of the value types of the design)."""
    checks = {
        "Money": lambda v: is_decimal(v, places=2),
        "Rate": lambda v: is_decimal(v, least=3),
        "Ratio": lambda v: is_decimal(v, least=4),
        "Decimal": is_decimal,
        "Int": lambda v: re.fullmatch(r"-?\d+", v) is not None,
        "Year": lambda v: re.fullmatch(r"\d{4}", v) is not None,
        "Date": is_date,
        "Bool": lambda v: v in ("true", "false"),
        "Tri": lambda v: v in ("Y", "N", "Unknown"),
        "Text": lambda v: bool(v.strip()),
        "Code": lambda v: re.fullmatch(r"[A-Za-z0-9_.-]+", v) is not None,
        "Set": lambda v: v == "territory.csv",
    }
    return type_name in checks and checks[type_name](value)


def check_parameters(reference: Path, decisions: set[str], problems: list[str]) -> None:
    files = sorted((reference / "parameters").glob("*.csv"))
    if not files:
        problems.append("data/reference/parameters/: no parameter file")
    names: dict[str, str] = {}
    for path in files:
        header, rows = read_csv(path)
        if header != PARAMETER_COLUMNS:
            problems.append(f"{path.name}: the columns must be {','.join(PARAMETER_COLUMNS)}")
            continue
        for row in rows:
            where = f"{path.name}: {row['parameter']}"
            names[row["parameter"]] = row["scope"]
            if row["scope"] not in ("institution", "regulatory"):
                problems.append(f"{where}: the scope must be institution or regulatory")
            if not value_parses(row["value"], row["type"]):
                problems.append(f"{where}: the value '{row['value']}' is not a valid {row['type']}")
            if row["mark"] not in ("V", "U", "P"):
                problems.append(f"{where}: the mark must be V, U or P")
            if not is_date(row["effective_from"]) or (row["effective_to"] and not is_date(row["effective_to"])):
                problems.append(f"{where}: bad effective date")
            if not row["source"].strip():
                problems.append(f"{where}: no source")
            if row["mark"] == "P" and row["decision"] not in decisions:
                problems.append(f"{where}: the mark is P and the decision '{row['decision']}' is not in decisions.csv")
    for name, scope in [(n, "institution") for n in INSTITUTION] + [(n, "regulatory") for n in REGULATORY]:
        if name not in names:
            problems.append(f"parameter {name}: no row")
        elif names[name] != scope:
            problems.append(f"parameter {name}: the scope must be {scope}")


def check_decisions(root: Path, problems: list[str]) -> set[str]:
    path = root / "docs" / "institution" / "decisions.csv"
    if not path.is_file():
        problems.append("docs/institution/decisions.csv: the file is missing")
        return set()
    header, rows = read_csv(path)
    if header != DECISION_COLUMNS:
        problems.append(f"decisions.csv: the columns must be {','.join(DECISION_COLUMNS)}")
        return set()
    ids = {row["id"] for row in rows}
    for row in rows:
        if not row["source_url"].strip() and "no published example" not in row["basis"].lower():
            problems.append(f"decisions.csv: {row['id']} has no source and does not say 'no published example'")
        if row["source_url"].strip() and not row["source_url"].startswith("https://"):
            problems.append(f"decisions.csv: {row['id']} has a source that is not an https link")
        if row["source_url"].strip() and not is_date(row["accessed_on"]):
            problems.append(f"decisions.csv: {row['id']} has a source and no date of access")
    stated = {row["id"] for row in rows if row["decision"].strip()}
    spec = (root / SPEC_NAME).read_text(encoding="utf-8")
    for item in sorted(set(re.findall(r"^\| (OI-\d+[a-z]?) \|", spec, re.M))):
        if item not in stated:
            problems.append(f"decisions.csv: the open item {item} of the specification has no decision")
    return ids


def check_tables(reference: Path, problems: list[str]) -> None:
    def rows_of(name: str, columns: list[str]) -> list[dict]:
        path = reference / name
        if not path.is_file():
            problems.append(f"{name}: the file is missing")
            return []
        header, rows = read_csv(path)
        if header != columns:
            problems.append(f"{name}: the columns must be {','.join(columns)}")
            return []
        return rows

    holidays = rows_of("holidays.csv", ["date", "name", "observed_date"])
    for row in holidays:
        if not is_date(row["date"]) or not is_date(row["observed_date"]):
            problems.append(f"holidays.csv: bad date in the row {row['name']}")
    for year in YEARS:
        count = sum(1 for row in holidays if row["date"].startswith(str(year)))
        if holidays and count != HOLIDAYS_IN_A_YEAR:
            problems.append(f"holidays.csv: {count} holidays in {year}; 5 U.S.C. 6103(a) has {HOLIDAYS_IN_A_YEAR}")
    rows_of("office_closed.csv", ["date", "reason"])

    annual = rows_of("annual_tables.csv", ["table_name", "year", "key", "value", "source"])
    have = {(row["table_name"], row["year"], row["key"]) for row in annual}
    for row in annual:
        if not is_decimal(row["value"], places=2) or not row["source"].strip():
            problems.append(
                f"annual_tables.csv: {row['table_name']} {row['year']} {row['key']}: bad value or no source"
            )
    for table, keys in ANNUAL_KEYS.items():
        for key in keys:
            for year in ("2026", "2027"):
                if annual and (table, year, key) not in have:
                    problems.append(f"annual_tables.csv: no row {table} {year} {key}")

    apor = rows_of("apor.csv", ["table_date", "rate_type", "term_years", "apor"])
    if apor and not any(
        row["rate_type"] == "fixed" and row["term_years"] == "30" and row["apor"] == "6.550"
        and "2027-02-22" <= row["table_date"] <= "2027-03-01"
        for row in apor
    ):  # fmt: skip
        problems.append(
            "apor.csv: no fixed 30-year row of 6.550 that is in effect on 2027-03-01 (acceptance test AT-08)"
        )

    territory = rows_of("territory.csv", ["state_fips", "county_fips", "county_name"])
    for row in territory:
        if not re.fullmatch(r"\d{5}", row["county_fips"]) or not row["county_fips"].startswith(row["state_fips"]):
            problems.append(f"territory.csv: {row['county_name']}: county_fips must be the 5-digit code")
    if not territory:
        problems.append("territory.csv: no county")


def check(root: Path) -> list[str]:
    problems: list[str] = []
    decisions = check_decisions(root, problems)
    check_parameters(root / "data" / "reference", decisions, problems)
    check_tables(root / "data" / "reference", problems)
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    problems = check(args.root.resolve())
    for line in problems:
        print(line)
    print(f"check_parameters: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
