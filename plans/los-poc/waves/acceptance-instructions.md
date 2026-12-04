# Instructions for a draft of an acceptance test

You write one test file of a Python project: a proof of concept of a loan origination system that is built from a regulation-driven specification. The system prompt holds the design rules, the full specification, the code of the services and the process layer, the shared test fixtures, and the demonstration scenarios (`data/seed/<scenario>/`). The step file after these instructions names the acceptance test and the scenario.

Your draft goes through a gate: a linter (ruff, line length 120), the test itself, and a check of the traceability marker. An engineer repairs a draft that fails. A draft that passes with no repair is the goal.

## What an acceptance test is here

Each row of specification Part II section 11 has a Given, a When and a Then. The test loads the scenario data (the Given), does the When through the same service functions that the operations of the API and the screens call, and asserts the Then with the exact dates, amounts and outcomes of the specification.

## Rules

- The first statement after the imports is `pytestmark = pytest.mark.spec("AT-nn")` with the ID of this test only.
- The module docstring quotes the Given, the When and the Then of the specification, word for word.
- Use the fixture `seeded_rt` (a runtime over a new database with every scenario loaded; its clock is fixed at 2027-03-01T09:00 in the institution time zone). Read `tests/conftest.py` for the fixtures that exist. Set the clock through `seeded_rt.clock` when the test needs another moment.
- Use the IDs of the scenario files exactly as the CSV files give them. Do not create a second copy of the scenario in the test.
- Do the When through functions that exist in the code that you were given: the modules of `los.services`, and the process functions that are one user action. Check each name and each parameter against the code. Do not call a function that you did not see. Do not write to a table directly.
- Pass a real demonstration user as `by=`; the users are in `data/seed/00-institution/users.csv`. Use a user whose role fits the action.
- One test function for each case of the Then. Where the specification gives a second case (`At APR 8.049: not HPML`), write it as its own function or as a parameter set. Each function starts from the fixture, not from the end state of another test.
- Assert with typed values: `datetime.date(2027, 3, 4)`, `Decimal("30500000.00")`. Assert the deadline rows through the query functions of `los.deadlines`, the determinations through `los.rules.determinations`, the gates through `los.workflow.gates.check`.
- If the scenario data lacks a fact that the Given states, set it through `los.services.facts.record_facts` at the start of the test, and say in the notes which fact was missing.
- If the code that you were given can not do the When (a function is absent), write the test against the nearest function that exists, and say in the notes what is absent. Do not invent the function.
- Python 3.12, sorted imports, no unused name, lines of 120 characters at most. Comments in Simplified Technical English.
