/**
 * StudyFlow Authentication Client (Vanilla JS)
 * Uses HTTP-only session cookies (credentials: "include") and double-submit
 * CSRF header (`X-CSRF-Token`) read from the non-HttpOnly `sf_csrf` cookie.
 * No authentication secrets are ever stored in JavaScript or localStorage.
 */

(function () {
  "use strict";

  const API_BASE =
    window.STUDYFLOW_API_BASE || "http://127.0.0.1:8000/api/v1";
  const CSRF_COOKIE_NAME = "sf_csrf";

  function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split("; ") : [];
    for (const pair of cookies) {
      const idx = pair.indexOf("=");
      if (idx === -1) continue;
      const key = pair.slice(0, idx);
      if (key === name) {
        return decodeURIComponent(pair.slice(idx + 1));
      }
    }
    return "";
  }

  async function ensureCsrfToken() {
    let token = getCookie(CSRF_COOKIE_NAME);
    if (token) return token;

    try {
      const response = await fetch(`${API_BASE}/auth/csrf`, {
        method: "GET",
        credentials: "include",
      });
      if (response.ok) {
        const data = await response.json();
        return data.csrf_token || getCookie(CSRF_COOKIE_NAME);
      }
    } catch {
      // Handled by caller when submitting request.
    }
    return "";
  }

  async function apiRequest(path, { method = "GET", body = null, csrf = false } = {}) {
    const headers = { Accept: "application/json" };
    if (body !== null) {
      headers["Content-Type"] = "application/json";
    }
    if (csrf) {
      const token = await ensureCsrfToken();
      if (token) headers["X-CSRF-Token"] = token;
    }

    const response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      credentials: "include",
      body: body !== null ? JSON.stringify(body) : undefined,
    });

    let data = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }

    if (!response.ok) {
      let message = "Something went wrong. Please try again.";
      if (data && typeof data.detail === "string") {
        message = data.detail;
      } else if (data && Array.isArray(data.detail) && data.detail.length > 0) {
        message = data.detail[0].msg || message;
      }
      const err = new Error(message);
      err.status = response.status;
      err.data = data;
      throw err;
    }

    return data;
  }

  function showAlert(el, message, variant = "error") {
    if (!el) return;
    el.textContent = message;
    el.className = `auth-alert auth-alert--${variant} is-visible`;
  }

  function clearAlert(el) {
    if (!el) return;
    el.textContent = "";
    el.className = "auth-alert";
  }

  function validatePassword(password) {
    if (password.length < 8) {
      return "Password must be at least 8 characters long.";
    }
    if (!/[A-Z]/.test(password)) {
      return "Password must include at least one uppercase letter.";
    }
    if (!/[a-z]/.test(password)) {
      return "Password must include at least one lowercase letter.";
    }
    if (!/[0-9]/.test(password)) {
      return "Password must include at least one number.";
    }
    return "";
  }

  async function getCurrentUser() {
    try {
      return await apiRequest("/auth/me", { method: "GET" });
    } catch (err) {
      if (err.status === 401) return null;
      throw err;
    }
  }

  async function requireAuth({ redirectTo = "login.html" } = {}) {
    try {
      const user = await getCurrentUser();
      if (!user) {
        window.location.replace(redirectTo);
        return null;
      }
      return user;
    } catch {
      window.location.replace(redirectTo);
      return null;
    }
  }

  async function logout({ redirectTo = "login.html" } = {}) {
    try {
      await apiRequest("/auth/logout", { method: "POST", csrf: true });
    } catch {
      // Redirect even if session already expired.
    }
    window.location.replace(redirectTo);
  }

  window.StudyFlowAuth = {
    apiRequest,
    showAlert,
    clearAlert,
    validatePassword,
    getCurrentUser,
    requireAuth,
    logout,
  };
})();
