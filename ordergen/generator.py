"""Stateful order-ID generator and session controller for ORDERGEN.

Responsibility:
    Contains only the core order-ID generator logic, consumption helpers
    (``for`` loop and ``itertools.islice``), priming helper, and the stateful
    per-session generator wrapper used by the Flask API.
"""

import itertools
import threading
from typing import Any, Dict, Generator, Iterable, List, Optional, Set

from .validators import (
    MAX_SEQUENCE,
    validate_generator_inputs,
    validate_sequence_number,
)

ORDER_PREFIX = "ORD"
SEQUENCE_WIDTH = 5


def format_order_id(year: int, sequence_number: int) -> str:
    """Format a sequence number as ``ORD-<year>-<5-digit number>``."""
    return f"{ORDER_PREFIX}-{year}-{sequence_number:0{SEQUENCE_WIDTH}d}"


def order_id_generator(
    year: int,
    start: int = 1,
    reserved: Optional[Iterable[int]] = None,
) -> Generator[str, Optional[int], None]:
    """Generate unique, zero-padded order IDs with ``send()`` reset support.

    Rules:
        - Yields strings in the format ``ORD-<year>-<5-digit number>``.
        - Skips any number found in ``reserved``.
        - Enforces a maximum sequence number of ``99999`` and stops cleanly
          (raising ``StopIteration``) once exceeded.

    Priming & ``send()`` Protocol:
        In Python, a newly created generator is paused *before* the first line
        of its body and has not reached any ``yield`` expression yet. Calling
        ``gen.send(value)`` with a non-``None`` value before starting the
        generator raises ``TypeError: can't send non-None value to a just-started
        generator``.

        You must first **prime** the generator using ``next(gen)`` (or
        ``gen.send(None)``) so execution advances to the ``yield`` expression.
        Subsequent ``gen.send(n)`` calls resume at ``value = yield order_id``,
        assign ``n`` to ``value``, reset the counter to ``n``, skip any reserved
        numbers starting at ``n``, and immediately yield the next valid ID.
        Calling ``next(gen)`` or ``gen.send(None)`` increments normally.

    Args:
        year: Four-digit calendar year (1000..9999).
        start: Positive starting sequence number (1..99999).
        reserved: Optional set/iterable of positive integers reserved for audits.

    Yields:
        Formatted order ID strings such as ``"ORD-2026-00001"``.

    Raises:
        ValueError: If ``year``, ``start``, ``reserved``, or a sent reset value
            is invalid.
    """
    # Validate inputs eagerly when the generator is constructed so invalid
    # configuration fails immediately rather than deferring until first next().
    valid_year, valid_start, reserved_set = validate_generator_inputs(year, start, reserved)

    def _coro() -> Generator[str, Optional[int], None]:
        current = valid_start
        while True:
            # Skip any numbers reserved by finance for audits.
            while current in reserved_set:
                current += 1

            # Enforce the 5-digit ceiling of 99999 by stopping cleanly.
            if current > MAX_SEQUENCE:
                return

            order_id = format_order_id(valid_year, current)

            # Yield the formatted ID and wait for either None (next/send(None))
            # or an integer reset value from gen.send(n).
            value = yield order_id

            if value is not None:
                current = validate_sequence_number(value, field_name="Reset counter")
            else:
                current += 1

    return _coro()


def prime_generator(gen: Generator[str, Optional[int], None]) -> str:
    """Prime an unstarted generator by advancing to its first ``yield``.

    Returns the first yielded order ID so callers can start using ``send(n)``.
    """
    return next(gen)


def generate_with_loop(gen: Generator[str, Optional[int], None], count: int) -> List[str]:
    """Generate up to ``count`` order IDs from ``gen`` using a ``for`` loop.

    Stops early without raising if the generator hits the 99999 limit.
    """
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("Count must be a non-negative integer.")

    results: List[str] = []
    for _ in range(count):
        try:
            results.append(next(gen))
        except StopIteration:
            break
    return results


def generate_with_islice(gen: Generator[str, Optional[int], None], count: int) -> List[str]:
    """Generate up to ``count`` order IDs from ``gen`` using ``itertools.islice``."""
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("Count must be a non-negative integer.")

    return list(itertools.islice(gen, count))


