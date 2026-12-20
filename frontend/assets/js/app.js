/**
 * StudyFlow Frontend Starter (Part 01 Foundation)
 * Verifies local frontend <-> FastAPI backend connectivity.
 */

const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

const statusTextEl = document.getElementById("status-text");
const outputEl = document.getElementById("response-output");
const checkHealthBtn = document.getElementById("check-health-btn");
const checkDbBtn = document.getElementById("check-db-btn");

function setStatus(message, level = "") {
  statusTextEl.textContent = message;
  statusTextEl.className = level ? `status-text ${level}` : "status-text";
}

function renderPayload(data) {
  outputEl.textContent = JSON.stringify(data, null, 2);
}

async function fetchEndpoint(path, label) {
  setStatus(`Checking ${label}...`);
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      headers: { Accept: "application/json" },
    });
    const data = await response.json();
    renderPayload(data);

    if (response.ok) {
      setStatus(`${label}: OK (HTTP ${response.status})`, "ok");
    } else {
      setStatus(`${label}: Unavailable (HTTP ${response.status})`, "warn");
    }
  } catch (error) {
    setStatus(
      `Could not reach ${API_BASE_URL}${path}. Ensure the FastAPI server is running.`,
      "err"
    );
    renderPayload({ error: error.message });
  }
}

checkHealthBtn.addEventListener("click", () =>
  fetchEndpoint("/health", "API Health")
);
checkDbBtn.addEventListener("click", () =>
  fetchEndpoint("/health/db", "Database Health")
);

// Automatically check API liveness on page load.
fetchEndpoint("/health", "API Health");
