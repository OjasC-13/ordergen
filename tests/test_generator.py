"""Pytest suite for ORDERGEN covering typical, boundary, invalid, demo, and Flask API cases."""

import sys
from pathlib import Path

import pytest

# Ensure project root is importable whether invoked via `pytest` or `python -m pytest`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app
from ordergen import (
    StatefulOrderSession,
    generate_with_islice,
    generate_with_loop,
    order_id_generator,
    prime_generator,
    run_squares_demo,
    run_task1_demo,
    run_test_cases_demo,
)


class TestTypicalGeneratorBehavior:
    """Typical inputs: Task 1 sequence, loop, islice, and send() resets."""

    def test_task1_loop_and_islice_skip_reserved(self) -> None:
        gen = order_id_generator(year=2026, start=1, reserved={3, 4, 9})
        loop_ids = generate_with_loop(gen, 10)
        assert loop_ids == [
            "ORD-2026-00001",
            "ORD-2026-00002",
            "ORD-2026-00005",
            "ORD-2026-00006",
            "ORD-2026-00007",
            "ORD-2026-00008",
            "ORD-2026-00010",
            "ORD-2026-00011",
            "ORD-2026-00012",
            "ORD-2026-00013",
        ]

        islice_ids = generate_with_islice(gen, 5)
        assert islice_ids == [
            "ORD-2026-00014",
            "ORD-2026-00015",
            "ORD-2026-00016",
            "ORD-2026-00017",
            "ORD-2026-00018",
        ]

    def test_send_resets_counter_and_send_none_advances(self) -> None:
        gen = order_id_generator(year=2026, start=1, reserved={3, 4, 9})
        assert prime_generator(gen) == "ORD-2026-00001"
        assert gen.send(None) == "ORD-2026-00002"
        assert gen.send(50) == "ORD-2026-00050"
        assert next(gen) == "ORD-2026-00051"


class TestBoundaryCases:
    """Boundary inputs: 99999 ceiling, reserved start, send onto reserved, unprimed send."""

    def test_stops_cleanly_at_99999_limit(self) -> None:
        gen = order_id_generator(year=2026, start=99998, reserved=set())
        ids = generate_with_islice(gen, 5)
        assert ids == ["ORD-2026-99998", "ORD-2026-99999"]
        with pytest.raises(StopIteration):
            next(gen)

    def test_start_on_reserved_numbers_skips_ahead(self) -> None:
        gen = order_id_generator(year=2026, start=1, reserved={1, 2})
        assert generate_with_loop(gen, 3) == [
            "ORD-2026-00003",
            "ORD-2026-00004",
            "ORD-2026-00005",
        ]

    def test_send_onto_reserved_skips_to_next_valid(self) -> None:
        gen = order_id_generator(year=2026, start=1, reserved={3, 4, 9})
        assert next(gen) == "ORD-2026-00001"
        assert gen.send(3) == "ORD-2026-00005"
        assert next(gen) == "ORD-2026-00006"

    def test_send_non_none_before_priming_raises_type_error(self) -> None:
        gen = order_id_generator(year=2026, start=1, reserved={3, 4, 9})
        with pytest.raises(TypeError):
            gen.send(10)


class TestInvalidInputs:
    """Invalid inputs: bad types, negative/out-of-range numbers, invalid send values."""

    @pytest.mark.parametrize("bad_year", ["abc", 999, 10000, True, None, 2026.5])
    def test_invalid_year_raises_value_error(self, bad_year) -> None:
        with pytest.raises(ValueError):
            order_id_generator(year=bad_year, start=1, reserved=set())

    @pytest.mark.parametrize("bad_start", [-5, 0, 100000, "1", False])
    def test_invalid_start_raises_value_error(self, bad_start) -> None:
        with pytest.raises(ValueError):
            order_id_generator(year=2026, start=bad_start, reserved=set())

    @pytest.mark.parametrize("bad_reserved", [{"x", 3}, {0}, {-1}, "3,4", {"a": 1}])
    def test_invalid_reserved_raises_value_error(self, bad_reserved) -> None:
        with pytest.raises(ValueError):
            order_id_generator(year=2026, start=1, reserved=bad_reserved)

    @pytest.mark.parametrize("bad_reset", [0, -10, 100000, "50", True])
    def test_invalid_send_value_raises_value_error(self, bad_reset) -> None:
        gen = order_id_generator(year=2026, start=1, reserved=set())
        next(gen)
        with pytest.raises(ValueError):
            gen.send(bad_reset)


