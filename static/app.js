/* mingging27.log — 테마 토글, 글 검색, 코드 복사 */
(function () {
  "use strict";

  /* ---------------------------------------------- 테마 */
  var root = document.documentElement;
  var toggle = document.querySelector("[data-theme-toggle]");

  function paintToggle() {
    if (!toggle) return;
    var dark = root.dataset.theme === "dark";
    toggle.textContent = dark ? "☀" : "☾";
    toggle.setAttribute("aria-label", dark ? "라이트 모드로 바꾸기" : "다크 모드로 바꾸기");
    toggle.setAttribute("title", dark ? "라이트 모드" : "다크 모드");
  }

  paintToggle();

  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = root.dataset.theme === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try {
        localStorage.setItem("theme", next);
      } catch (e) {}
      paintToggle();
    });
  }

  /* ---------------------------------------------- 글 검색 */
  var search = document.getElementById("post-search");
  var rows = Array.prototype.slice.call(document.querySelectorAll(".post-row"));
  var empty = document.getElementById("empty");

  function filter() {
    var q = (search.value || "").trim().toLowerCase();
    var shown = 0;
    rows.forEach(function (row) {
      var haystack = row.getAttribute("data-search") || "";
      var hit = !q || haystack.indexOf(q) !== -1;
      row.hidden = !hit;
      if (hit) shown += 1;
    });
    if (empty) empty.hidden = shown > 0 || rows.length === 0;
  }

  if (search && rows.length) {
    search.addEventListener("input", filter);
    search.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        search.value = "";
        filter();
        search.blur();
      }
    });
    document.addEventListener("keydown", function (event) {
      var tag = (event.target.tagName || "").toLowerCase();
      if (event.key === "/" && tag !== "input" && tag !== "textarea") {
        event.preventDefault();
        search.focus();
      }
    });
  }

  /* ---------------------------------------------- 코드 복사 */
  document.querySelectorAll(".highlight").forEach(function (block) {
    var source = block.querySelector("pre");
    if (!source) return;
    var button = document.createElement("button");
    button.type = "button";
    button.className = "copy";
    button.textContent = "복사";
    button.addEventListener("click", function () {
      var text = source.innerText;
      var done = function (label) {
        button.textContent = label;
        setTimeout(function () {
          button.textContent = "복사";
        }, 1400);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(
          function () {
            done("복사됨");
          },
          function () {
            done("실패");
          }
        );
      } else {
        done("실패");
      }
    });
    block.appendChild(button);
  });
})();
