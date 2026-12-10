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
