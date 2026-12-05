document.addEventListener("DOMContentLoaded", () => {
  // ===== Mobile sidebar toggle =====
  const toggle = document.getElementById("menuToggle");
  const sidebar = document.getElementById("sidebar");

  if (toggle && sidebar) {
    // Toggle sidebar on hamburger click
    toggle.addEventListener("click", () => {
      const open = sidebar.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(open));
    });

    // Close sidebar when clicking outside (mobile only)
    document.addEventListener("click", (e) => {
      if (
        innerWidth <= 760 &&
        sidebar.classList.contains("open") &&
        !sidebar.contains(e.target) &&
        !toggle.contains(e.target)
      ) {
        sidebar.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  // ===== Confirmation dialogs for forms =====
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      if (!confirm(form.dataset.confirm)) {
        e.preventDefault();
      }
    });
  });

  // ===== Animated number counters =====
  document.querySelectorAll(".counter[data-count]").forEach((el) => {
    const n = Number(el.dataset.count);

    // Skip invalid values or reduced-motion preference
    if (
      !Number.isFinite(n) ||
      n < 1 ||
      matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }

    const start = performance.now();
    const duration = 800;

    function animate(now) {
      const progress = Math.min((now - start) / duration, 1);
      el.textContent = Math.round(n * progress);
      if (progress < 1) {
        requestAnimationFrame(animate);
      }
    }

    requestAnimationFrame(animate);
  });
});
