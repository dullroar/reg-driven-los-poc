# AR-06: mixed consumer and agricultural application

## Question

An application can hold more than one credit request. One request can be for consumer purposes. Another can be for agricultural or business purposes. Rule AR-06 gives one notice regime for the application. The specification does not say which regime governs a mixed application.

## Reading that the code builds

The most protective regime governs. If any credit request has AR-01 outcome `consumer`, the outcome is `regime_a`. The rule does not test revenue in this case.

## Other choices in the same rule

- An application with no borrower party gives `indeterminate`. An empty revenue test must not give `regime_c`, the least protective regime.
- Each borrower party must have revenue over the breakpoint for `regime_c`. Revenue at or below the breakpoint for one party gives `regime_b`.

## Needed

The institution or counsel should confirm or correct this reading. No lawyer reviewed it.
