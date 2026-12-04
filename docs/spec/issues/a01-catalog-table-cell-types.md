---
id: a01-catalog-table-cell-types
spec_ids: ["3.5", "3.7", "3.11", "051", "053"]
kind: unclear
status: applied
---
## What the specification says

Some table cells of section 3 name several attributes and give fewer types than names, or a type that section 0.3 does not define.

## The problem

- 3.7: `apor`, `apor_table_date`, `apor_term_used` have the types "Rate, Date". The third type is missing.
- 3.7: `first_adjust_date`, `adjust_frequency`, `periodic_cap`, `lifetime_cap`, `floor` have the types "Date, Code, Rate". Two names have no type.
- 3.5: `address`, `state`, `county_fips`, `census_tract` have the types "Address, Code". `Address` is not a type of section 0.3.
- 3.5: `evaluator_party_id`, `credential`, `credential_state`, `credential_expiry` have the types "Id, Id". The names `credential` (a code) and `credential_expiry` (a date) do not fit.
- 3.4 and 3.5: `Document`, `Communication`, `Ref` and `Code[]` are used as types. Section 0.3 does not define them.
- Lists of codes (`ethnicity[]`, `race[]`, `adverse_reasons[]`, `approaches_used`) have no list type.

## What this step did (the working assumption, the more restrictive reading)

- `apor_term_used` is `Int` (the term in years). `adjust_frequency` is `Code`; `periodic_cap`, `lifetime_cap` and `floor` are `Rate`.
- `collateral.address` is `Record`. `collateral.state`, `county_fips` and `census_tract` are `Text`.
- `credential` is `Code` (the four values of the specification), `credential_state` is `Text`, `credential_expiry` is `Date`.
- `Document`, `Communication` and `Ref` become `Id`. Lists and `Code[]` become `Record`.

## Proposed change to the specification

Give each name its own type. Add the list type to section 0.3, or say that a list is a `Record`.

## Resolution

Applied. Section 0.3 has the types `Int`, `Bool`, `Year`, `Decimal` and `Record`, says that a list is a `Record`, and says that `Ref`, `Document` and `Communication` mean `Id`. The cells of 3.5 and 3.7 that named several attributes now have one type for each name (`apor_term_used` is `Int`; `periodic_cap`, `lifetime_cap`, `floor` are `Rate`; `address` is `Record`; `credential_state` is `Text`; `credential_expiry` is `Date`).
