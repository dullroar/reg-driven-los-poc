"""User operations: the demonstration users."""

from __future__ import annotations

from los.operations.registry import Call, NotFound, load_user, operation


@operation("users.list", "GET", "/users", summary="List the demonstration users with their roles", public=True)
def list_users(call: Call) -> dict:
    """Result: `{"items": [{"user_id", "display_name", "roles": [text], "role_labels": [text], "party_id"}]}`,
    sorted by `user_id`. `party_id` is null for a user with no linked party."""
    # read model
    rows = call.rt.conn.execute("SELECT user_id FROM app_user ORDER BY user_id").fetchall()
    return {"items": [load_user(call.rt, row["user_id"]) for row in rows]}


@operation("users.get", "GET", "/users/{user_id}", summary="Get one demonstration user", public=True)
def get_user(call: Call) -> dict:
    """Result: `{"user_id", "display_name", "roles": [text], "role_labels": [text], "party_id"}`. 404 when the
    user does not exist."""
    found = load_user(call.rt, call.path.get("user_id"))
    if found is None:
        raise NotFound(f"there is no user {call.path.get('user_id')}")
    return found
