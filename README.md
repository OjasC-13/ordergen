# ORDERGEN — Order-ID Generator with Controlled State

A responsive Flask web application and Python package demonstrating **generator state**, two-way **`send()`** resets, **generator expressions**, and **`itertools.islice`** for retail order-ID generation (`ORD-<YYYY>-<NNNNN>`).

---

## Features

- **Stateful Python Generator (`ordergen/generator.py`):**
  - Produces zero-padded 5-digit IDs (`ORD-2026-00001` up to `ORD-2026-99999`).
  - Skips audit-reserved numbers (e.g., `{3, 4, 9}`).
  - Supports resetting the counter dynamically via `gen.send(value)` and normal advancement via `next(gen)` / `gen.send(None)`.
  - Stops cleanly when exceeding the 5-digit maximum (`99999`).
  - Web session wrapper (`StatefulOrderSession`) automatically primes unstarted generators before `send()` and displays a friendly note.
- **Strict Input Validation (`ordergen/validators.py`):** Validates 4-digit integer years (`1000..9999`), starting numbers (`1..99999`), and positive integer reserved sets, raising clear `ValueError` messages on invalid input.
- **Interactive Demos (`ordergen/demos.py`):**
  - **Task 1:** 10 IDs via `for` loop + 5 IDs via `itertools.islice` + `send()` reset.
  - **Task 2:** Generator expression `(n ** 2 for n in range(1, 11))` vs. list comprehension `[n ** 2 for n in range(1, 11)]` with `sys.getsizeof()` comparison.
  - **Task 3:** One-click test runner for Typical, Boundary, and Invalid input sets.
- **Responsive Single-Page Web UI (`templates/index.html`, `static/style.css`, `static/app.js`):**
  - Per-session stateful playground, dark/light theme toggle, copy-to-clipboard, CSV export (`order_ids.csv`), and zero page reloads via `fetch`.

---

## Project Structure

