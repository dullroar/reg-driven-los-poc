"""The institution's nominal grade map; not an exposure assessment."""


def nominal_class(grade: int) -> str | None:
    if type(grade) is not int:
        return None
    if 1 <= grade <= 9:
        return "Acceptable"
    return {
        10: "Special Mention",
        11: "Substandard, viable",
        12: "Substandard, nonviable",
        13: "Doubtful",
        14: "Loss",
    }.get(grade)


def nominal_from_recorded(value: object) -> str | None:
    """Interpret a persisted canonical grade without inventing a missing one."""
    if isinstance(value, str) and value in {str(n) for n in range(1, 15)}:
        return nominal_class(int(value))
    return nominal_class(value) if type(value) is int else None
