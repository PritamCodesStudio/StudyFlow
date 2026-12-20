/**
 * StudyFlow — Scroll Reveal Controller (Vanilla JS)
 * Lightweight IntersectionObserver animations respecting reduced motion.
 */

(function () {
  "use strict";

  const reducedMotionQuery = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  );

  function initScrollReveals() {
    const elements = document.querySelectorAll("[data-sf-reveal]");
    if (!elements.length) return;

    if (
      reducedMotionQuery.matches ||
      typeof IntersectionObserver === "undefined"
    ) {
      elements.forEach((el) => el.classList.add("is-revealed"));
      return;
    }

    const observer = new IntersectionObserver(
      (entries, obs) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-revealed");
            obs.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -32px 0px" }
    );

    elements.forEach((el) => observer.observe(el));
  }

  document.addEventListener("DOMContentLoaded", initScrollReveals);
})();