```text
ordergen/
├── app.py                  # Flask routes only
├── ordergen/
│   ├── __init__.py
│   ├── generator.py        # order_id_generator + helpers & session controller
│   ├── validators.py       # Input validation only
│   └── demos.py            # Task 1, Task 2 (squares), and Task 3 test demos
├── templates/
│   └── index.html          # Responsive single-page UI
├── static/
│   ├── style.css           # Flexbox/Grid responsive layout + dark/light themes
│   └── app.js              # Interactive fetch client + copy/CSV export
├── tests/
│   └── test_generator.py   # Pytest suite (typical, boundary, invalid, Flask API)
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Screenshots

> *Placeholder: Add screenshots of the Generator Playground (Light/Dark mode), Squares Comparison, and Test Cases table here.*
> - `docs/screenshots/playground.png` *(optional)*
> - `docs/screenshots/squares-comparison.png` *(optional)*

---

## Setup & Running Locally

```bash
# 1. Create and activate a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the Flask web application
python app.py
```

Open **http://127.0.0.1:5000** in your browser.  
*(You can override the port with `PORT=8000 python app.py`.)*

---

## API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the single-page web interface |
| `GET` | `/api/state` | Returns the active session's generator state |
| `POST` | `/api/init` | Initializes a fresh generator (`year`, `start`, `reserved`) |
| `POST` | `/api/next` | Pulls 1 order ID via `next(gen)` |
| `POST` | `/api/loop` | Pulls `count` IDs (default `10`) using a `for` loop |
| `POST` | `/api/islice` | Pulls `count` IDs (default `5`) using `itertools.islice` |
| `POST` | `/api/send` | Resets counter via `gen.send(value)` (auto-primes if needed) |
| `POST` | `/api/reset` | Clears generated IDs/skipped history and re-initializes the generator |
| `GET` | `/api/demos/task1` | Runs Task 1 (`loop`, `islice`, and `send(1)`) |
| `GET` | `/api/demos/squares?limit=10` | Compares squares generator expression vs. list comprehension |
| `GET` | `/api/demos/tests` | Executes Typical, Boundary, and Invalid test cases |

---

## Sample Outputs

### Task 1 (`year=2026`, `start=1`, `reserved={3, 4, 9}`)

- **10 IDs via `for` loop:**
  `['ORD-2026-00001', 'ORD-2026-00002', 'ORD-2026-00005', 'ORD-2026-00006', 'ORD-2026-00007', 'ORD-2026-00008', 'ORD-2026-00010', 'ORD-2026-00011', 'ORD-2026-00012', 'ORD-2026-00013']`
- **Next 5 IDs via `itertools.islice`:**
  `['ORD-2026-00014', 'ORD-2026-00015', 'ORD-2026-00016', 'ORD-2026-00017', 'ORD-2026-00018']`
- **Reset via `gen.send(1)` + 5 `islice` IDs:**
  `gen.send(1) -> 'ORD-2026-00001'`, followed by `['ORD-2026-00002', 'ORD-2026-00005', 'ORD-2026-00006', 'ORD-2026-00007', 'ORD-2026-00008']`

### Task 2 (Squares up to 10)

- **Generator expression `(n ** 2 for n in range(1, 11))`:**
  - 1st pass: `[1, 4, 9, 16, 25, 36, 49, 64, 81, 100]`
  - 2nd pass: `[]` (exhausted)
  - Memory (`sys.getsizeof`): `112 bytes`
- **List comprehension `[n ** 2 for n in range(1, 11)]`:**
  - Output: `[1, 4, 9, 16, 25, 36, 49, 64, 81, 100]` (reusable & indexable)
  - Memory (`sys.getsizeof`): `184 bytes`

---

## Running Tests

```bash
pytest -v
```

Observed test run:

```text
32 passed in 0.27s
```

Covers typical sequences, 5-digit `99999` limit boundary, starting/sending onto reserved numbers, unprimed `send()` behavior, invalid inputs (`ValueError`), demos, and Flask `test_client()` endpoints.

---

## Analytical Questions & Written Answers

### Q1. Explain how `send()` works and why the generator must have been started before sending a value.

In Python, `yield` works in two directions: it pauses the generator to send a value out to the caller, and when resumed with `gen.send(v)`, the paused `yield` expression itself evaluates to `v`. In `order_id_generator`, the line `value = yield order_id` receives `v` into `value`, resets the internal counter to `v`, skips any reserved numbers, and immediately yields the next order ID.

**Why it must be started first:** When a generator object is first created, Python pauses it *before* the very first line of the function body—it has not reached any `yield` expression yet. Because there is no paused `yield` waiting to receive an incoming value, calling `gen.send(50)` immediately raises `TypeError: can't send non-None value to a just-started generator`. You must start (prime) it first with `next(gen)` or `gen.send(None)` so execution reaches the first `yield`.

### Q2. Explain how you would persist the counter between program runs.

1. **JSON File with Atomic Writes:** Save a small JSON file (for example `{"year": 2026, "last_counter": 13, "reserved": [3, 4, 9]}`) whenever an ID is generated or reset. Write the new data to a temporary file first and replace the target file with `os.replace()` so a sudden crash cannot corrupt the saved state.
2. **SQLite or Redis:** Store the active `year` and `last_counter` in an SQLite table or Redis key updated inside a transaction so state survives restarts cleanly.
3. **Restoring on Startup:** Load the saved `year` and `last_counter` when the program starts. If it is still the same year, initialize `order_id_generator(year=saved_year, start=last_counter + 1, reserved=...)`. If a new calendar year has begun, restart with `start=1`.

### Q3. What are the main limitations of your solution, and how would you improve it for real-world use?

- **Main Limitations:**
  - **In-memory state:** Generator state lives in server RAM; restarting the Flask process clears active counters.
  - **Single-process & not multi-worker safe:** A Python generator cannot be shared safely across multiple Gunicorn workers or separate app servers without race conditions.
  - **5-digit limit (`99999`):** High-volume retail systems exceeding 99,999 orders in a year will hit the cap and stop.
  - **Static reserved set & manual year:** Adding new audit-reserved numbers mid-year or rolling over on January 1 requires re-initializing the generator.
- **Real-World Improvements:**
  - Use a database `SEQUENCE` or row-level locks (`SELECT ... FOR UPDATE`) per year for safe concurrent, multi-worker ID generation.
  - Load reserved audit numbers dynamically from a database table.
  - Automatically detect calendar year changes using UTC timestamps so January 1 rollovers happen without manual intervention.
  - Add structured audit logging, persistent storage, and automated unit/integration tests in CI.
