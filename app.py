"""Flask web application for ORDERGEN.

Responsibility:
    Defines Flask routes and JSON API endpoints only. All generator state,
    validation, and demo computations are delegated to the ``ordergen`` package.
"""

import os
import socket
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


@app.route("/api/reset", methods=["POST"])
def api_reset():
    """Clear session history and re-initialize a fresh generator."""
    controller = _get_session_controller()
    state = controller.reset()
    return jsonify({"ok": True, "state": state})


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


def _is_port_available(host: str, port: int) -> bool:
    """Return True if ``host:port`` can be bound locally."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def _resolve_port(host: str = "127.0.0.1") -> int:
    """Use ``PORT`` if set; otherwise choose 5000 or an available fallback port.

    macOS Control Center (AirPlay Receiver) commonly occupies port 5000, so
    falling back to 5050+ prevents ``Address already in use`` startup failures.
    """
    raw_port = os.environ.get("PORT")
    if raw_port is not None:
        return int(raw_port)

    for candidate in (5000, *range(5050, 5061)):
        if _is_port_available(host, candidate):
            return candidate

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


if __name__ == "__main__":
    host = "127.0.0.1"
    port = _resolve_port(host)
    print(f"Starting ORDERGEN at http://{host}:{port}", flush=True)
    app.run(host=host, port=port, debug=False)
