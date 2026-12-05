"""Errors that a user action can cause. Each message can be shown on a screen.

The mapping from these classes to HTTP statuses is in `los.operations.registry` and nowhere else.
"""


class LosError(Exception):
    """The base of all errors that a user action can cause."""

    def __init__(self, message: str, *, spec_ids: tuple[str, ...] = ()) -> None:
        super().__init__(message)
        self.message = message
        self.spec_ids = tuple(spec_ids)

    def __str__(self) -> str:
        return self.message


class FactError(LosError):
    """A value that the catalog refuses (wrong type, wrong code, wrong format)."""

    def __init__(self, message: str, *, field: str | None = None, spec_ids: tuple[str, ...] = ()) -> None:
        super().__init__(message, spec_ids=spec_ids)
        self.field = field


class ControlError(LosError):
    """A control of specification section 10 refuses the action (authority, separation of duties)."""


class RestrictedError(LosError):
    """A read of restricted data that the user may not do (monitoring information)."""


class WorkflowError(LosError):
    """A transition that the state diagram does not allow."""
