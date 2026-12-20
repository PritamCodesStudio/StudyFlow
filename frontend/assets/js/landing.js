/**
 * StudyFlow — Landing Page Interactive Controls (Vanilla JS)
 * Handles mobile menu toggle, FAQ accordion, and interactive studio preview.
 */

(function () {
  "use strict";

  const STUDIO_CHAPTERS = [
    {
      index: "01",
      title: "Introduction & Problem Framing",
      time: "00:00 – 07:10",
      current: "03:42",
      duration: "42:18",
      progress: "18%",
      note: "Defines weighted directed graphs, edge relaxation notation, and the real-world motivation for shortest-path search.",
    },
    {
      index: "02",
      title: "Greedy Relaxation & Priority Queues",
      time: "07:10 – 19:45",
      current: "14:20",
      duration: "42:18",
      progress: "42%",
      note: "When the minimum-distance unvisited vertex is popped from a min-heap, its shortest path is guaranteed final for non-negative weights.",
    },
    {
      index: "03",
      title: "Time Complexity Breakdown",
      time: "19:45 – 31:00",
      current: "24:05",
      duration: "42:18",
      progress: "66%",
      note: "Using an adjacency list with a binary heap yields O((V + E) log V), compared with O(V²) for an array-backed priority queue.",
    },
    {
      index: "04",
      title: "Limitations with Negative Edges",
      time: "31:00 – 42:18",
      current: "34:12",
      duration: "42:18",
      progress: "88%",
      note: "Negative edge weights break the greedy invariant; switch to Bellman-Ford when negative weights may appear.",
    },
  ];

  function initMobileMenu() {
    const toggle = document.querySelector("[data-lp-menu-toggle]");
    const menu = document.querySelector("[data-lp-mobile-menu]");
    if (!toggle || !menu) return;

    toggle.addEventListener("click", () => {
      const open = menu.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });

    menu.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        menu.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  function initFaq() {
    const items = document.querySelectorAll("[data-lp-faq-item]");
    items.forEach((item) => {
      const trigger = item.querySelector(".lp-faq__trigger");
      const icon = item.querySelector(".lp-faq__icon");
      if (!trigger) return;

      trigger.addEventListener("click", () => {
        const willOpen = !item.classList.contains("is-open");
        items.forEach((other) => {
          other.classList.remove("is-open");
          const otherBtn = other.querySelector(".lp-faq__trigger");
          const otherIcon = other.querySelector(".lp-faq__icon");
          if (otherBtn) otherBtn.setAttribute("aria-expanded", "false");
          if (otherIcon) otherIcon.textContent = "+";
        });

        item.classList.toggle("is-open", willOpen);
        trigger.setAttribute("aria-expanded", String(willOpen));
        if (icon) icon.textContent = willOpen ? "−" : "+";
      });
    });
  }

  function initStudioPreview() {
    const buttons = document.querySelectorAll("[data-studio-chapter]");
    const captionEl = document.querySelector("[data-studio-caption]");
    const timeEl = document.querySelector("[data-studio-time]");
    const fillEl = document.querySelector("[data-studio-fill]");
    const noteEl = document.querySelector("[data-studio-note]");
    const badgeEl = document.querySelector("[data-studio-badge]");

    if (!buttons.length) return;

    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.studioChapter);
        const chapter = STUDIO_CHAPTERS[idx];
        if (!chapter) return;

        buttons.forEach((b) => {
          const active = b === btn;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-pressed", String(active));
        });

        if (captionEl) captionEl.textContent = chapter.title;
        if (timeEl) timeEl.textContent = `${chapter.current} / ${chapter.duration}`;
        if (fillEl) fillEl.style.width = chapter.progress;
        if (noteEl) noteEl.textContent = chapter.note;
        if (badgeEl) badgeEl.textContent = `CH-${chapter.index}`;
      });
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initMobileMenu();
    initFaq();
    initStudioPreview();
  });
})();
