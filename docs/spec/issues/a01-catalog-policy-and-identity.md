---
id: a01-catalog-policy-and-identity
spec_ids: ["001", "002", "003", "012", "161", "162"]
kind: unclear
status: applied
---
## What the specification says

- Section 3.12 gives `policy` as one `Record` and `private_policy_basis` as a code, in the table of the flood determination.
- Sections 3.1 to 3.5 list `party_id`, `application_id`, `credit_request_id` and `collateral_id` as attributes. They carry the requirements 001, 002 and 003 or 012.

## The problem

- Architecture section 6 has the entity `insurance_policy`, but section 3.12 does not say which attributes it has. A `Record` hides the carrier, the coverage and the dates from the catalog.
- The ID attributes are the primary key of the entity (`id`). A key is not a fact. But the requirement 001 and the requirement 002 appear in no other row of section 3.

## What this step did (the working assumption, the more restrictive reading)

- `policy` is not an attribute. It is split into the attributes of `insurance_policy`: `carrier`, `policy_number`, `policy_kind` (new; `nfip` or `private`), `building_coverage`, `contents_coverage`, `deductible`, `effective_date`, `expiry_date` and `mortgagee_clause`. `private_policy_basis` is on `insurance_policy`. The names are in `catalog_differences.csv`.
- The ID attributes of 3.1 to 3.5 and 3.13 are rows of type `Id`, so that the requirements 001, 002, 003 and 012 have an attribute. Later steps must treat an attribute named like the key of its entity as the identity, not as an extra fact.

## Proposed change to the specification

List the attributes of the flood insurance policy as a table. Say that the ID attributes are the key of the entity, and give the requirements 001 and 002 to a data item that is a fact.

## Resolution

Applied. Section 3.12 has the table `INSURANCE_POLICY`; the `policy` record is gone. The intro of section 3 says that an ID attribute named like the key of its entity is the identity, not a fact, and that the requirements 001, 002, 003 and 012 are met by the key. The facts that carry 002 are `note_id` and `commitment_id` (3.13).
