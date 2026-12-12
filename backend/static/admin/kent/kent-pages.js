/* Kent model-page header (20261208).
   Moves the server-rendered #kent-page-head-tpl header to the top of #content-main,
   above the Unfold tab bar, so model pages gain the designs' title / subtitle / action
   block. Also defaults selected changelists to the cards view. Safe to load everywhere:
   it no-ops when the template is absent. */
(function () {
  "use strict";

  function placeHeader() {
    var tpl = document.getElementById("kent-page-head-tpl");
    if (!tpl) return;
    var main = document.getElementById("content-main");
    if (!main || main.querySelector(".kent-model-head")) return;
    var header = tpl.content ? tpl.content.firstElementChild.cloneNode(true)
                             : tpl.firstElementChild;
    // Insert above the tab bar (#tabs-items' wrapper) when present, else at the top.
    var tabs = main.querySelector("#tabs-items");
    var anchor = tabs;
    while (anchor && anchor.parentNode !== main) anchor = anchor.parentNode;
    main.insertBefore(header, anchor || main.firstChild);
    document.body.classList.add("kent-has-head");
  }

  // Home sections: show the default-title hint inside the custom-title input.
  function sectionTitlePlaceholder() {
    if (!/\bmodel-homesection\b/.test(document.body.className)) return;
    var ph = document.documentElement.lang &&
      document.documentElement.lang.indexOf("ar") === 0
        ? "العنوان الافتراضي"
        : "Default title";
    [].forEach.call(
      document.querySelectorAll("#result_list .field-title input[type=text]"),
      function (i) {
        if (!i.getAttribute("placeholder")) i.setAttribute("placeholder", ph);
      }
    );
  }

  function init() {
    placeHeader();
    sectionTitlePlaceholder();
  }

  if (document.readyState !== "loading") init();
  else document.addEventListener("DOMContentLoaded", init);
})();
