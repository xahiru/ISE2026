/* Runs before first paint to avoid a theme flash. */
(function () {
  var theme = "light";
  try {
    theme = localStorage.getItem("mediflow-theme") ||
      (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  } catch (e) { /* storage unavailable: keep light */ }
  document.documentElement.setAttribute("data-theme", theme);
})();
