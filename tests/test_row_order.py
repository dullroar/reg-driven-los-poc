"""Rows that tie come in the sequence in which they were made, not in the sequence of a random ID.

An `Id` is random (specification Part II section 0.3). A list that sorts by `id` shows rows of the same time in
another sequence in each database. `ORDER BY rowid` gives the sequence of the inserts. This test reads the source.

The rule engine and the deadline engine keep the sequence of the IDs. Their tests fix that sequence, and the RDD
inventory holds the text of their sources. The number of an application with no number also follows the ID.
A list for a person does not come from these sources with no other sort.
"""

import re
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src" / "los"
CLAUSE = re.compile(r"ORDER BY([^\"']*)")
RANDOM_ID = re.compile(r"(?<![A-Za-z_0-9])(?:[a-z]\w*\.)?id\b")
# The sources that keep the sequence of the IDs (see the text above).
KEPT = ("rules/", "deadlines/", "services/intake.py")


def clauses(text: str) -> list[str]:
    return [found.group(1) for found in CLAUSE.finditer(text)]


def test_the_check_finds_a_sort_by_the_random_id():
    for clause in (" id", " created_at, id", " c.id", " l.rowid, s.id DESC"):
        assert RANDOM_ID.search(clause), clause
    for clause in (" rowid", " created_at, rowid", " c.rowid", " event_id", " credit_request_id", " MIN(rowid)"):
        assert not RANDOM_ID.search(clause), clause


def test_no_query_sorts_by_the_random_id():
    problems = []
    for path in sorted(SOURCE.rglob("*.py")):
        if path.relative_to(SOURCE).as_posix().startswith(KEPT):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for clause in clauses(line):
                if RANDOM_ID.search(clause):
                    problems.append(f"{path.relative_to(SOURCE).as_posix()}:{number}: ORDER BY{clause}")
    assert not problems, "use rowid, not the random id:\n" + "\n".join(problems)
