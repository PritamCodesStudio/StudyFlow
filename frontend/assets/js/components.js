/**
 * StudyFlow Design System — Reusable Interactive Controllers (Vanilla JS)
 * Handles Sidebar drawer, Dropdowns, Modals, Confirmation Dialogs, Tabs, and Toasts.
 */

(function () {
  "use strict";

  /* ------------------------------------------------------------------------
     1. Sidebar Mobile Drawer
     ------------------------------------------------------------------------ */
  function initSidebar() {
    const sidebar = document.querySelector("[data-sf-sidebar]");
    const backdrop = document.querySelector("[data-sf-sidebar-backdrop]");
    const openButtons = document.querySelectorAll("[data-sf-sidebar-open]");
    const closeButtons = document.querySelectorAll("[data-sf-sidebar-close]");

    if (!sidebar) return;

    function open() {
      sidebar.classList.add("is-open");
      if (backdrop) backdrop.classList.add("is-open");
      document.body.style.overflow = "hidden";
    }

    function close() {
      sidebar.classList.remove("is-open");
      if (backdrop) backdrop.classList.remove("is-open");
      document.body.style.overflow = "";
    }

    openButtons.forEach((btn) => btn.addEventListener("click", open));
    closeButtons.forEach((btn) => btn.addEventListener("click", close));
    if (backdrop) backdrop.addEventListener("click", close);

    // Close drawer when selecting a navigation item on mobile/tablet.
    sidebar.querySelectorAll(".sf-nav-item").forEach((item) => {
      item.addEventListener("click", () => {
        if (window.innerWidth <= 860 && sidebar.classList.contains("is-open")) {
          close();
        }
      });
    });

    window.addEventListener(
      "resize",
      () => {
        if (window.innerWidth > 860 && sidebar.classList.contains("is-open")) {
          close();
        }
      },
      { passive: true }
    );

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && sidebar.classList.contains("is-open")) {
        close();
      }
    });
  }

  /* ------------------------------------------------------------------------
     2. Dropdowns
     ------------------------------------------------------------------------ */
  function initDropdowns() {
    const dropdowns = document.querySelectorAll("[data-sf-dropdown]");

    function closeAll(except = null) {
      dropdowns.forEach((dd) => {
        if (dd !== except) {
          dd.classList.remove("is-open");
          const trigger = dd.querySelector(".sf-dropdown__trigger");
          if (trigger) trigger.setAttribute("aria-expanded", "false");
        }
      });
    }

    dropdowns.forEach((dd) => {
      const trigger = dd.querySelector(".sf-dropdown__trigger");
      const labelEl = dd.querySelector("[data-sf-dropdown-label]");
      const items = dd.querySelectorAll(".sf-dropdown__item");

      if (!trigger) return;

      trigger.addEventListener("click", (event) => {
        event.stopPropagation();
        const willOpen = !dd.classList.contains("is-open");
        closeAll(dd);
        dd.classList.toggle("is-open", willOpen);
        trigger.setAttribute("aria-expanded", String(willOpen));
      });

      items.forEach((item) => {
        item.addEventListener("click", () => {
          items.forEach((i) => i.classList.remove("is-selected"));
          item.classList.add("is-selected");
          if (labelEl) labelEl.textContent = item.textContent.trim();
          closeAll();
          dd.dispatchEvent(
            new CustomEvent("sf:dropdown-change", {
              bubbles: true,
              detail: {
                value: item.dataset.value || item.textContent.trim(),
                label: item.textContent.trim(),
              },
            })
          );
        });
      });
    });

    document.addEventListener("click", () => closeAll());
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeAll();
    });
  }

  /* ------------------------------------------------------------------------
     3. Modals & Confirmation Dialogs
     ------------------------------------------------------------------------ */
  function openModal(id) {
    const modal = document.getElementById(id);
    if (!modal) return;
    modal.classList.add("is-open");
    modal.setAttribute("aria-hidden", "false");
    const focusTarget = modal.querySelector(
      "input, button, select, textarea, [tabindex]:not([tabindex='-1'])"
    );
    if (focusTarget) focusTarget.focus();
  }

  function closeModal(modalEl) {
    if (!modalEl) return;
    modalEl.classList.remove("is-open");
    modalEl.setAttribute("aria-hidden", "true");
  }

  function initModals() {
    document.querySelectorAll("[data-sf-modal-open]").forEach((btn) => {
      btn.addEventListener("click", () => openModal(btn.dataset.sfModalOpen));
    });

    document.querySelectorAll("[data-sf-modal-close]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const backdrop = btn.closest(".sf-modal-backdrop");
        closeModal(backdrop);
      });
    });

    document.querySelectorAll(".sf-modal-backdrop").forEach((backdrop) => {
      backdrop.addEventListener("click", (event) => {
        if (event.target === backdrop) closeModal(backdrop);
      });
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        document
          .querySelectorAll(".sf-modal-backdrop.is-open")
          .forEach((backdrop) => closeModal(backdrop));
      }
    });
  }

  /* ------------------------------------------------------------------------
     4. Tabs
     ------------------------------------------------------------------------ */
  function initTabs() {
    document.querySelectorAll("[data-sf-tabs]").forEach((group) => {
      const tabs = group.querySelectorAll(".sf-tab");
      const panels = group.querySelectorAll(".sf-tab__panel");

      tabs.forEach((tab) => {
        tab.addEventListener("click", () => {
          const targetId = tab.dataset.sfTab;

          tabs.forEach((t) => {
            const active = t === tab;
            t.classList.toggle("is-active", active);
            t.setAttribute("aria-selected", String(active));
          });

          panels.forEach((panel) => {
            panel.classList.toggle(
              "is-active",
              panel.dataset.sfTabPanel === targetId
            );
          });
        });
      });
    });
  }

  /* ------------------------------------------------------------------------
     5. Toast Notification Manager
     ------------------------------------------------------------------------ */
  function getToastContainer() {
    let container = document.querySelector(".sf-toast-container");
    if (!container) {
      container = document.createElement("div");
      container.className = "sf-toast-container";
      container.setAttribute("aria-live", "polite");
      container.setAttribute("aria-atomic", "true");
      document.body.appendChild(container);
    }
    return container;
  }

  function showToast({
    title = "Notification",
    description = "",
    variant = "success",
    duration = 4000,
  } = {}) {
    const container = getToastContainer();
    const toast = document.createElement("div");
    toast.className = `sf-toast sf-toast--${variant}`;
    toast.setAttribute("role", "status");

    const textWrap = document.createElement("div");
    const titleEl = document.createElement("div");
    titleEl.className = "sf-toast__title";
    titleEl.textContent = title;
    textWrap.appendChild(titleEl);

    if (description) {
      const descEl = document.createElement("div");
      descEl.className = "sf-toast__desc";
      descEl.textContent = description;
      textWrap.appendChild(descEl);
    }

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "sf-toast__close";
    closeBtn.setAttribute("aria-label", "Dismiss notification");
    closeBtn.innerHTML = "&times;";

    function dismiss() {
      toast.remove();
    }

    closeBtn.addEventListener("click", dismiss);
    toast.appendChild(textWrap);
    toast.appendChild(closeBtn);
    container.appendChild(toast);

    if (duration > 0) {
      window.setTimeout(dismiss, duration);
    }

    return toast;
  }

  /* ------------------------------------------------------------------------
     Public API
     ------------------------------------------------------------------------ */
  window.StudyFlowUI = {
    openModal,
    closeModal: (id) => closeModal(document.getElementById(id)),
    toast: showToast,
  };

  document.addEventListener("DOMContentLoaded", () => {
    initSidebar();
    initDropdowns();
    initModals();
    initTabs();
  });
})();
