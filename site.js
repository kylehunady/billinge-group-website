// Search boxes: <input class="filter" data-target="CSS selector of the rows to filter">. Lists or tables left empty are
// hidden with their heading (or their whole <details>); while a search is typed, closed <details> open so matches show,
// and they close again when the box is cleared. The home-page logo animation is inline in index.html (written by logo.py).
document.querySelectorAll("input.filter").forEach(function (box) {
  var rows = Array.prototype.slice.call(document.querySelectorAll(box.dataset.target));
  var lists = rows.map(function (r) { return r.closest("ol, ul, table"); })
    .filter(function (l, i, a) { return a.indexOf(l) === i; });
  box.addEventListener("input", function () {
    var raw = box.value.trim().toLowerCase(), q = raw.split(/\s+/);
    rows.forEach(function (r) {
      var t = r.textContent.toLowerCase();
      r.hidden = !q.every(function (w) { return t.indexOf(w) >= 0; });
    });
    lists.forEach(function (list) {
      var empty = !list.querySelector("li:not([hidden]), tbody tr:not([hidden])");
      var d = list.closest("details");
      if (d) {
        if (!("was" in d.dataset)) d.dataset.was = d.open ? "1" : "";
        d.hidden = empty;
        d.open = raw ? true : d.dataset.was === "1";
        if (!raw) delete d.dataset.was;
        return;
      }
      list.hidden = empty;
      var h = list.previousElementSibling;
      if (h && /^H\d$/.test(h.tagName)) h.hidden = empty;
    });
  });
});
