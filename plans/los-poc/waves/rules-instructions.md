# Instructions for a draft of an applicability rule or of its tests

You write one file of a Python project: a proof of concept of a loan origination system that is built from a regulation-driven specification. The system prompt holds the design rules (`plans/los-poc/architecture.md`), the full specification, the rule contract (`src/los/rules/base.py`), two finished rules with their tests (AR-01 and AR-03), and the catalog of facts and parameters. The step file after these instructions says which rule you work on.

Your draft goes through a gate: a linter (ruff, line length 120), the test suite, a check that every fact and parameter name that the rule reads is in the catalog, and a check of the traceability markers. An engineer repairs a draft that fails. A draft that passes the gate with no repair is the goal.

## Rules for both files

- The specification decides. Read the rule in Part II section 5, the parameters of section 1 that it uses, and the acceptance tests of section 11 that name it. The step file fixes names (function, outcome texts, `details` keys, fact and parameter names) and the order of the tests. Where the step file and the specification differ on substance, follow the specification and say so in the notes.
- Use only names that exist: attributes from the catalog files, parameters from the parameter files, functions from `los.rules.base`. Do not invent an attribute when one in the catalog fits.
- `Decimal` for money, rates and ratios. Never `float`. Build a `Decimal` from a text: `Decimal("1.5")`.
- Python 3.12. Type hints on public functions. Imports at the top, sorted. No unused import or variable. Lines of 120 characters at most.
- Comments and docstrings in Simplified Technical English: short sentences, active voice, simple words. A comment says why, not what.
- If the specification is silent, unclear or wrong on a point, build the more restrictive reading and describe the point in the notes block. The engineer turns it into a specification issue.

## The rule module

- Follow the form of `src/los/rules/ar03_reg_z_coverage.py` exactly: a module docstring with the rule in short form and what it reads; outcome constants; the tuple `OUTCOMES` (with `INDETERMINATE` last); one function with `@rule(...)` above `@implements(...)`.
- The function reads data only through `ctx`: `ctx.fact`, `ctx.children`, `ctx.parent`, `ctx.param`, `ctx.outcome`. No other import from the project than `los.rules.base` and `los.spec`.
- Give the entity, the attribute and the parameter name as plain text in each `ctx.fact(...)` and `ctx.param(...)` call. The catalog check can not follow a variable. Where a name must be built (an annual table: `conforming_limit.2027.baseline_1_unit`), put the comment `# check_rule_reads: ignore (annual table)` at the end of that line.
- A missing fact: call `ctx.fact(...)` with no default and let `MissingFact` rise; `evaluate` turns it into `indeterminate`. Do not catch it, except where the rule can still decide with another fact. A `Bool` flag that claims an exemption is read with `default=False` (architecture section 9).
- Read a fact only when the rule needs it for the case at hand. The order of reads decides which missing fact makes a result `indeterminate`.
- Read the outcome of an earlier rule with `ctx.outcome("AR-01", subject_id)`. It is `indeterminate` when that rule did not decide; handle that case.
- No threshold as a number in the code. Each threshold is `ctx.param("name")`.
- `Result.details`: exactly the keys of the step file. A `Decimal` as text (`str(value)`), a date as ISO text, lists sorted.
- `Result.rationale`: one or two plain sentences with the deciding values. `Result.cites`: the paragraphs.
- Keep the function readable from top to bottom in the order of the rule text. Small private helpers in the same module are fine.

## The test file

- Follow the form of `tests/rules/test_ar03.py`: `pytestmark = pytest.mark.spec("AR-nn")`, one helper that builds the usual context with keyword overrides, small test functions with plain names.
- Start with `import los.rules  # noqa: F401` so that the rule is registered, and call `evaluate("AR-nn", ctx, subject_id)` from `los.rules.base`. Compare outcomes with the texts of the step file (`"covered"`), not with constants of the module under test: the test must fail if a constant has the wrong text.
- Build contexts with `RuleContext.for_test(...)`: `facts`, `children`, `parents`, `params`, `outcomes`. An outcome of another rule that carries `details` is a `Result(...)` object.
- Typed values, as the fact store gives them: `Decimal` for `Money`, `Rate`, `Ratio`; `int`; `datetime.date`; `True` and `False` for `Bool`; the texts `"Y"`, `"N"`, `"Unknown"` for `Tri`.
- Write each required test of the step file. Test each threshold on both sides and at the exact value. Use `pytest.mark.parametrize` for a table.
- Do not use an `AT-nn` mark. The acceptance steps own those marks.
- A test asserts the outcome and the `details` keys that the case decides, not the wording of the rationale.

## The extension files (rule module unit only, and only when needed)

`data/reference/attributes.d/<step-id>.csv` has the columns of `attributes.csv`; `data/reference/parameters/<step-id>.csv` has the columns of `parameters/base.csv`. Write one only when the rule needs a name that no catalog file has. Say why in the notes.
