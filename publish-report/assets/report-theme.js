/* Light/dark selector for published reports: a three-way control (Auto, Light,
   Dark) added unless the page has its own. It sits inside the page's frame:
   floated right at the top of the report's header (or <main>), on the same line
   as its first line, and scrolls with the page. A page with no <main> gets it
   fixed to the upper-right corner instead.
   Auto follows the system preference; the choice is remembered across reports
   (localStorage key "report-theme"; no key = Auto). */
(function () {
  var root = document.documentElement, key = "report-theme";
  function apply(choice) {
    if (choice === "light" || choice === "dark") root.setAttribute("data-theme", choice);
    else root.removeAttribute("data-theme");
  }
  function stored() {
    try { var v = localStorage.getItem(key); return v === "light" || v === "dark" ? v : "auto"; } catch (e) { return "auto"; }
  }
  apply(stored());
  function setup() {
    var own = document.querySelector(".theme-toggle");
    if (own) {            // the page brought its own button: make it cycle Auto -> Light -> Dark
      own.addEventListener("click", function () {
        var next = { auto: "light", light: "dark", dark: "auto" }[stored()];
        apply(next);
        try { next === "auto" ? localStorage.removeItem(key) : localStorage.setItem(key, next); } catch (e) {}
      });
      return;
    }
    var box = document.createElement("div");
    box.className = "theme-toggle"; box.setAttribute("role", "radiogroup");
    box.setAttribute("aria-label", "Colour theme");
    var opts = [["auto", "Auto", "Follow the system setting"], ["light", "Light", "Always light"], ["dark", "Dark", "Always dark"]];
    var btns = opts.map(function (o) {
      var b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "radio"); b.setAttribute("data-theme-choice", o[0]);
      b.textContent = o[1]; b.title = o[2];
      b.addEventListener("click", function () { choose(o[0]); });
      box.appendChild(b); return b;
    });
    function mark(choice) {
      btns.forEach(function (b) {
        var on = b.getAttribute("data-theme-choice") === choice;
        b.setAttribute("aria-checked", on ? "true" : "false");
        b.tabIndex = on ? 0 : -1;
      });
    }
    function choose(choice) {
      apply(choice);
      try { choice === "auto" ? localStorage.removeItem(key) : localStorage.setItem(key, choice); } catch (e) {}
      mark(choice);
    }
    box.addEventListener("keydown", function (e) {
      var d = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
      if (!d) return;
      e.preventDefault();
      var i = opts.findIndex(function (o) { return o[0] === stored(); });
      var next = opts[(i + d + opts.length) % opts.length][0];
      choose(next); btns[opts.findIndex(function (o) { return o[0] === next; })].focus();
    });
    mark(stored());
    var main = document.querySelector("main");
    var host = main ? (main.querySelector(":scope > header") || main) : null;
    if (host) host.insertBefore(box, host.firstChild);
    else { box.classList.add("floating"); document.body.appendChild(box); }
    window.addEventListener("storage", function (e) { if (e.key === key || e.key === null) { apply(stored()); mark(stored()); } });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", setup); else setup();
})();
