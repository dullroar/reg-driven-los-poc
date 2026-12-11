CREATE TABLE IF NOT EXISTS role_task_request (
    task_id INTEGER PRIMARY KEY REFERENCES task(task_id),
    application_id TEXT NOT NULL REFERENCES application(id),
    requester TEXT NOT NULL REFERENCES app_user(user_id),
    target_role TEXT NOT NULL,
    gate_id TEXT NOT NULL,
    blocker_code TEXT NOT NULL,
    repair_operation TEXT NOT NULL
) STRICT;
