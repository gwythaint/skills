/* Light/dark toggle for published reports: adds a button to the footer (or the
   end of the page) unless the page has one, and remembers the choice. */
(function () {
  var root = document.documentElement, key = "report-theme";
  try { var saved = localStorage.getItem(key); if (saved) root.setAttribute("data-theme", saved); } catch (e) {}
  function setup() {
    var btn = document.querySelector(".theme-toggle");
    if (!btn) {
      btn = document.createElement("button");
      btn.className = "theme-toggle"; btn.type = "button";
      btn.setAttribute("aria-label", "Toggle light or dark theme");
      btn.textContent = "◐ Theme";
      var host = document.querySelector("footer") || document.querySelector("main") || document.body;
      host.insertBefore(btn, host.firstChild);
    }
    btn.addEventListener("click", function () {
      var dark = root.getAttribute("data-theme")
        ? root.getAttribute("data-theme") === "dark"
        : window.matchMedia("(prefers-color-scheme: dark)").matches;
      var next = dark ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem(key, next); } catch (e) {}
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", setup); else setup();
})();
