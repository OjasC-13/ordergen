"""Input validation utilities for ORDERGEN.

Responsibility:
    Enforce strict type and range validation for generator configuration
    (year, starting sequence number, reserved audit set) and counter resets.
    All validation failures raise ``ValueError`` with clear, user-friendly messages.
"""

from typing import Any, Iterable, Optional, Set, Tuple

MIN_YEAR = 1000
MAX_YEAR = 9999
MIN_SEQUENCE = 1
MAX_SEQUENCE = 99999


def is_strict_int(value: Any) -> bool:
    """Return True if ``value`` is an ``int`` and not a ``bool``.

    In Python, ``bool`` is a subclass of ``int`` (``isinstance(True, int)`` is True),
    so we explicitly exclude booleans to avoid treating ``True``/``False`` as 1/0.
    """
    return isinstance(value, int) and not isinstance(value, bool)


def validate_year(year: Any) -> int:
    """Validate that ``year`` is a 4-digit integer between 1000 and 9999."""
    if not is_strict_int(year):
        raise ValueError(f"Year must be a 4-digit integer (got {type(year).__name__}: {year!r}).")
    if year < MIN_YEAR or year > MAX_YEAR:
        raise ValueError(f"Year must be a 4-digit integer between {MIN_YEAR} and {MAX_YEAR} (got {year}).")
    return year


def validate_positive_int(value: Any, field_name: str = "Value") -> int:
    """Validate that ``value`` is a strict integer >= 1."""
    if not is_strict_int(value):
        raise ValueError(f"{field_name} must be an integer (got {type(value).__name__}: {value!r}).")
    if value < MIN_SEQUENCE:
        raise ValueError(f"{field_name} must be at least {MIN_SEQUENCE} (got {value}).")
    return value


def validate_sequence_number(value: Any, field_name: str = "Starting number") -> int:
    """Validate that a counter or reset number is within ``1..99999``."""
    valid = validate_positive_int(value, field_name=field_name)
    if valid > MAX_SEQUENCE:
        raise ValueError(f"{field_name} cannot exceed the 5-digit limit of {MAX_SEQUENCE} (got {valid}).")
    return valid


def validate_reserved(reserved: Optional[Iterable[Any]]) -> Set[int]:
    """Validate and normalize ``reserved`` into a ``set`` of positive integers.

    Rejects strings, bytes, and mappings explicitly because they are iterable
    in Python and would otherwise be iterated character-by-character or key-by-key.
    """
    if reserved is None:
        return set()

    if isinstance(reserved, (str, bytes, dict)):
        raise ValueError("Reserved numbers must be a set or collection of positive integers.")

    try:
        iterator = iter(reserved)
    except TypeError as exc:
        raise ValueError("Reserved numbers must be an iterable of positive integers.") from exc

    normalized: Set[int] = set()
    for item in iterator:
        normalized.add(validate_positive_int(item, field_name="Reserved number"))
    return normalized


def validate_generator_inputs(
    year: Any,
    start: Any = 1,
    reserved: Optional[Iterable[Any]] = None,
) -> Tuple[int, int, Set[int]]:
    """Validate all parameters required by ``order_id_generator``."""
    valid_year = validate_year(year)
    valid_start = validate_sequence_number(start, field_name="Starting number")
    valid_reserved = validate_reserved(reserved)
    return valid_year, valid_start, valid_reserved


def coerce_int_input(raw_value: Any, field_name: str = "Value") -> int:
    """Parse an integer from JSON/form input (strict int or integer string)."""
    if is_strict_int(raw_value):
        return raw_value
    if isinstance(raw_value, str):
        text = raw_value.strip()
        if text and (text.isdigit() or (text.startswith("-") and text[1:].isdigit())):
            return int(text)
    raise ValueError(f"{field_name} must be a valid integer (got {raw_value!r}).")


def parse_reserved_input(raw_reserved: Any) -> Set[int]:
    """Parse reserved numbers from a comma-separated string, list, or set."""
    if raw_reserved is None or raw_reserved == "":
        return set()
    if isinstance(raw_reserved, str):
        tokens = [part.strip() for part in raw_reserved.split(",") if part.strip()]
        parsed = [coerce_int_input(token, field_name="Reserved number") for token in tokens]
        return validate_reserved(parsed)
    return validate_reserved(raw_reserved)
