"""Link code to the specification.

Every function, class or data row that carries out a specification ID says so with `implements`.
`scripts/trace.py` reads these markers from the source text. The web application reads `REGISTRY`
to show, for each ID, the code that carries it out.

    @implements("AR-03", "050")
    def reg_z_coverage(ctx, subject_id): ...

An ID is a rule-like ID of Part II (AR-03, DL-01, G-05, N-01, IC-3, F-2, ...) or a requirement of
Part I (three digits, "001" to "225").
"""

from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")

# {specification ID: [qualified names of the things that implement it]}
REGISTRY: dict[str, list[str]] = {}


def implements(*spec_ids: str) -> Callable[[T], T]:
    """Mark the decorated function or class as the implementation of the given specification IDs."""
    if not spec_ids:
        raise ValueError("implements() needs one specification ID or more")

    def mark(target: T) -> T:
        name = f"{getattr(target, '__module__', '?')}.{getattr(target, '__qualname__', repr(target))}"
        for spec_id in spec_ids:
            names = REGISTRY.setdefault(spec_id, [])
            if name not in names:
                names.append(name)
        target.__spec_ids__ = tuple(spec_ids)  # type: ignore[attr-defined]
        return target

    return mark
