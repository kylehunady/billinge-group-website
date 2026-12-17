// Search boxes: <input class="filter" data-target="CSS selector of the rows to filter">. Lists or tables left empty are
// hidden with their heading (or their whole <details>); while a search is typed, closed <details> open so matches show,
// and they close again when the box is cleared.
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

// Pop-ups (build.py BIO_DIALOG): a button with data-person="ID" (people.html, person_card) copies <template id="person-ID">,
// and one with data-pop="TEMPLATE-ID" (software.html, software_html) copies <template id="TEMPLATE-ID">, into the page's
// one <dialog class="bio"> and opens it. Esc (native), a click on the backdrop or the close button shut it, and
// focus goes back to the button. A link to people.html#ID opens that person's window on arrival.
// Without JavaScript the buttons do nothing and the page reads as a plain list.
(function () {
  var dlg = document.querySelector("dialog.bio");
  if (!dlg || typeof dlg.showModal !== "function") return;
  var body = dlg.querySelector(".bio-body"), opener = null, downOnBackdrop = false;
  document.documentElement.classList.add("has-bio");
  function open(id, from) {
    var t = document.getElementById(id);
    if (!t) return;
    body.replaceChildren(t.content.cloneNode(true));
    opener = from;
    dlg.showModal();
    dlg.scrollTop = 0;
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest("button[data-person], button[data-pop]");
    if (b) open(b.dataset.pop || "person-" + b.dataset.person, b);
  });
  // .bio-inner fills the dialog, so a press whose target is the dialog itself landed on the backdrop; requiring the press
  // to start there too keeps a text selection dragged out of the window from closing it
  dlg.addEventListener("pointerdown", function (ev) { downOnBackdrop = ev.target === dlg; });
  // focus is handed back here, not in a "close" listener: that event is queued, and the browser's own focus restore (to
  // whatever had focus before the window opened, often not the button clicked) can win
  function shut() { dlg.close(); if (opener) opener.focus(); opener = null; }
  dlg.addEventListener("click", function (ev) { if (ev.target === dlg && downOnBackdrop) shut(); downOnBackdrop = false; });
  dlg.querySelector(".bio-close").addEventListener("click", shut);
  dlg.addEventListener("cancel", function (ev) { ev.preventDefault(); shut(); });  // Esc
  var id = decodeURIComponent(location.hash.slice(1));
  var start = id && document.querySelector('button[data-person="' + CSS.escape(id) + '"]');
  if (start) open("person-" + id, start);
})();
