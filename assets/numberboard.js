/* 코넨네 툴킷 — 1초 직결 번호표 (#picks) 검색·탭 필터 + 접이식 섹션 해시 처리 */
(function () {
  "use strict";

  var roots = Array.prototype.slice.call(document.querySelectorAll(".nb"));

  roots.forEach(function (root) {
    var mode = root.getAttribute("data-mode") || "full";
    var form = root.querySelector(".nb-search");
    var input = root.querySelector(".nb-input");
    var clearBtn = root.querySelector(".nb-clear");
    var tabs = Array.prototype.slice.call(root.querySelectorAll(".nb-tab"));
    var cards = Array.prototype.slice.call(root.querySelectorAll(".nb-card"));
    var seps = Array.prototype.slice.call(root.querySelectorAll(".nb-sep"));
    var countEl = root.querySelector(".nb-count");
    var emptyEl = root.querySelector(".nb-empty");
    if (!input || !cards.length) return;

    var state = { tab: "all", q: "" };
    var counts = { all: cards.length, travel: 0, deal: 0 };
    cards.forEach(function (c) {
      var cat = c.getAttribute("data-cat");
      if (cat === "travel" || cat === "deal") counts[cat]++;
    });
    tabs.forEach(function (t) {
      var span = t.querySelector(".nb-cnt");
      if (span && counts[t.getAttribute("data-tab")] != null) span.textContent = String(counts[t.getAttribute("data-tab")]);
    });

    function haystack(card) {
      return ((card.getAttribute("data-key") || "") + " " + (card.textContent || "")).toLowerCase();
    }

    function syncTabs() {
      tabs.forEach(function (t) {
        t.setAttribute("aria-selected", t.getAttribute("data-tab") === state.tab ? "true" : "false");
      });
    }

    function apply() {
      var raw = state.q.trim();
      var q = raw.toLowerCase();
      var digits = /^[0-9]+$/.test(q) ? parseInt(q, 10) : null;
      var numHit = null;

      if (digits !== null) {
        var exact = cards.filter(function (c) {
          return parseInt(c.getAttribute("data-n"), 10) === digits;
        });
        if (exact.length) {
          numHit = digits;
          state.tab = "all";
          syncTabs();
        }
      }

      var shown = 0;
      cards.forEach(function (c) {
        var n = parseInt(c.getAttribute("data-n"), 10);
        var cat = c.getAttribute("data-cat");
        var ok;
        if (q === "") {
          if (state.tab === "all") ok = (mode === "top5") ? n <= 5 : true;
          else ok = cat === state.tab;
        } else if (numHit !== null) {
          ok = n === numHit;
        } else if (digits !== null) {
          ok = c.getAttribute("data-n").indexOf(q) === 0 || haystack(c).indexOf(q) > -1;
          if (state.tab !== "all") ok = ok && cat === state.tab;
        } else {
          var hay = haystack(c);
          var tokens = q.split(/\s+/);
          ok = tokens.every(function (t) { return hay.indexOf(t) > -1; });
          if (state.tab !== "all") ok = ok && cat === state.tab;
        }
        c.hidden = !ok;
        if (ok) shown++;
      });

      seps.forEach(function (s) {
        var vis = q === "" && (state.tab === "all" || state.tab === "deal");
        if (mode === "top5" && state.tab === "all" && q === "") vis = false;
        s.hidden = !vis;
      });

      if (emptyEl) emptyEl.hidden = shown > 0;

      if (countEl) {
        if (q !== "") {
          countEl.textContent = "‘" + raw + "’ 검색 결과 " + shown + "개";
        } else if (state.tab === "travel") {
          countEl.textContent = "여행 투어·패스 " + counts.travel + "개 · 번호를 누르면 바로 예약";
        } else if (state.tab === "deal") {
          countEl.textContent = "여행·겨울 꿀템 " + counts.deal + "개 · 번호를 누르면 최저가로 이동";
        } else if (mode === "top5") {
          countEl.textContent = "Top 5 · 번호를 누르면 바로 열려요 · 검색하면 42개 전체";
        } else {
          countEl.textContent = "전체 " + counts.all + "개 · 번호를 누르면 바로 열려요";
        }
      }
      if (form) form.classList.toggle("has-value", raw.length > 0);
    }

    input.addEventListener("input", function () {
      state.q = input.value || "";
      if (state.q.trim() !== "") { /* 검색 시 탭은 유지하되, 숫자면 apply가 전체로 전환 */ }
      apply();
    });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && input.value) {
        e.preventDefault();
        input.value = "";
        state.q = "";
        apply();
      }
    });
    if (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        input.blur();
      });
    }
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        input.value = "";
        state.q = "";
        apply();
        input.focus();
      });
    }
    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        state.tab = t.getAttribute("data-tab") || "all";
        syncTabs();
        apply();
      });
    });

    /* 딥링크: #deals → 꿀템 탭으로 열기, #deal-25 등 카드 → 표시 후 스크롤 */
    function handleHash() {
      var h = (location.hash || "").replace("#", "");
      if (!h) return;
      if (h === "deals") {
        state.tab = "deal";
        state.q = "";
        input.value = "";
        syncTabs();
        apply();
        var sep = root.querySelector("#deals");
        if (sep) sep.scrollIntoView({ block: "start" });
        return;
      }
      var card = root.querySelector(".nb-card[id='" + h + "']");
      if (card) {
        var n = parseInt(card.getAttribute("data-n"), 10);
        if (mode === "top5" && n > 5) {
          /* index Top 5 모드에서도 딥링크 카드는 해당 카테고리 탭으로 펼쳐 보여 준다 */
          state.tab = card.getAttribute("data-cat") || "all";
          state.q = "";
          input.value = "";
          syncTabs();
          apply();
        } else if (state.tab !== "all" || state.q) {
          state.tab = "all";
          state.q = "";
          input.value = "";
          syncTabs();
          apply();
        }
        card.scrollIntoView({ block: "center" });
      }
    }

    handleHash();
    window.addEventListener("hashchange", handleHash);
    apply();
  });

  /* 접이식 섹션: 해시가 가리키는 대상이 닫힌 <details> 안이면 펼친다 */
  function openForHash() {
    var h = (location.hash || "").replace("#", "");
    if (!h) return;
    var t = document.getElementById(h);
    if (!t) return;
    var d = t.closest ? t.closest("details") : null;
    if (d) {
      d.open = true;
      t.scrollIntoView({ block: "start" });
    }
  }
  window.addEventListener("hashchange", openForHash);
  openForHash();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", openForHash);
})();
