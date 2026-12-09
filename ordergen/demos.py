"""Demonstration and test-runner helpers for ORDERGEN.

Responsibility:
    Provides self-contained functions for Task 1 (loop + islice + send),
    Task 2 (generator expression vs. list comprehension for squares), and
    Task 3 (typical, boundary, and invalid test case execution).
"""

import sys
from typing import Any, Dict, List

from .generator import (
    generate_with_islice,
    generate_with_loop,
    order_id_generator,
)
from .validators import validate_positive_int


def run_task1_demo() -> Dict[str, Any]:
    """Execute Task 1 for ``year=2026``, ``start=1``, ``reserved={3, 4, 9}``."""
    reserved = {3, 4, 9}
    gen = order_id_generator(year=2026, start=1, reserved=reserved)

    # (a) 10 IDs using a for loop
    loop_ids = generate_with_loop(gen, 10)

    # (b) 5 IDs using itertools.islice
    islice_ids = generate_with_islice(gen, 5)

    # Also demonstrate resetting the counter back to 1 via send(1)
    reset_id = gen.send(1)
    after_reset_islice = generate_with_islice(gen, 5)

    return {
        "year": 2026,
        "start": 1,
        "reserved": sorted(reserved),
        "loop_ids": loop_ids,
        "islice_ids": islice_ids,
        "send_reset_id": reset_id,
        "after_reset_islice": after_reset_islice,
    }


def run_squares_demo(limit: int = 10) -> Dict[str, Any]:
    """Compare a generator expression and list comprehension for squares ``1..limit``.

    Demonstrates lazy evaluation, constant generator memory footprint via
    ``sys.getsizeof()``, and single-pass exhaustion vs. list reusability.
    """
    valid_limit = validate_positive_int(limit, field_name="Squares limit")

    squares_gen = (n ** 2 for n in range(1, valid_limit + 1))
    squares_list = [n ** 2 for n in range(1, valid_limit + 1)]

    gen_memory = sys.getsizeof(squares_gen)
    list_memory = sys.getsizeof(squares_list)

    gen_first_pass = list(squares_gen)
    gen_second_pass = list(squares_gen)  # Exhausted after first iteration

    return {
        "limit": valid_limit,
        "generator_expr": f"(n ** 2 for n in range(1, {valid_limit + 1}))",
        "list_comp": f"[n ** 2 for n in range(1, {valid_limit + 1})]",
        "generator_output": gen_first_pass,
        "generator_second_pass": gen_second_pass,
        "generator_memory_bytes": gen_memory,
        "list_output": squares_list,
        "list_second_pass": list(squares_list),
        "list_memory_bytes": list_memory,
        "explanation": (
            "A generator expression evaluates lazily—computing one square at a time on demand "
            f"and using constant memory ({gen_memory} bytes regardless of N)—but is single-pass "
            "and becomes exhausted after consumption. A list comprehension evaluates eagerly, "
            f"storing all {valid_limit} integers in memory ({list_memory} bytes), and remains "
            "reusable and indexable."
        ),
    }


def run_test_cases_demo() -> List[Dict[str, Any]]:
    """Run Typical, Boundary, and Invalid input sets and record each result."""
    results: List[Dict[str, Any]] = []

    # 1. Typical input set
    gen_typ = order_id_generator(year=2026, start=1, reserved={3, 4, 9})
    typ_loop = generate_with_loop(gen_typ, 10)
    typ_reset = gen_typ.send(50)
    expected_typ_loop = [
        "ORD-2026-00001", "ORD-2026-00002", "ORD-2026-00005", "ORD-2026-00006",
        "ORD-2026-00007", "ORD-2026-00008", "ORD-2026-00010", "ORD-2026-00011",
        "ORD-2026-00012", "ORD-2026-00013",
    ]
    results.append({
        "case": "TC-1: Typical (loop + send reset)",
        "category": "Typical",
        "input": "year=2026, start=1, reserved={3, 4, 9}, send(50)",
        "output": f"Loop(10): {typ_loop} | send(50): {typ_reset}",
        "passed": typ_loop == expected_typ_loop and typ_reset == "ORD-2026-00050",
    })

    # 2. Boundary: near 99999 limit
    gen_bound_max = order_id_generator(year=2026, start=99998, reserved=set())
    bound_max_ids = generate_with_islice(gen_bound_max, 5)
    results.append({
        "case": "TC-2: Boundary (99999 limit stop)",
        "category": "Boundary",
        "input": "year=2026, start=99998, reserved=set(), islice(5)",
        "output": f"Generated {bound_max_ids} then stopped cleanly at 99999 limit",
        "passed": bound_max_ids == ["ORD-2026-99998", "ORD-2026-99999"],
    })

    # 3. Boundary: start directly on reserved numbers {1, 2}
    gen_bound_res = order_id_generator(year=2026, start=1, reserved={1, 2})
    bound_res_ids = generate_with_loop(gen_bound_res, 3)
    results.append({
        "case": "TC-3: Boundary (start on reserved)",
        "category": "Boundary",
        "input": "year=2026, start=1, reserved={1, 2}, count=3",
        "output": str(bound_res_ids),
        "passed": bound_res_ids == ["ORD-2026-00003", "ORD-2026-00004", "ORD-2026-00005"],
    })

    # 4. Invalid: non-integer year ("abc")
    try:
        order_id_generator(year="abc", start=1, reserved=set())  # type: ignore[arg-type]
        err_year = "No error raised"
        passed_year = False
    except ValueError as exc:
        err_year = f"ValueError: {exc}"
        passed_year = True
    results.append({
        "case": "TC-4: Invalid (year='abc')",
        "category": "Invalid",
        "input": "year='abc', start=1, reserved=set()",
        "output": err_year,
        "passed": passed_year,
    })

    # 5. Invalid: negative start (-5)
    try:
        order_id_generator(year=2026, start=-5, reserved=set())
        err_start = "No error raised"
        passed_start = False
    except ValueError as exc:
        err_start = f"ValueError: {exc}"
        passed_start = True
    results.append({
        "case": "TC-5: Invalid (start=-5)",
        "category": "Invalid",
        "input": "year=2026, start=-5, reserved=set()",
        "output": err_start,
        "passed": passed_start,
    })

    # 6. Invalid: reserved contains non-integers
    try:
        order_id_generator(year=2026, start=1, reserved={"bad", 3})  # type: ignore[arg-type]
        err_res = "No error raised"
        passed_res = False
    except ValueError as exc:
        err_res = f"ValueError: {exc}"
        passed_res = True
    results.append({
        "case": "TC-6: Invalid (reserved non-int)",
        "category": "Invalid",
        "input": "year=2026, start=1, reserved={'bad', 3}",
        "output": err_res,
        "passed": passed_res,
    })

    return results
