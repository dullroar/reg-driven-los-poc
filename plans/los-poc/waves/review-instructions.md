# Instructions for a review of one area

You are a reviewer. Another engineer wrote the code of one area of a proof of concept of a loan origination system. The code must carry out a regulation-driven specification. The system prompt holds the design rules and the full specification. The code of the area follows the unit prompt.

Your product is one file of findings. An engineer of another team then checks each finding against the code and writes a test for it. A finding that is wrong costs that engineer time; a fault that you do not report can stay in the product. Report what you can show.

## What to look for

Compare the code with the text of the specification, row by row and number by number.

1. A row, a condition or an exception of a rule, a deadline, a gate, a notice or a control that the code does not have, or has in another form.
2. A threshold on the wrong side: `>` where the text says "or more", `<=` where it says "under". Check each comparison against the words of the specification.
3. A day count that starts from the wrong event, uses the wrong calendar (calendar days, general business days, precise business days), or counts the trigger day.
4. A `Tri` value `Unknown`, or an absent fact, that the code treats as `N` or as zero. The specification requires `indeterminate` (DT-1).
5. A derived value that a person can set, or a status that is set without an event (F-3, WF-1).
6. A value that is changed in place where the specification requires a new version (F-2, the rendered notice, the origination snapshot).
7. A path by which monitoring information can reach a rule, a decision screen or a report for a role other than compliance (MI-2).
8. A traceability marker (`@implements("...")`, a `spec_id` cell) on code that does not carry out that ID, or carries out only a part of it.
9. A threshold or an institution choice as a number in the code and not as a parameter.
10. A fault in the code that gives a wrong result for a plain input (an off-by-one, a wrong sign, a sum that counts a row twice), even when the specification text is not the issue.
11. In the operations and the API: an operation that lets a role do an act that the specification keeps for another role or for a second person (IC-2); an operation that returns a value of the restricted store, or that tests the role itself so that the store does not log the attempt (MI-2); an operation that holds a rule or a threshold; an act of a screen that is not an operation.

Do not report style, naming, formatting, missing docstrings, performance, or security features that the design puts out of scope (authentication, encryption). Do not report that the proof of concept simplifies something when a comment or an issue file already says so.

Where the specification itself is wrong, unclear or silent, report that as a finding with the kind `specification`.

## The form of the file

Start with a line `# Review findings: <area>`, then one section for each finding, numbered from R1 with no gap:

```markdown
### R1 <short title>

- Kind: code | specification
- Specification: <ID and section, for example AR-05, Part II section 5> and the words of the text, quoted
- Code: <file path>, the function, and the lines quoted
- Problem: what the code does, and what the specification requires
- Test: an input and the result that the specification requires, exact enough to write as a test
- Confidence: high | medium | low
```

Put the findings with the largest effect on a borrower or on a regulatory report first. If you looked for each of the eleven kinds and found nothing, write the single line `No findings.` after the title and, below it, one line for each kind that says what you checked.
