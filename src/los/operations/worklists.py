"""Work list operation: the work of the acting user, by the roles of the user (finding F-15).

The operation calls one report function. It holds no rule.
"""

from __future__ import annotations

from los.operations.registry import Call, operation
from los.reports import worklists


@operation("worklists.mine", "GET", "/worklists/mine", summary="Show the work lists of the roles of the acting user")
def my_work_lists(call: Call) -> dict:
    """Result: `{"sections": [{"section_id", "title", "description", "columns": [{"key", "label"}], "rows"}]}`.

    `section_id` is `officer`, `representative`, `analyst`, `approver`, `appraiser`, `closer`, `authorizer`,
    `releaser` or `compliance`. A user gets each section of the roles of the user. An administrator gets no section.

    Each row has `application_id`, `application_number` and `principal_applicant`. Each row but a row of the
    section `appraiser` has `status` and `worst_mark` (the worst compliance mark of the application). The other
    cells of a row are the keys of `columns` and the IDs of the thing that waits. `next_deadline` is
    `{"deadline_rule_id", "title", "due_at"}` or null; `notices_due` is a list of the same. `regimes` is a list of
    `{"regime_id", "label", "mark"}`. Money is text. The operation changes nothing."""
    return {"sections": worklists.work_lists(call.rt, call.user)}
