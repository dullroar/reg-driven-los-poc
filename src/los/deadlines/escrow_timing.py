"""Calculate the initial statement date from the account and settlement facts."""

from datetime import date, timedelta


def statement_due(*, condition: bool, established: date, settlement: date | None) -> date | None:
    """Return None when the facts do not establish which clock applies."""
    if settlement is None:
        return None
    if condition:
        return settlement + timedelta(days=45)
    if established <= settlement:
        return None
    return established + timedelta(days=45)
