No extension CSV is needed: every fact read is in attributes.csv; the rule reads no parameter.

Assumptions and points for issues:

1. The 1-to-4-unit limit is a module constant (MAX_UNITS_REG_B), not a parameter. It is part of the definition of "dwelling" in the regulation text, not an adjustable threshold. The step file lists no parameter, and a test writer who works from the step file would not supply one.

2. Zero units:
   - "0 units: no dwelling" is built as "the Reg B, Reg C and Reg Z flags are false".
   - The flood flag can still be true with 0 units, if a structure child has residential_use Y and has_structure is Y. The step file's flood clause ("1 or more unit or a structure with residential_use Y") would be dead code otherwise.
   - Bare land (0 units, no residential structure) reads no has_structure or attached fact and gives not_a_dwelling.

3. Read order in the flood helper differs slightly from the step text. The residential evidence (units, then the structure children) is checked before has_structure, so bare land needs fewer facts. The result does not change.

4. attached_to_real_property is read with default "Unknown". The step says "is not N", so absent or Unknown counts as attached, which sets the flood flag. This is the more restrictive reading (flood escrow then applies). Architecture section 9 says non-exemption facts are read without a default. The engineer may want an issue on this point.

5. Structure residential_use:
   - An Unknown or absent value is not an error when another structure is Y.
   - When no structure is Y and one is Unknown, the rule raises MissingFact for that structure, which gives indeterminate.

6. Collateral types:
   - "other" and "unimproved_land" are not short-circuited, because the step's list omits them. Both need residential_units.
   - "commercial_real_estate" with 1 to 4 residential units counts as a dwelling, by the units test.

7. The Reg Z flag uses occupancy = principal_residence only. The specification models occupancy on the collateral ("per occupying applicant"). The consumer-specific nuance is not modelled.
