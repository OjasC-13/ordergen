"""Flask web application for ORDERGEN.

Responsibility:
    Defines Flask routes and JSON API endpoints only. All generator state,
    validation, and demo computations are delegated to the ``ordergen`` package.
"""

import os
import threading
import uuid
from typing import Dict

from flask import Flask, jsonify, render_template, request, session

from ordergen import (
    StatefulOrderSession,
    coerce_int_input,
    parse_reserved_input,
    run_squares_demo,
    run_task1_demo,
    run_test_cases_demo,
)

app = Flask(__name__)
app.secret_key = os.environ.get("ORDERGEN_SECRET_KEY", "ordergen-dev-session-key")

_SESSION_LOCK = threading.Lock()
_SESSIONS: Dict[str, StatefulOrderSession] = {}


def _get_session_controller() -> StatefulOrderSession:
    """Return the ``StatefulOrderSession`` bound to the caller's Flask session."""
    sid = session.get("sid")
    if not sid:
        sid = uuid.uuid4().hex
        session["sid"] = sid

    with _SESSION_LOCK:
        if sid not in _SESSIONS:
            _SESSIONS[sid] = StatefulOrderSession()
        return _SESSIONS[sid]


@app.route("/", methods=["GET"])
def index():
    """Render the single-page ORDERGEN web interface."""
    return render_template("index.html")


@app.route("/api/state", methods=["GET"])
def api_state():
    """Return the current stateful generator snapshot for this session."""
    controller = _get_session_controller()
    return jsonify({"ok": True, "state": controller.snapshot()})


@app.route("/api/init", methods=["POST"])
def api_init():
    """Initialize (or re-initialize) the session's order-ID generator."""
    controller = _get_session_controller()
    payload = request.get_json(silent=True) or {}

    try:
        year = coerce_int_input(payload.get("year", 2026), field_name="Year")
        start = coerce_int_input(payload.get("start", 1), field_name="Starting number")
        reserved = parse_reserved_input(payload.get("reserved", ""))
        state = controller.initialize(year=year, start=start, reserved=reserved)
        return jsonify({"ok": True, "state": state})
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc), "state": controller.snapshot()}), 400


@app.route("/api/next", methods=["POST"])
def api_next():
    """Pull one order ID using ``next(gen)``."""
    controller = _get_session_controller()
    try:
        state = controller.next_one()
        return jsonify({"ok": True, "state": state})
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc), "state": controller.snapshot()}), 400


@app.route("/api/loop", methods=["POST"])
def api_loop():
    """Generate a batch of IDs (default 10) using a ``for`` loop."""
    controller = _get_session_controller()
    payload = request.get_json(silent=True) or {}
    try:
        count = coerce_int_input(payload.get("count", 10), field_name="Loop count")
        if count < 1 or count > 200:
            raise ValueError("Loop count must be between 1 and 200.")
        state = controller.generate_batch(count=count, method="loop")
        return jsonify({"ok": True, "state": state})
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc), "state": controller.snapshot()}), 400


@app.route("/api/islice", methods=["POST"])
def api_islice():
    """Generate a batch of IDs (default 5) using ``itertools.islice``."""
    controller = _get_session_controller()
    payload = request.get_json(silent=True) or {}
    try:
        count = coerce_int_input(payload.get("count", 5), field_name="islice count")
        if count < 1 or count > 200:
            raise ValueError("islice count must be between 1 and 200.")
        state = controller.generate_batch(count=count, method="islice")
        return jsonify({"ok": True, "state": state})
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc), "state": controller.snapshot()}), 400


@app.route("/api/send", methods=["POST"])
def api_send():
    """Reset the active generator counter via ``gen.send(value)``."""
    controller = _get_session_controller()
    payload = request.get_json(silent=True) or {}
    try:
        value = coerce_int_input(payload.get("value"), field_name="Reset counter")
        state = controller.send_reset(value)
        return jsonify({"ok": True, "state": state})
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc), "state": controller.snapshot()}), 400


@app.route("/api/demos/task1", methods=["GET"])
def api_demo_task1():
    """Return Task 1 demonstration output (loop + islice + send reset)."""
    return jsonify({"ok": True, "result": run_task1_demo()})


@app.route("/api/demos/squares", methods=["GET"])
def api_demo_squares():
    """Return Task 2 generator expression vs. list comprehension comparison."""
    raw_limit = request.args.get("limit", "10")
    try:
        limit = coerce_int_input(raw_limit, field_name="Squares limit")
        if limit > 100000:
            raise ValueError("Squares limit cannot exceed 100,000 in the web demo.")
        return jsonify({"ok": True, "result": run_squares_demo(limit=limit)})
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/demos/tests", methods=["GET"])
def api_demo_tests():
    """Run Task 3 typical, boundary, and invalid test cases and return table rows."""
    return jsonify({"ok": True, "cases": run_test_cases_demo()})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)
