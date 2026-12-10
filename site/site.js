// Menus: one open at a time, close on outside click or Escape. Footer year.
(() => {
  const menus = [...document.querySelectorAll("details.menu")];
  menus.forEach(m => m.addEventListener("toggle", () => {
    if (m.open) menus.forEach(o => { if (o !== m) o.open = false; });
  }));
  document.addEventListener("click", e => menus.forEach(m => { if (!m.contains(e.target)) m.open = false; }));
  document.addEventListener("keydown", e => {
    if (e.key !== "Escape") return;
    menus.forEach(m => { if (m.open) { m.open = false; m.querySelector("summary").focus(); } });
  });
  document.querySelectorAll("[data-year]").forEach(e => e.textContent = new Date().getFullYear());
})();

// "Why choose SentySurf?" tabs (arrow keys move between them)
(() => {
  const tabs = [...document.querySelectorAll('.why-tabs [role="tab"]')];
  const pick = t => tabs.forEach(x => {
    const on = x === t;
    x.setAttribute("aria-selected", on); x.tabIndex = on ? 0 : -1;
    document.getElementById(x.getAttribute("aria-controls")).hidden = !on;
  });
  tabs.forEach((t, i) => {
    t.addEventListener("click", () => pick(t));
    t.addEventListener("keydown", e => {
      const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (d) { const n = tabs[(i + d + tabs.length) % tabs.length]; pick(n); n.focus(); e.preventDefault(); }
    });
  });
})();
