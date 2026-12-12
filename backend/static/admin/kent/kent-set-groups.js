/* Pieces → Grouped-by-set view (20261210-v2).
 * Reflows the pieces changelist into collapsible panels, one per collection.
 * Unfold wraps every result row in its own <tbody>, so we move entire tbody
 * elements into per-panel mini tables and move them back on ungroup. */
(function () {
  "use strict";

  var ar = (document.documentElement.getAttribute("lang") || "ar").indexOf("ar") === 0;
  var STRINGS = ar
    ? {
        groupedBtn: "مجمع",
        groupBy: "تجميع حسب: المجموعة",
        expandAll: "فتح الكل",
        collapseAll: "طي الكل",
        openSet: "عرض المجموعة",
        pieces: function (n) { return n + " قطعة"; },
      }
    : {
        groupedBtn: "Grouped",
        groupBy: "Group by: Collection",
        expandAll: "Expand all",
        collapseAll: "Collapse all",
        openSet: "View collection",
        pieces: function (n) { return n + (n === 1 ? " piece" : " pieces"); },
      };

  function isPiecePage() {
    return /\bmodel-piece\b/.test(document.body.className);
  }

  function readCollectionMeta(tr) {
    var slot = tr.querySelector(".kent-row-collection");
    if (!slot) return null;
    return {
      id: slot.getAttribute("data-collection-id") || "x",
      nameAr: slot.getAttribute("data-collection-name-ar") || "",
      nameEn: slot.getAttribute("data-collection-name-en") || "",
      cover: slot.getAttribute("data-collection-cover") || "",
      url: slot.getAttribute("data-collection-url") || "",
    };
  }

  /* ── Panel header ─────────────────────────────────────────────────── */

  function makeHeader(meta, count, panelId) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "kent-group-head";
    btn.setAttribute("aria-expanded", "true");
    btn.setAttribute("aria-controls", panelId);

    var cover = meta.cover
      ? '<span class="kent-group-cover"><img src="' + meta.cover + '" alt=""></span>'
      : '<span class="kent-group-cover is-empty" aria-hidden="true"></span>';
    var titleAr = meta.nameAr || meta.nameEn;
    var titleEn = meta.nameEn && meta.nameAr ? meta.nameEn : "";

    btn.innerHTML =
      cover +
      '<span class="kent-group-names">' +
        '<span class="kent-group-name-ar">' + titleAr + "</span>" +
        (titleEn ? '<span class="kent-group-name-en">' + titleEn + "</span>" : "") +
      "</span>" +
      '<span class="kent-group-count">' + STRINGS.pieces(count) + "</span>" +
      '<span class="kent-group-chev material-symbols-outlined" aria-hidden="true">expand_more</span>';

    var wrap = document.createElement("div");
    wrap.className = "kent-group-head-row";
    wrap.appendChild(btn);

    if (meta.url) {
      var open = document.createElement("a");
      open.className = "kent-group-open";
      open.href = meta.url;
      open.innerHTML =
        STRINGS.openSet +
        '<span class="material-symbols-outlined" aria-hidden="true">open_in_new</span>';
      wrap.appendChild(open);
    }
    return { wrap: wrap, btn: btn };
  }

  /* ── Toolbar ──────────────────────────────────────────────────────── */

  function buildToolbar(host, panels) {
    var bar = document.createElement("div");
    bar.className = "kent-group-toolbar";

    var label = document.createElement("span");
    label.className = "kent-group-toolbar-label";
    label.textContent = STRINGS.groupBy;

    var expand = document.createElement("button");
    expand.type = "button";
    expand.className = "kent-group-toolbar-btn";
    expand.innerHTML =
      STRINGS.expandAll +
      '<span class="material-symbols-outlined" aria-hidden="true">unfold_more</span>';

    var collapse = document.createElement("button");
    collapse.type = "button";
    collapse.className = "kent-group-toolbar-btn";
    collapse.innerHTML =
      STRINGS.collapseAll +
      '<span class="material-symbols-outlined" aria-hidden="true">unfold_less</span>';

    expand.addEventListener("click", function () {
      panels.forEach(function (p) { p.setOpen(true); });
    });
    collapse.addEventListener("click", function () {
      panels.forEach(function (p) { p.setOpen(false); });
    });

    bar.appendChild(label);
    bar.appendChild(collapse);
    bar.appendChild(expand);
    host.insertBefore(bar, host.firstChild);
  }

  /* ── Trim the cloned thead for the mini-table ─────────────────────── */

  function trimThead(thead) {
    if (!thead) return;
    var ths = [].slice.call(thead.querySelectorAll("th"));
    ths.forEach(function (th) {
      var cls = th.className || "";
      if (/\bcolumn-primary_image\b/.test(cls) ||
          /\bcolumn-code\b/.test(cls) ||
          /\bcolumn-collection_display\b/.test(cls)) {
        th.style.display = "none";
      }
    });
  }

  /* ── Group: move Unfold's per-row <tbody> elements into panel tables ─ */

  function group() {
    var cl = document.getElementById("changelist");
    var table = document.getElementById("result_list");
    if (!cl || !table) return null;

    var allBodies = [].slice.call(table.tBodies);
    if (!allBodies.length) return null;

    var original = allBodies.slice();

    var order = [];
    var buckets = Object.create(null);
    allBodies.forEach(function (tb) {
      var row = tb.querySelector("tr.data-row") || tb.querySelector("tr");
      if (!row) return;
      var meta = readCollectionMeta(row);
      var key = meta ? meta.id : "x";
      if (!buckets[key]) {
        buckets[key] = {
          meta: meta || { id: "x", nameAr: "—", nameEn: "", cover: "", url: "" },
          bodies: [],
        };
        order.push(key);
      }
      buckets[key].bodies.push(tb);
    });

    var host = document.createElement("div");
    host.className = "kent-group-host";
    var panels = [];

    order.forEach(function (key, i) {
      var b = buckets[key];
      var panel = document.createElement("section");
      panel.className = "kent-group-panel";
      var panelId = "kent-group-" + key + "-" + i;

      var inner = document.createElement("div");
      inner.className = "kent-group-body";
      inner.id = panelId;

      var mini = document.createElement("table");
      mini.className = "kent-group-table";

      var thead = table.tHead ? table.tHead.cloneNode(true) : null;
      trimThead(thead);
      if (thead) mini.appendChild(thead);

      b.bodies.forEach(function (tb) { mini.appendChild(tb); });
      inner.appendChild(mini);

      var h = makeHeader(b.meta, b.bodies.length, panelId);
      panel.appendChild(h.wrap);
      panel.appendChild(inner);
      host.appendChild(panel);

      function setOpen(open) {
        panel.classList.toggle("is-collapsed", !open);
        h.btn.setAttribute("aria-expanded", open ? "true" : "false");
      }
      h.btn.addEventListener("click", function () {
        setOpen(panel.classList.contains("is-collapsed"));
      });
      setOpen(i < 2);
      panels.push({ setOpen: setOpen });
    });

    buildToolbar(host, panels);
    table.parentNode.insertBefore(host, table.nextSibling);
    return { host: host, table: table, panels: panels, original: original };
  }

  /* ── Ungroup: restore tbody elements to the master table ──────────── */

  function ungroup(state) {
    if (!state) return;
    state.original.forEach(function (tb) { state.table.appendChild(tb); });
    state.host.remove();
  }

  /* ── View-mode toggle ─────────────────────────────────────────────── */

  function patchToggle() {
    var toggle = document.querySelector(".kent-view-toggle");
    var cl = document.getElementById("changelist");
    if (!toggle || !cl) return;

    var model = (document.body.className.match(/\bmodel-([a-z0-9_]+)/) || [])[1] || "x";
    var key = "kentViewV2:" + model;

    var btnTable = toggle.querySelector('button[data-mode="table"]');
    var btnCards = toggle.querySelector('button[data-mode="cards"]');
    if (!btnTable || !btnCards) return;

    var btnGrouped = document.createElement("button");
    btnGrouped.type = "button";
    btnGrouped.dataset.mode = "grouped";
    btnGrouped.innerHTML =
      '<span class="material-symbols-outlined" aria-hidden="true">dashboard</span>' +
      STRINGS.groupedBtn;
    toggle.insertBefore(btnGrouped, toggle.firstChild);

    var state = null;
    function setMode(mode) {
      if (mode === "grouped") {
        if (!state) state = group();
        cl.classList.remove("kent-cards-mode");
        cl.classList.add("kent-grouped-mode");
      } else {
        ungroup(state);
        state = null;
        cl.classList.remove("kent-grouped-mode");
        cl.classList.toggle("kent-cards-mode", mode === "cards");
      }
      btnTable.classList.toggle("is-active", mode === "table");
      btnCards.classList.toggle("is-active", mode === "cards");
      btnGrouped.classList.toggle("is-active", mode === "grouped");
      try { localStorage.setItem(key, mode); } catch (e) {}
    }

    btnGrouped.addEventListener("click", function () { setMode("grouped"); });

    var oldTable = btnTable.cloneNode(true);
    btnTable.parentNode.replaceChild(oldTable, btnTable);
    btnTable = oldTable;
    var oldCards = btnCards.cloneNode(true);
    btnCards.parentNode.replaceChild(oldCards, btnCards);
    btnCards = oldCards;
    btnTable.addEventListener("click", function () { setMode("table"); });
    btnCards.addEventListener("click", function () { setMode("cards"); });

    var defaults = { piece: "grouped" };
    var saved = defaults[model] || "table";
    try {
      var stored = localStorage.getItem(key);
      if (stored) saved = stored;
    } catch (e) {}
    setMode(saved);
  }

  function start() {
    if (!isPiecePage()) return;
    setTimeout(patchToggle, 0);
  }

  if (document.readyState !== "loading") start();
  else document.addEventListener("DOMContentLoaded", start);
})();
