"""Connect a displayed regime reason to the matching application evidence."""

from __future__ import annotations

import re

from fastapi import Request

from los.web.deps import operate


def _missing_label(request: Request, path: str, catalog: dict[str, dict[str, str]]) -> str:
    parts = path.split(":")
    entity = parts[0]
    if entity == "determination" and len(parts) > 1:
        return f"Outcome of {parts[1]}" if re.fullmatch(r"AR-\d+[a-z]?", parts[1]) else "A required outcome"
    if entity == "parameter" and len(parts) > 1:
        return (
            f"Parameter {parts[1].replace('_', ' ')}"
            if re.fullmatch(r"[a-z][a-z0-9_]{0,79}", parts[1]) and not re.fullmatch(r"[0-9a-f]{32}", parts[1])
            else "A required parameter"
        )
    if len(parts) < 3:
        return "A required fact"
    if entity not in catalog:
        result = operate(request, "catalog.entity", path={"entity": entity})
        if result.ok and result.data.get("restricted"):
            return "Restricted fact"
        if result.ok and not result.data.get("restricted"):
            catalog[entity] = {item["attribute"]: item["label"] for item in result.data.get("attributes", [])}
        else:
            catalog[entity] = {}
    field = parts[-1]
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,79}", field) or re.fullmatch(r"[0-9a-f]{32}", field):
        return "A required fact"
    return catalog[entity].get(field) or field.replace("_", " ").capitalize()


def enrich_reasons(request: Request, application_id: str, regimes: list[dict]) -> None:
    """Add links only when the current application and subject identify the evidence."""
    determinations = operate(request, "determinations.list", path={"application_id": application_id})
    tasks = operate(request, "tasks.list", path={"application_id": application_id})
    rows = determinations.data["items"] if determinations.ok else []
    open_tasks = tasks.data["items"] if tasks.ok else []
    catalog: dict[str, dict[str, str]] = {}
    for regime in regimes:
        for reason in regime["reasons"]:
            rule, subject = reason["rule"], reason["subject_id"]
            matching = [item for item in rows if item["rule_id"] == rule and item["subject_id"] == subject]
            determination = matching[0] if len(matching) == 1 else None
            reason["evidence_determination_id"] = determination["determination_id"] if determination else None
            reason["missing_labels"] = (
                [_missing_label(request, item, catalog) for item in determination["missing_facts"]]
                if determination
                else []
            )
            reason["has_related_task"] = any(item["ref"] == f"{rule}:{subject}" for item in open_tasks)
