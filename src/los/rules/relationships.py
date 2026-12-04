"""Effective dates of party relationships."""

from datetime import date

from los.rules.base import RuleContext


def is_effective(ctx: RuleContext, relationship_id: str, on: date) -> bool:
    """Test the date bounds. An absent bound leaves that end open."""
    start = ctx.fact("party_relationship", relationship_id, "effective_from", default=None)
    end = ctx.fact("party_relationship", relationship_id, "effective_to", default=None)
    return (start is None or start <= on) and (end is None or on <= end)
