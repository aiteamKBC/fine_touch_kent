/* DeskSet → Grouped-with-pieces view (20261212-v1).
 * Reflows the desk-set changelist into collapsible panels, one per set,
 * each showing its component pieces in a mini table underneath.
 * Data comes from a hidden JSON embed rendered by DeskSetAdmin.components_embed. */
(function () {
  "use strict";

  var ar = (document.documentElement.getAttribute("lang") || "ar").indexOf("ar") === 0;
  var S = ar
    ? {
        grouped: "مجمع",
        label: "الأطقم مع القطع",
        expandAll: "فتح الكل",
        collapseAll: "طي الكل",
        editSet: "تعديل الطقم",
        edit: "تعديل",
        pieces: function (n) { return n + " قطعة"; },
        noPieces: "لا توجد قطع مسجلة بعد",
        colImg: "",
        colName: "القطعة",
        colType: "النوع",
        colQty: "الكمية",
        colPrice: "السعر",
        colStock: "المخزون",
        colStatus: "النشر",
        colAction: "إجراء",
        madeToOrder: "حسب الطلب",
        outOfStock: "نفد",
        inStock: "متوفر",
        published: "منشور",
        draft: "مسودة",
      }
    : {
        grouped: "Grouped",
        label: "Sets with pieces",
        expandAll: "Expand all",
        collapseAll: "Collapse all",
        editSet: "Edit set",
        edit: "Edit",
        pieces: function (n) { return n + (n === 1 ? " piece" : " pieces"); },
        noPieces: "No pieces registered yet",
        colImg: "",
        colName: "Piece",
        colType: "Type",
        colQty: "Qty",
        colPrice: "Price",
        colStock: "Stock",
        colStatus: "Status",
        colAction: "Action",
        madeToOrder: "Made to order",
        outOfStock: "Out of stock",
        inStock: "In stock",
        published: "Published",
        draft: "Draft",
      };

  function isDeskSetPage() {
    return /\bmodel-deskset\b/.test(document.body.className);
  }

  function readSetData(tr) {
    var span = tr.querySelector(".kent-set-pieces-data");
    if (!span) return null;
    try { return JSON.parse(span.getAttribute("data-set")); } catch (e) { return null; }
  }

  function esc(s) {
    var d = document.createElement("span");
    d.textContent = s;
    return d.innerHTML;
  }

  /* ── Badges (built client-side from raw data) ───────────────────── */

  function stockBadge(trackStock, qty) {
    if (!trackStock)
      return '<span class="kent-badge kent-badge-muted">' + esc(S.madeToOrder) + "</span>";
    if (qty <= 0)
      return '<span class="kent-badge kent-badge-out">' + esc(S.outOfStock) + "</span>";
    var tone = qty <= 3 ? "low" : "new";
    return (
      '<span class="kent-badge kent-badge-' + tone + '">' +
      esc(S.inStock) + ' <span class="kent-mono">' + qty + "</span></span>"
    );
  }

  function statusBadge(active) {
    return active
      ? '<span class="kent-badge kent-badge-new">' + esc(S.published) + "</span>"
      : '<span class="kent-badge kent-badge-muted">' + esc(S.draft) + "</span>";
  }

  /* ── Panel for one desk set ─────────────────────────────────────── */

  function makePanel(data, panelId, index, seqNum) {
    var panel = document.createElement("section");
    panel.className = "kent-group-panel";

    // ── header
    var headRow = document.createElement("div");
    headRow.className = "kent-group-head-row";

    var seq = document.createElement("span");
    seq.className = "kent-seq-badge";
    seq.textContent = (seqNum < 10 ? "0" : "") + seqNum;
    headRow.appendChild(seq);

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "kent-group-head";
    btn.setAttribute("aria-expanded", "true");
    btn.setAttribute("aria-controls", panelId);

    var cover = data.img
      ? '<span class="kent-group-cover"><img src="' + esc(data.img) + '" alt=""></span>'
      : '<span class="kent-group-cover is-empty" aria-hidden="true"></span>';

    var titleAr = data.nameAr || data.nameEn;
    var titleEn = data.nameEn && data.nameAr ? data.nameEn : "";

    btn.innerHTML =
      cover +
      '<span class="kent-group-names">' +
        '<span class="kent-group-name-ar">' + esc(titleAr) + "</span>" +
        (titleEn ? '<span class="kent-group-name-en">' + esc(titleEn) + "</span>" : "") +
      "</span>" +
      '<span class="kent-group-count">' + S.pieces(data.count) + "</span>" +
      '<span class="kent-group-meta">' + esc(data.price) + "</span>" +
      '<span class="kent-group-meta kent-group-meta-badge">' + stockBadge(data.trackStock, data.stock) + "</span>" +
      '<span class="kent-group-chev material-symbols-outlined" aria-hidden="true">expand_more</span>';

    headRow.appendChild(btn);

    var editLink = document.createElement("a");
    editLink.className = "kent-group-open";
    editLink.href = data.editUrl;
    editLink.innerHTML =
      esc(S.editSet) +
      '<span class="material-symbols-outlined" aria-hidden="true">edit</span>';
    headRow.appendChild(editLink);

    panel.appendChild(headRow);

    // ── body: component pieces table
    var body = document.createElement("div");
    body.className = "kent-group-body";
    body.id = panelId;

    if (data.pieces && data.pieces.length) {
      var tbl = document.createElement("table");
      tbl.className = "kent-group-table kent-set-pieces-table";

      var thead = document.createElement("thead");
      var htr = document.createElement("tr");
      [S.colImg, S.colName, S.colType, S.colQty, S.colPrice, S.colStock, S.colStatus, S.colAction].forEach(function (c) {
        var th = document.createElement("th");
        th.textContent = c;
        htr.appendChild(th);
      });
      thead.appendChild(htr);
      tbl.appendChild(thead);

      var tbody = document.createElement("tbody");
      data.pieces.forEach(function (p) {
        var tr = document.createElement("tr");
        var imgCell = p.img
          ? '<img class="kent-thumb" src="' + esc(p.img) + '" alt="" style="width:56px;height:40px;border-radius:6px;object-fit:contain">'
          : "—";
        tr.innerHTML =
          '<td class="kent-sp-img">' + imgCell + "</td>" +
          '<td class="kent-sp-name"><strong>' + esc(p.name) + "</strong></td>" +
          '<td class="kent-sp-type">' + esc(p.type || "—") + "</td>" +
          '<td class="kent-sp-qty">' + (p.qty > 1 ? "×" + p.qty : "1") + "</td>" +
          '<td class="kent-sp-price">' + esc(p.price) + "</td>" +
          '<td class="kent-sp-stock">' + stockBadge(p.trackStock, p.stock) + "</td>" +
          '<td class="kent-sp-status">' + statusBadge(p.active) + "</td>" +
          '<td class="kent-sp-edit"><a class="kent-edit-btn" href="' + esc(p.edit) + '">' +
            '<span class="material-symbols-outlined">edit</span>' + esc(S.edit) + "</a></td>";
        tbody.appendChild(tr);
      });
      tbl.appendChild(tbody);
      body.appendChild(tbl);
    } else {
      var msg = document.createElement("p");
      msg.className = "kent-sp-empty";
      msg.textContent = S.noPieces;
      body.appendChild(msg);
    }

    panel.appendChild(body);

    // ── expand / collapse
    function setOpen(open) {
      panel.classList.toggle("is-collapsed", !open);
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    }
    btn.addEventListener("click", function () {
      setOpen(panel.classList.contains("is-collapsed"));
    });
    setOpen(index < 2);

    return { panel: panel, setOpen: setOpen };
  }

  /* ── Toolbar ──────────────────────────────────────────────────────── */

  function getFullCount() {
    var el = document.querySelector(".kent-head-count[data-full]");
    return el ? parseInt(el.getAttribute("data-full"), 10) || 0 : 0;
  }

  function buildToolbar(host, panels) {
    var bar = document.createElement("div");
    bar.className = "kent-group-toolbar";

    var label = document.createElement("span");
    label.className = "kent-group-toolbar-label";
    label.textContent = S.label;

    var fullCount = getFullCount();
    var shown = panels.length;
    var countBadge = document.createElement("span");
    countBadge.className = "kent-total-badge";
    if (fullCount && shown < fullCount) {
      countBadge.textContent = ar
        ? "نتائج التصفية: " + shown + " أطقم، من إجمالي " + fullCount + " طقمًا"
        : shown + " of " + fullCount + " sets";
    } else {
      countBadge.textContent = ar
        ? "إجمالي الأطقم: " + shown
        : "Total sets: " + shown;
    }

    var expand = document.createElement("button");
    expand.type = "button";
    expand.className = "kent-group-toolbar-btn";
    expand.innerHTML =
      S.expandAll +
      '<span class="material-symbols-outlined" aria-hidden="true">unfold_more</span>';

    var collapse = document.createElement("button");
    collapse.type = "button";
    collapse.className = "kent-group-toolbar-btn";
    collapse.innerHTML =
      S.collapseAll +
      '<span class="material-symbols-outlined" aria-hidden="true">unfold_less</span>';

    expand.addEventListener("click", function () {
      panels.forEach(function (p) { p.setOpen(true); });
    });
    collapse.addEventListener("click", function () {
      panels.forEach(function (p) { p.setOpen(false); });
    });

    bar.appendChild(label);
    bar.appendChild(countBadge);
    bar.appendChild(collapse);
    bar.appendChild(expand);
    host.insertBefore(bar, host.firstChild);
  }

  /* ── Group: build panel host from table rows ──────────────────────── */

  function getPageOffset() {
    var params = new URLSearchParams(window.location.search);
    var p = parseInt(params.get("p"), 10);
    if (p > 0) {
      var perPage = 50;
      var paginator = document.querySelector(".paginator");
      if (paginator) {
        var m = paginator.textContent.match(/\d+/g);
        if (m && m.length >= 2) perPage = parseInt(m[1], 10) - parseInt(m[0], 10) + 1;
      }
      return p * perPage;
    }
    return 0;
  }

  function group() {
    var cl = document.getElementById("changelist");
    var table = document.getElementById("result_list");
    if (!cl || !table) return null;

    var allBodies = [].slice.call(table.tBodies);
    if (!allBodies.length) return null;

    var host = document.createElement("div");
    host.className = "kent-group-host";
    var panels = [];
    var offset = getPageOffset();

    allBodies.forEach(function (tb, i) {
      var row = tb.querySelector("tr.data-row") || tb.querySelector("tr");
      if (!row) return;
      var data = readSetData(row);
      if (!data) return;

      var panelId = "kent-deskset-" + data.id + "-" + i;
      var seqNum = offset + panels.length + 1;
      var result = makePanel(data, panelId, i, seqNum);
      host.appendChild(result.panel);
      panels.push(result);
    });

    if (!panels.length) return null;

    buildToolbar(host, panels);
    table.parentNode.insertBefore(host, table.nextSibling);
    return { host: host, table: table, panels: panels };
  }

  function ungroup(state) {
    if (!state) return;
    state.host.remove();
  }

  /* ── View-mode toggle ─────────────────────────────────────────────── */

  function patchToggle() {
    var toggle = document.querySelector(".kent-view-toggle");
    var cl = document.getElementById("changelist");
    if (!toggle || !cl) return;

    var key = "kentViewV2:deskset";

    var btnTable = toggle.querySelector('button[data-mode="table"]');
    var btnCards = toggle.querySelector('button[data-mode="cards"]');
    if (!btnTable || !btnCards) return;

    var btnGrouped = document.createElement("button");
    btnGrouped.type = "button";
    btnGrouped.dataset.mode = "grouped";
    btnGrouped.innerHTML =
      '<span class="material-symbols-outlined" aria-hidden="true">dashboard</span>' +
      S.grouped;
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

    var saved = "grouped";
    try {
      var stored = localStorage.getItem(key);
      if (stored) saved = stored;
    } catch (e) {}
    setMode(saved);
  }

  function start() {
    if (!isDeskSetPage()) return;
    setTimeout(patchToggle, 0);
  }

  if (document.readyState !== "loading") start();
  else document.addEventListener("DOMContentLoaded", start);
})();
