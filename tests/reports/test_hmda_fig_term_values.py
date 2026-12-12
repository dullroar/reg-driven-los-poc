"""Term fields require relevant versioned evidence."""

import sqlite3
from types import SimpleNamespace

from los.reports.hmda_fig_term_values import term_cells


def test_scoped_executed_rate_and_unversioned_request_facts():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE term_set (term_set_id INTEGER PRIMARY KEY, credit_request_id TEXT, stage TEXT, rate TEXT)"
    )
    conn.execute("INSERT INTO term_set (credit_request_id, stage, rate) VALUES ('other', 'executed', '5.125')")
    rt = SimpleNamespace(conn=conn)
    fact = lambda *_args: 360  # noqa: E731
    cells = term_cells(rt, "this", "1", fact)
    assert all(cells[str(n)][1] for n in (78, 79, 82, 84, 85, 86))
    conn.execute("INSERT INTO term_set (credit_request_id, stage, rate) VALUES ('this', 'executed', '6.125')")
    assert term_cells(rt, "this", "1", fact)["78"] == ["6.125", ""]
    conn.execute("INSERT INTO term_set (credit_request_id, stage, rate) VALUES ('this', 'executed', '6.250')")
    assert term_cells(rt, "this", "1", fact)["78"][1]
    assert term_cells(rt, "this", "2", fact)["78"][1]
    assert term_cells(rt, "this", "6", fact)["79"] == ["NA", ""]