class TestDemosAndSession:
    """Demos (Tasks 1-3) and StatefulOrderSession auto-priming."""

    def test_task1_squares_and_test_case_demos(self) -> None:
        t1 = run_task1_demo()
        assert len(t1["loop_ids"]) == 10
        assert len(t1["islice_ids"]) == 5
        assert t1["send_reset_id"] == "ORD-2026-00001"

        sq = run_squares_demo(limit=10)
        assert sq["generator_output"] == [1, 4, 9, 16, 25, 36, 49, 64, 81, 100]
        assert sq["generator_second_pass"] == []
        assert sq["list_output"] == sq["generator_output"]

        cases = run_test_cases_demo()
        assert len(cases) >= 3
        assert all(case["passed"] for case in cases)

    def test_session_auto_primes_on_unstarted_send(self) -> None:
        session = StatefulOrderSession()
        snap = session.send_reset(25)
        assert snap["primed"] is True
        assert snap["last_id"] == "ORD-2026-00025"
        assert "auto-primed" in snap["note"].lower()

    def test_session_reset_clears_history_and_reinitializes(self) -> None:
        session = StatefulOrderSession()
        session.initialize(year=2027, start=99997, reserved={99998})
        session.generate_batch(count=5, method="loop")
        assert session.exhausted is True
        assert session.generated_ids == ["ORD-2027-99997", "ORD-2027-99999"]
        assert session.skipped_numbers == [99998]

        snap = session.reset()
        assert snap["year"] == 2027
        assert snap["start"] == 99997
        assert snap["reserved"] == [99998]
        assert snap["primed"] is False
        assert snap["exhausted"] is False
        assert snap["current_counter"] == 99997
        assert snap["last_id"] is None
        assert snap["total_generated"] == 0
        assert snap["generated_ids"] == []
        assert snap["skipped_numbers"] == []
        assert "reset" in snap["note"].lower()

        next_snap = session.next_one()
        assert next_snap["last_id"] == "ORD-2027-99997"


class TestFlaskAPI:
    """End-to-end Flask test client tests verifying stateful endpoints and UI."""

    def test_index_and_stateful_api_flow(self) -> None:
        client = app.test_client()

        home = client.get("/")
        assert home.status_code == 200
        assert b"ORDERGEN" in home.data
        assert b"btn-reset-session" in home.data

        # Initialize Task 1 generator
        res = client.post("/api/init", json={"year": "2026", "start": "1", "reserved": "3, 4, 9"})
        assert res.status_code == 200
        assert res.get_json()["state"]["primed"] is False

        # Calling send() before next() auto-primes and returns a friendly note
        res = client.post("/api/send", json={"value": "5"})
        assert res.status_code == 200
        state = res.get_json()["state"]
        assert state["last_id"] == "ORD-2026-00005"
        assert "auto-primed" in state["note"].lower()

        # Pull 10 via loop and 5 via islice
        res = client.post("/api/loop", json={"count": 10})
        assert res.status_code == 200
        assert res.get_json()["state"]["total_generated"] == 11

        res = client.post("/api/islice", json={"count": 5})
        assert res.status_code == 200
        assert res.get_json()["state"]["total_generated"] == 16

        # Reset session clears generated history and restores fresh generator
        res = client.post("/api/reset", json={})
        assert res.status_code == 200
        reset_state = res.get_json()["state"]
        assert reset_state["year"] == 2026
        assert reset_state["start"] == 1
        assert reset_state["reserved"] == [3, 4, 9]
        assert reset_state["primed"] is False
        assert reset_state["exhausted"] is False
        assert reset_state["current_counter"] == 1
        assert reset_state["last_id"] is None
        assert reset_state["total_generated"] == 0
        assert reset_state["generated_ids"] == []
        assert reset_state["skipped_numbers"] == []

        # Fresh generator yields from start=1 again
        res = client.post("/api/next", json={})
        assert res.status_code == 200
        assert res.get_json()["state"]["last_id"] == "ORD-2026-00001"

    def test_invalid_api_inputs_return_400(self) -> None:
        client = app.test_client()
        res = client.post("/api/init", json={"year": "abc", "start": "1", "reserved": ""})
        assert res.status_code == 400
        assert res.get_json()["ok"] is False

        res = client.post("/api/init", json={"year": "2026", "start": "-5", "reserved": ""})
        assert res.status_code == 400

    def test_demo_endpoints(self) -> None:
        client = app.test_client()
        assert client.get("/api/demos/task1").status_code == 200
        assert client.get("/api/demos/squares?limit=10").status_code == 200
        tests_resp = client.get("/api/demos/tests")
        assert tests_resp.status_code == 200
        assert all(row["passed"] for row in tests_resp.get_json()["cases"])
