"""Keep the work item tied to one legal disclosure occurrence."""

from los.workflow.tasks import close_tasks, open_task

KIND = "respa_disclosure"


def sync_task(rt, application_id, rule_id, event_id, status, title):
    ref = f"{rule_id}:{event_id}"
    if status in ("open", "missed"):
        if status == "missed":
            title = f"Review missed duty. {title}"
        open_task(rt, application_id, KIND, title, spec_id=rule_id, ref=ref)
    else:
        close_tasks(rt, application_id, KIND, ref)
