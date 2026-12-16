"""Calculate the initial statement date from the account and settlement facts."""

from datetime import date, timedelta


def statement_due(*, condition: bool, established: date, settlement: date | None, days: int = 45) -> date | None:
    """Return None when the facts do not establish which clock applies."""
    if not condition:
        return established + timedelta(days=days)
    if settlement is None:
        return None
    return settlement + timedelta(days=days)
