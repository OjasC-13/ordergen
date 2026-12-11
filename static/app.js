(() => {
  "use strict";

  const banner = document.getElementById("feedback-banner");
  const statusPill = document.getElementById("header-status-pill");
  const configBadge = document.getElementById("state-config-badge");
  const stateCounter = document.getElementById("state-counter");
  const stateLastId = document.getElementById("state-last-id");
  const stateTotal = document.getElementById("state-total");
  const stateReserved = document.getElementById("state-reserved");
  const stateSkipped = document.getElementById("state-skipped");
  const generatedList = document.getElementById("generated-list");
  const themeToggle = document.getElementById("theme-toggle");

  let latestIds = [];

  // Dark / Light Theme Toggle
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    themeToggle.textContent = theme === "dark" ? "Light Mode" : "Dark Mode";
    window.localStorage.setItem("ordergen_theme", theme);
  }

  const savedTheme = window.localStorage.getItem("ordergen_theme") || "light";
  applyTheme(savedTheme);

  themeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme");
    applyTheme(current === "dark" ? "light" : "dark");
  });

  function showBanner(message, type = "info") {
    if (!message) {
      banner.className = "banner hidden";
      banner.textContent = "";
      return;
    }
    banner.className = `banner banner-${type}`;
    banner.textContent = message;
  }

  async function requestJson(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      const error = new Error(data.error || "Request failed.");
      error.state = data.state || null;
      throw error;
    }
    return data;
  }

  function renderChips(container, values, emptyText) {
    container.innerHTML = "";
    if (!values || values.length === 0) {
      const empty = document.createElement("span");
      empty.className = "muted";
      empty.textContent = emptyText;
      container.appendChild(empty);
      return;
    }
    values.forEach((val) => {
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.textContent = String(val);
      container.appendChild(chip);
    });
  }

  function renderState(state) {
    if (!state) return;

    statusPill.textContent = state.status;
    if (state.exhausted) {
      statusPill.className = "status-pill pill-stopped";
    } else if (state.primed) {
      statusPill.className = "status-pill pill-active";
    } else {
      statusPill.className = "status-pill pill-ready";
    }

    configBadge.textContent = `year=${state.year} | start=${state.start}`;
    stateCounter.textContent = String(state.current_counter);
    stateLastId.textContent = state.last_id || "\u2014";
    stateTotal.textContent = String(state.total_generated);

    renderChips(stateReserved, state.reserved, "None");
    renderChips(stateSkipped, state.skipped_numbers, "None yet");

    latestIds = state.generated_ids || [];
    generatedList.innerHTML = "";
    if (latestIds.length === 0) {
      const empty = document.createElement("p");
      empty.className = "muted";
      empty.textContent = "No order IDs generated yet. Click Next ID, Generate 10, or Generate 5.";
      generatedList.appendChild(empty);
    } else {
      latestIds.forEach((id) => {
        const li = document.createElement("li");
        li.textContent = id;
        generatedList.appendChild(li);
      });
      generatedList.scrollTop = generatedList.scrollHeight;
    }

    if (state.note) {
      showBanner(state.note, "info");
    }
  }

  // Tab navigation
  const tabButtons = document.querySelectorAll(".tab-btn");
  const tabPanels = document.querySelectorAll(".tab-panel");

  tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      tabButtons.forEach((b) => {
        const active = b === btn;
        b.classList.toggle("active", active);
        b.setAttribute("aria-selected", String(active));
      });
      tabPanels.forEach((panel) => {
        const active = panel.id === `tab-${target}`;
        panel.classList.toggle("active", active);
        panel.hidden = !active;
      });
      if (target === "squares") loadSquares();
      if (target === "tests") loadTestCases();
    });
  });

  // Playground actions
  document.getElementById("init-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    showBanner(null);
    const year = document.getElementById("input-year").value;
    const start = document.getElementById("input-start").value;
    const reserved = document.getElementById("input-reserved").value;

    try {
      const data = await requestJson("/api/init", {
        method: "POST",
        body: JSON.stringify({ year, start, reserved }),
      });
      renderState(data.state);
    } catch (err) {
      showBanner(err.message, "error");
      if (err.state) renderState(err.state);
    }
  });

  document.getElementById("btn-task1-preset").addEventListener("click", () => {
    document.getElementById("input-year").value = "2026";
    document.getElementById("input-start").value = "1";
    document.getElementById("input-reserved").value = "3, 4, 9";
    document.getElementById("input-send").value = "1";
    showBanner("Loaded Task 1 preset (year=2026, start=1, reserved={3, 4, 9}). Click Initialize Generator to apply.", "info");
  });

  async function runAction(endpoint, payload = {}) {
    showBanner(null);
    try {
      const data = await requestJson(endpoint, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      renderState(data.state);
    } catch (err) {
      showBanner(err.message, "error");
    }
  }

  document.getElementById("btn-next").addEventListener("click", () => runAction("/api/next"));
  document.getElementById("btn-loop").addEventListener("click", () => runAction("/api/loop", { count: 10 }));
  document.getElementById("btn-islice").addEventListener("click", () => runAction("/api/islice", { count: 5 }));
  document.getElementById("btn-reset-session").addEventListener("click", () => runAction("/api/reset"));

  document.getElementById("send-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const value = document.getElementById("input-send").value;
    runAction("/api/send", { value });
  });

  // Task 1 full demo card
  const task1Card = document.getElementById("task1-summary-card");
  const task1Body = document.getElementById("task1-summary-body");

  document.getElementById("btn-run-task1").addEventListener("click", async () => {
    try {
      const data = await requestJson("/api/demos/task1");
      const res = data.result;
      task1Body.innerHTML = `
        <div class="metric-box">
          <h3>(a) 10 IDs via <code>for</code> loop</h3>
          <p class="mono">${res.loop_ids.join("<br>")}</p>
        </div>
        <div class="metric-box">
          <h3>(b) Next 5 IDs via <code>itertools.islice</code></h3>
          <p class="mono">${res.islice_ids.join("<br>")}</p>
        </div>
        <div class="metric-box">
          <h3>(c) Reset via <code>gen.send(1)</code> + 5 <code>islice</code></h3>
          <p class="mono">send(1) &rarr; ${res.send_reset_id}<br>${res.after_reset_islice.join("<br>")}</p>
        </div>
      `;
      task1Card.classList.remove("hidden");
    } catch (err) {
      showBanner(err.message, "error");
    }
  });

  document.getElementById("btn-close-task1").addEventListener("click", () => {
    task1Card.classList.add("hidden");
  });

  // Copy to Clipboard & Download CSV
  document.getElementById("btn-copy-ids").addEventListener("click", async () => {
    if (latestIds.length === 0) {
      showBanner("No generated IDs to copy yet.", "error");
      return;
    }
    try {
      await navigator.clipboard.writeText(latestIds.join("\n"));
      showBanner(`Copied ${latestIds.length} order ID(s) to clipboard.`, "info");
    } catch {
      showBanner("Clipboard access was blocked by the browser.", "error");
    }
  });

  document.getElementById("btn-download-csv").addEventListener("click", () => {
    if (latestIds.length === 0) {
      showBanner("No generated IDs to export yet.", "error");
      return;
    }
    const rows = ["index,order_id", ...latestIds.map((id, idx) => `${idx + 1},${id}`)];
    const blob = new Blob([rows.join("\n") + "\n"], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "order_ids.csv";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    showBanner(`Downloaded order_ids.csv (${latestIds.length} rows).`, "info");
  });

  // Task 2: Squares comparison
  async function loadSquares() {
    const limit = document.getElementById("squares-limit").value;
    const grid = document.getElementById("squares-grid");
    const explanation = document.getElementById("squares-explanation");

    try {
      const data = await requestJson(`/api/demos/squares?limit=${encodeURIComponent(limit)}`);
      const res = data.result;
      const genPreview =
        res.generator_output.length > 12
          ? `[${res.generator_output.slice(0, 6).join(", ")}, ..., ${res.generator_output.slice(-2).join(", ")}] (${res.generator_output.length} items)`
          : `[${res.generator_output.join(", ")}]`;
      const listPreview =
        res.list_output.length > 12
          ? `[${res.list_output.slice(0, 6).join(", ")}, ..., ${res.list_output.slice(-2).join(", ")}] (${res.list_output.length} items)`
          : `[${res.list_output.join(", ")}]`;

      grid.innerHTML = `
        <div class="metric-box">
          <h3>Generator Expression (Lazy)</h3>
          <div class="metric-row"><span>Expression</span><code>${res.generator_expr}</code></div>
          <div class="metric-row"><span>Memory (<code>sys.getsizeof</code>)</span><strong>${res.generator_memory_bytes} bytes</strong></div>
          <div class="metric-row"><span>1st Pass Output</span><span class="mono">${genPreview}</span></div>
          <div class="metric-row"><span>2nd Pass Output</span><span class="mono">[] (exhausted)</span></div>
        </div>
        <div class="metric-box">
          <h3>List Comprehension (Eager)</h3>
          <div class="metric-row"><span>Expression</span><code>${res.list_comp}</code></div>
          <div class="metric-row"><span>Memory (<code>sys.getsizeof</code>)</span><strong>${res.list_memory_bytes} bytes</strong></div>
          <div class="metric-row"><span>1st Pass Output</span><span class="mono">${listPreview}</span></div>
          <div class="metric-row"><span>2nd Pass Output</span><span class="mono">Reusable &amp; indexable</span></div>
        </div>
      `;
      explanation.textContent = res.explanation;
    } catch (err) {
      showBanner(err.message, "error");
    }
  }

  document.getElementById("btn-compare-squares").addEventListener("click", loadSquares);
  document.getElementById("squares-limit").addEventListener("change", loadSquares);

  // Task 3: Test Runner Table
  async function loadTestCases() {
    const tbody = document.getElementById("tests-tbody");
    try {
      const data = await requestJson("/api/demos/tests");
      tbody.innerHTML = "";
      data.cases.forEach((row) => {
        const tr = document.createElement("tr");

        const tdCase = document.createElement("td");
        tdCase.textContent = row.case;

        const tdCat = document.createElement("td");
        tdCat.textContent = row.category;

        const tdInput = document.createElement("td");
        tdInput.className = "mono";
        tdInput.textContent = row.input;

        const tdOut = document.createElement("td");
        tdOut.className = "mono";
        tdOut.textContent = row.output;

        const tdStatus = document.createElement("td");
        const badge = document.createElement("span");
        badge.className = `badge ${row.passed ? "badge-pass" : "badge-fail"}`;
        badge.textContent = row.passed ? "PASS" : "FAIL";
        tdStatus.appendChild(badge);

        tr.append(tdCase, tdCat, tdInput, tdOut, tdStatus);
        tbody.appendChild(tr);
      });
    } catch (err) {
      showBanner(err.message, "error");
    }
  }

  document.getElementById("btn-run-tests").addEventListener("click", loadTestCases);

  // Load initial state on page load
  requestJson("/api/state")
    .then((data) => renderState(data.state))
    .catch((err) => showBanner(err.message, "error"));
})();
