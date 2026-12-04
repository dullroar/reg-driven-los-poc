No extension CSV files: every fact and parameter that the rule reads is in attributes.csv, attributes.d/a09-rules-base.csv or parameters/base.csv.

Assumptions (more restrictive readings) that may need a specification issue (docs/spec/issues/b14-ar14-ybs-*.md):

1. No primary obligor: the result is indeterminate with missing_facts ("application:<id>:primary_obligor",). This is a pseudo-attribute, like AR-01 uses for its analysis.

2. Missing facts: the rule reads date_of_birth and year_began_farming of every tested individual, and the income of every primary obligor, with no default. One missing or Unknown fact makes the result indeterminate, also when another individual already makes a flag true. The rule does not short-circuit, so the determination records all evidence (103, IC-4).

3. Statements: the rule reads period_end only when a party has more than one financial statement. On a tie of period_end, the first statement in child order stays. No statement gives indeterminate with missing_facts ("party:<id>:financial_statement",).

4. Look-through: one level only. An owner that is itself an entity adds nobody. The look-through follows "owns" rows with to_party equal to the entity. A closely_held or material_influence value of Unknown gives indeterminate (DT-1). The rule does not test effective_from or effective_to of the relationship at the transaction date. The specification is silent on this.

5. Small: the spec says to aggregate the income of all primary obligors. When an individual owner and its partly owned entity both sign, the share of the entity income can be counted twice (once in the individual's share and once in the entity's own fact). The rule follows the text. A spec issue should state how to avoid double counting.

6. Roles: only the role "guarantor" is excluded explicitly. Every other row counts when signs_note is true and liability is primary.

7. Age: a birthday of February 29 is reached on March 1 in a non-leap year.

8. Beginning: years of experience = transaction year - year_began_farming. A year_began_farming after the transaction year gives a negative count and so a true flag. The specification is silent on this.

9. AR-10 is in depends_on for engine order only. Its outcome is not read, as the step file says.
