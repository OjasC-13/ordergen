"""ORDERGEN package exposing stateful order-ID generation, validation, and demos."""

from .demos import run_squares_demo, run_task1_demo, run_test_cases_demo
from .generator import (
    StatefulOrderSession,
    format_order_id,
    generate_with_islice,
    generate_with_loop,
    order_id_generator,
    prime_generator,
)
from .validators import (
    MAX_SEQUENCE,
    coerce_int_input,
    parse_reserved_input,
    validate_generator_inputs,
    validate_reserved,
    validate_sequence_number,
    validate_year,
)

__all__ = [
    "MAX_SEQUENCE",
    "StatefulOrderSession",
    "coerce_int_input",
    "format_order_id",
    "generate_with_islice",
    "generate_with_loop",
    "order_id_generator",
    "parse_reserved_input",
    "prime_generator",
    "run_squares_demo",
    "run_task1_demo",
    "run_test_cases_demo",
    "validate_generator_inputs",
    "validate_reserved",
    "validate_sequence_number",
    "validate_year",
]