class StatefulOrderSession:
    """Thread-safe controller maintaining one live ``order_id_generator`` per session."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._gen: Optional[Generator[str, Optional[int], None]] = None
        self.year: int = 2026
        self.start: int = 1
        self.reserved: Set[int] = set()
        self.primed: bool = False
        self.exhausted: bool = False
        self.current_counter: int = 1
        self.last_id: Optional[str] = None
        self.generated_ids: List[str] = []
        self.skipped_numbers: List[int] = []
        self.last_note: Optional[str] = None
        self.initialize(year=2026, start=1, reserved={3, 4, 9})

    def _reset_locked(
        self,
        year: int,
        start: int,
        reserved: Set[int],
        note: str,
    ) -> Dict[str, Any]:
        """Replace the active generator and clear accumulated session history."""
        self._gen = order_id_generator(year, start, reserved)
        self.year = year
        self.start = start
        self.reserved = reserved
        self.primed = False
        self.exhausted = False
        self.current_counter = start
        self.last_id = None
        self.generated_ids = []
        self.skipped_numbers = []
        self.last_note = note
        return self._snapshot_locked()

    def initialize(
        self,
        year: Any,
        start: Any = 1,
        reserved: Optional[Iterable[Any]] = None,
    ) -> Dict[str, Any]:
        """Create and store a fresh unprimed ``order_id_generator``."""
        with self._lock:
            valid_year, valid_start, reserved_set = validate_generator_inputs(year, start, reserved)
            return self._reset_locked(
                year=valid_year,
                start=valid_start,
                reserved=reserved_set,
                note=(
                    f"Initialized generator(year={valid_year}, start={valid_start}, "
                    f"reserved={sorted(reserved_set)}). Waiting for first next() to prime."
                ),
            )

    def reset(self) -> Dict[str, Any]:
        """Clear generated state and re-initialize a fresh generator with current settings."""
        with self._lock:
            reserved_copy = set(self.reserved)
            return self._reset_locked(
                year=self.year,
                start=self.start,
                reserved=reserved_copy,
                note=(
                    f"Session reset: cleared generated IDs and skipped numbers. "
                    f"Fresh generator(year={self.year}, start={self.start}, "
                    f"reserved={sorted(reserved_copy)}) is ready."
                ),
            )

    def _record_yielded_ids(self, ids: List[str], expected_start: Optional[int] = None) -> None:
        """Update counter, last_id, generated list, and skipped reserved numbers."""
        probe = expected_start if expected_start is not None else self.current_counter
        for item in ids:
            seq = int(item.rsplit("-", 1)[1])
            while probe < seq:
                if probe in self.reserved and probe not in self.skipped_numbers:
                    self.skipped_numbers.append(probe)
                probe += 1
            probe = seq + 1
            self.last_id = item
            self.generated_ids.append(item)
        self.current_counter = probe

    def next_one(self) -> Dict[str, Any]:
        """Pull a single order ID using ``next(gen)``."""
        with self._lock:
            gen = self._require_generator()
            try:
                order_id = next(gen)
            except StopIteration:
                self.exhausted = True
                self.last_note = (
                    f"Reached maximum 5-digit sequence ({MAX_SEQUENCE}). "
                    "Generator stopped; re-initialize to start a new sequence."
                )
                return self._snapshot_locked()

            self.primed = True
            self._record_yielded_ids([order_id])
            self.last_note = f"next(gen) yielded {order_id}."
            return self._snapshot_locked()

    def generate_batch(self, count: int, method: str = "loop") -> Dict[str, Any]:
        """Pull up to ``count`` IDs using either a ``for`` loop or ``itertools.islice``."""
        with self._lock:
            gen = self._require_generator()
            if method == "islice":
                batch = generate_with_islice(gen, count)
                label = f"itertools.islice(gen, {count})"
            else:
                batch = generate_with_loop(gen, count)
                label = f"for-loop ({count})"

            if batch:
                self.primed = True
                self._record_yielded_ids(batch)

            if len(batch) < count:
                self.exhausted = True
                self.last_note = (
                    f"{label} produced {len(batch)} ID(s) before reaching the "
                    f"5-digit maximum ({MAX_SEQUENCE})."
                )
            else:
                self.last_note = f"{label} generated {len(batch)} ID(s)."
            return self._snapshot_locked()

    def send_reset(self, raw_value: Any) -> Dict[str, Any]:
        """Reset the generator counter using ``gen.send(value)``.

        If the generator has not been primed yet, automatically primes it with
        ``next(gen)`` first (avoiding Python's ``TypeError`` on unstarted generators)
        and records a friendly explanatory note for the UI.
        """
        with self._lock:
            gen = self._require_generator()
            reset_num = validate_sequence_number(raw_value, field_name="Reset counter")

            auto_primed_note = ""
            if not self.primed:
                try:
                    prime_generator(gen)
                except StopIteration:
                    self.exhausted = True
                    self.last_note = (
                        f"Cannot reset: generator already exceeded {MAX_SEQUENCE} during priming."
                    )
                    return self._snapshot_locked()
                self.primed = True
                auto_primed_note = (
                    "Note: Generator was not started yet, so it was auto-primed with next() "
                    "first (Python only allows send(non-None) after the first yield). "
                )

            try:
                reset_id = gen.send(reset_num)
            except StopIteration:
                self.exhausted = True
                self.last_note = (
                    f"{auto_primed_note}Counter reset to {reset_num} skipped past {MAX_SEQUENCE}; "
                    "generator stopped."
                )
                return self._snapshot_locked()

            self._record_yielded_ids([reset_id], expected_start=reset_num)
            self.last_note = (
                f"{auto_primed_note}gen.send({reset_num}) reset counter and yielded {reset_id}."
            )
            return self._snapshot_locked()

    def snapshot(self) -> Dict[str, Any]:
        """Return a JSON-serializable snapshot of the current session state."""
        with self._lock:
            return self._snapshot_locked()

    def _require_generator(self) -> Generator[str, Optional[int], None]:
        if self._gen is None:
            raise ValueError("Generator has not been initialized yet.")
        if self.exhausted:
            raise ValueError(
                f"Generator has reached the {MAX_SEQUENCE} limit and stopped. "
                "Click 'Initialize Generator' to start a fresh sequence."
            )
        return self._gen

    def _snapshot_locked(self) -> Dict[str, Any]:
        if self.exhausted:
            status = "Stopped (Max 99999 reached)"
        elif not self.primed:
            status = "Ready (Unprimed)"
        else:
            status = "Active (Paused at yield)"

        return {
            "status": status,
            "year": self.year,
            "start": self.start,
            "reserved": sorted(self.reserved),
            "primed": self.primed,
            "exhausted": self.exhausted,
            "current_counter": self.current_counter,
            "last_id": self.last_id,
            "total_generated": len(self.generated_ids),
            "generated_ids": list(self.generated_ids),
            "skipped_numbers": sorted(self.skipped_numbers),
            "note": self.last_note,
        }
