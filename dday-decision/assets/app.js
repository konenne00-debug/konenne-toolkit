/* D-day 결정표 — client behaviour
   The static HTML already contains the full plan (for crawlers and no-JS readers).
   This file re-renders the plan when the date / variant inputs change, remembers
   ticked items in localStorage, and exports .ics / text / PNG / link. */
(function () {
  "use strict";

  var DATA = window.DDAY;
  var root = document.body.getAttribute("data-root") || ".";
  var page = document.body.getAttribute("data-page") || "";
  var WEEKDAYS = ["일", "월", "화", "수", "목", "금", "토"];
  var STORE_PREFIX = "dday-checklist:v1:";

  var state = {
    scenario: document.body.getAttribute("data-scenario") || "move-in",
    date: null,
    variants: {}
  };
  var toastTimer = null;

  // ------------------------------------------------------------------ helpers
  function $(sel, ctx) { return (ctx || document).querySelector(sel); }
  function $all(sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function todayKST() {
    try {
      var parts = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date());
      var o = {};
      parts.forEach(function (p) { o[p.type] = p.value; });
      return new Date(Date.UTC(+o.year, +o.month - 1, +o.day));
    } catch (e) {
      var d = new Date();
      return new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
    }
  }
  function parseISODate(s) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(s || "")) return null;
    var m = s.split("-").map(Number);
    var d = new Date(Date.UTC(m[0], m[1] - 1, m[2]));
    if (d.getUTCFullYear() !== m[0] || d.getUTCMonth() !== m[1] - 1 || d.getUTCDate() !== m[2]) return null;
    if (m[0] < 2000 || m[0] > 2100) return null;
    return d;
  }
  function iso(d) { return d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate()); }
  function addDays(d, n) { return new Date(d.getTime() + n * 86400000); }
  function diffDays(a, b) { return Math.round((a - b) / 86400000); }
  function mdDot(d) { return (d.getUTCMonth() + 1) + "." + d.getUTCDate(); }
  function mdDate(d) { return (d.getUTCMonth() + 1) + "월 " + d.getUTCDate() + "일"; }
  function fullDate(d) { return d.getUTCFullYear() + "년 " + (d.getUTCMonth() + 1) + "월 " + d.getUTCDate() + "일 (" + WEEKDAYS[d.getUTCDay()] + ")"; }
  function weekday(d) { return WEEKDAYS[d.getUTCDay()]; }
  function ddayText(off) { return off === 0 ? "D-day" : off < 0 ? "D-" + Math.abs(off) : "D+" + off; }
  function fmtScore(v) { return (v == null) ? "—" : Number(v).toLocaleString("ko-KR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }); }

  function toast(msg) {
    var el = $("#toast");
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, 2600);
  }

  // ------------------------------------------------------------- statusRegion
  // One dedicated live region (#diag-status, role="status" aria-live="polite")
  // for every non-happy path of the diagnostic tool, so nothing is swallowed:
  //   "busy"  → shown immediately while a diagnosis is computed ("진단 결과를 계산하는 중…")
  //   "slow"  → after 900 ms the same region turns into a slow-response notice
  //   "empty" → empty query / search returned 0 matches
  //   "error" → data.js missing, DDAY.diag missing, or a render step threw
  //   "info"  → several candidates matched; pick one
  var statusRegion = (function () {
    var el = null;
    var slowTimer = null;
    function node() { return el || (el = $("[data-status-region]")); }
    function set(kind, msg) {
      var n = node();
      if (!n) return;
      n.setAttribute("data-kind", kind || "");
      n.textContent = msg || "";
      n.hidden = !msg;
    }
    function begin(msg, slowMsg) {
      clearTimeout(slowTimer);
      set("busy", msg || "진단 결과를 계산하는 중…");
      slowTimer = setTimeout(function () {
        var n = node();
        if (n && n.getAttribute("data-kind") === "busy") {
          set("slow", slowMsg || "생각보다 오래 걸리고 있어요. 화면이 멈춘 것은 아니니 조금만 기다려 주세요.");
        }
      }, 900);
    }
    function end() { clearTimeout(slowTimer); set("", ""); }
    return { set: set, begin: begin, end: end, node: node };
  })();

  // ------------------------------------------------------------ v5 diagnostic
  // 「AI 믿고 사도 될까? 3초 역전·분열 진단기」
  // Everything below reads window.DDAY.diag (built by scripts/build_site.py from
  // GenRank.com API v2 responses: rankings, history, matrix, citations).
  var DIAG_TAB = "search";

  function normQ(s) { return String(s == null ? "" : s).toLowerCase().replace(/\s+/g, "").replace(/[\-_·.,()]/g, ""); }
  function diagReady() { return !!(DATA && DATA.diag && DATA.diag.categories && DATA.diag.models && DATA.diag.brands); }

  function diagPicksHtml(picks, leaderName) {
    return picks.map(function (p) {
      return '<li class="pk ' + (p.is_leader ? "pk-agree" : "pk-dissent") + '">' +
        '<span class="pk-m">' + esc(p.model) + '</span>' +
        '<span class="pk-v">' + (p.entity ? esc(p.entity) : "—") + " · " + p.mentions + "회</span>" +
        '<span class="pk-s">' + (p.is_leader ? "공식 1위 일치" : "‘" + esc(leaderName) + "’ 언급 " + p.leader_mentions + "회") + "</span></li>";
    }).join("");
  }
  function diagSeqHtml(sequence) {
    return sequence.map(function (s, i, arr) {
      return '<li' + (i === arr.length - 1 ? ' class="is-now"' : "") + '><span class="sq-w">' + esc(s.week) + '</span><span class="sq-l">' + esc(s.leader || "기록 없음") + "</span></li>";
    }).join("");
  }
  function diagSearchLinksHtml(links) {
    return links.map(function (l) {
      return '<a class="btn btn-ghost" href="' + esc(l.url) + '" target="_blank" rel="noopener">' + esc(l.label) + "</a>";
    }).join("");
  }

  function diagCatHtml(c) {
    var warn = c.consensus.agree === 0 ? ' → <b class="dc-warn">완전 분열</b>' : (c.consensus.warning ? ' → <b class="dc-warn">이견 경고</b>' : (c.consensus.unanimous ? " → <b>만장일치</b>" : ""));
    return '<article class="diag-card" data-diag-card data-cat="' + esc(c.key) + '">' +
      '<header class="dc-head">' +
        '<p class="dc-kicker">진단 대상 · <b>' + esc(c.name) + '</b> (카테고리) · 공식 1위 ‘' + esc(c.leader.name) + '’ ' + fmtScore(c.leader.score) + '점 · GenRank.com ' + esc(c.week_label) + '</p>' +
        '<h3 class="dc-title" data-dc-title>' + esc(c.dc_title) + '</h3>' +
        '<p class="dc-verdict"><span class="stamp stamp-' + esc(c.verdict_code) + '">' + esc(c.verdict_short) + '</span> <span>' + esc(c.verdict_label) + '</span> <span class="dc-why">' + esc(c.why) + '</span></p>' +
      '</header>' +
      '<ol class="dc-steps">' +
        '<li class="dc-step dc-step-1">' +
          '<p class="dc-n">① 지금 1위, AI 분열·편향 상태인가</p>' +
          '<p class="dc-big"><span data-dc-big>' + c.consensus.agree + '</span><span>/' + c.consensus.total + '</span></p>' +
          '<p class="dc-lead">최근 4주 매트릭스(<code>matrix</code>, ' + esc(c.matrix_window) + ')에서 6개 AI 서비스 중 <b>' + c.consensus.agree + '곳</b>이 공식 1위 ‘' + esc(c.leader.name) + '’를 가장 많이 언급했습니다.' + warn + '</p>' +
          '<ul class="picks6" aria-label="6개 AI 서비스가 가장 많이 언급한 브랜드">' + diagPicksHtml(c.consensus.picks, c.leader.name) + '</ul>' +
          '<p class="dc-src">' + esc(c.sources_text) + '</p>' +
        '</li>' +
        '<li class="dc-step dc-step-2">' +
          '<p class="dc-n">② 최근 10주, 1위 자리는 몇 번 뒤집혔나</p>' +
          '<p class="dc-big">' + c.volatility.leader_changes + '<span>회</span></p>' +
          '<p class="dc-lead">최근 ' + c.volatility.weeks + '주 기록(<code>history</code>)에서 1위 교체 <b>' + c.volatility.leader_changes + '회</b> · 현재 1위 ‘' + esc(c.leader.name) + '’ 연속 ' + c.volatility.streak + '주. ' + esc(c.volatility.signal) + '</p>' +
          '<ol class="seq" aria-label="주별 1위 기록">' + diagSeqHtml(c.volatility.sequence) + '</ol>' +
        '</li>' +
        '<li class="dc-step dc-step-3">' +
          '<p class="dc-n">③ 직접 비교·확인</p>' +
          '<div class="dc-actions">' +
            '<a class="btn btn-primary" href="' + esc(c.cat_url) + '" target="_blank" rel="noopener">GenRank ' + esc(c.name) + ' 순위 ↗</a>' +
            '<a class="btn" href="' + esc(c.leader.entity_url) + '" target="_blank" rel="noopener">1위 ‘' + esc(c.leader.name) + '’ GenRank ↗</a>' +
            '<a class="btn" href="' + esc(c.q_url) + '" target="_blank" rel="noopener">GenRank 질문 원문 ↗</a>' +
            diagSearchLinksHtml(c.search_links) +
            (c.item_id ? '<a class="btn" href="' + esc(root) + '/items/' + esc(c.item_id) + '/index.html">‘' + esc(c.name) + '’ 근거 페이지 →</a>' : "") +
          '</div>' +
          '<p class="dc-copyline"><button type="button" class="btn btn-ghost" data-diag-copy data-query="' + esc(c.copy_query) + '">검색어 복사</button> <span class="muted">검색어: ' + esc(c.copy_query) + '</span></p>' +
        '</li>' +
      '</ol>' +
    '</article>';
  }

  function diagBrandHtml(b) {
    var c = DATA.diag.categories[b.cat_key];
    var models = DATA.diag.models;
    var rankTxt = b.rank ? (b.rank + "위") : "순위권 밖";
    var chips = b.mentions.map(function (m, i) {
      var model = models[i] ? models[i].name : ("AI " + (i + 1));
      var p = c.consensus.picks[i];
      var isPick = !!(p && p.entity && p.entity === b.name);
      return '<li class="pk ' + (isPick ? "pk-agree" : (m > 0 ? "pk-dissent" : "pk-none")) + '">' +
        '<span class="pk-m">' + esc(model) + '</span>' +
        '<span class="pk-v">' + m + '회 언급</span>' +
        '<span class="pk-s">' + (isPick ? "이 AI의 최다 언급" : "이 AI의 최다: " + esc(p && p.entity ? p.entity : "—")) + '</span></li>';
    }).join("");
    var title;
    var gapTxt = (b.gap_pct != null) ? (b.gap_pct + "% 차") : "비교 중";
    if (b.is_leader) title = c.dc_title;
    else if (!b.brand_picks) title = "6개 AI 중 0곳이 ‘" + b.name + "’를 가장 많이 언급하지 않았어요 — 공식 " + rankTxt + ", 1위 ‘" + b.leader_name + "’와 " + gapTxt + ".";
    else title = "6개 AI 중 " + b.brand_picks + "곳이 ‘" + b.name + "’를 가장 많이 언급했어요 — 공식 " + rankTxt + ", 1위 ‘" + b.leader_name + "’와 " + gapTxt + ".";
    var trail = "";
    if (b.trail && b.trail.length) {
      trail = '<p class="dc-sub">‘' + esc(b.name) + '’ 최근 주별 순위</p><ol class="seq" aria-label="이 브랜드 주별 순위">' + b.trail.map(function (t, i, arr) {
        return '<li' + (i === arr.length - 1 ? ' class="is-now"' : "") + '><span class="sq-w">' + esc(t.week) + '</span><span class="sq-l">' + esc(t.rank) + "위</span></li>";
      }).join("") + "</ol>";
    }
    var q = encodeURIComponent(b.name + " vs " + b.leader_name + " " + b.cat_name + " 비교");
    var qg = encodeURIComponent(b.name + " " + b.leader_name + " " + b.cat_name + " 비교 후기");
    var qd = encodeURIComponent(b.name);
    var stamp = b.is_leader ? c.verdict_code : "compare";
    var stampShort = b.is_leader ? c.verdict_short : (b.brand_picks > 0 ? "주목" : "비교 외");
    return '<article class="diag-card" data-diag-card data-brand="' + esc(b.name) + '">' +
      '<header class="dc-head">' +
        '<p class="dc-kicker">진단 대상 · <b>' + esc(b.name) + '</b> (브랜드) · ' + esc(b.cat_name) + ' 공식 ' + esc(rankTxt) + ' · 1위 ‘' + esc(b.leader_name) + '’ · GenRank.com ' + esc(DATA.meta.week_label) + '</p>' +
        '<h3 class="dc-title" data-dc-title>' + esc(title) + '</h3>' +
        '<p class="dc-verdict"><span class="stamp stamp-' + esc(stamp) + '">' + esc(stampShort) + '</span> <span>' + esc(c.verdict_label) + '</span> <span class="dc-why">' + esc(c.why) + '</span></p>' +
      '</header>' +
      '<ol class="dc-steps">' +
        '<li class="dc-step dc-step-1">' +
          '<p class="dc-n">① 이 브랜드, AI 분열·편향 상태인가</p>' +
          '<p class="dc-big"><span data-dc-big>' + b.brand_picks + '</span><span>/' + c.consensus.total + '</span></p>' +
          '<p class="dc-lead">최근 4주 매트릭스(<code>matrix</code>, ' + esc(c.matrix_window) + ')에서 ‘' + esc(b.name) + '’를 가장 많이 언급한 AI는 <b>' + b.brand_picks + '곳</b>입니다. 4주 언급 합계 <b>' + b.total_mentions + '회</b> — 가장 많이 꺼낸 AI는 ' + esc(b.top_model || "—") + '(' + b.top_model_mentions + '회).</p>' +
          '<ul class="picks6" aria-label="AI 서비스별 이 브랜드 언급 횟수">' + chips + '</ul>' +
          '<p class="dc-src">' + esc(c.sources_text) + '</p>' +
        '</li>' +
        '<li class="dc-step dc-step-2">' +
          '<p class="dc-n">② 최근 10주, 1위 자리는 몇 번 뒤집혔나</p>' +
          '<p class="dc-big">' + c.volatility.leader_changes + '<span>회</span></p>' +
          '<p class="dc-lead">‘' + esc(c.name) + '’ 카테고리의 10주 기록(<code>history</code>)에서 1위 교체 <b>' + c.volatility.leader_changes + '회</b> · 현재 1위 ‘' + esc(c.leader.name) + '’ 연속 ' + c.volatility.streak + '주. ' + esc(c.volatility.signal) + '</p>' +
          trail +
          '<ol class="seq" aria-label="주별 1위 기록">' + diagSeqHtml(c.volatility.sequence) + '</ol>' +
        '</li>' +
        '<li class="dc-step dc-step-3">' +
          '<p class="dc-n">③ 직접 비교·확인</p>' +
          '<div class="dc-actions">' +
            '<a class="btn btn-primary" href="' + esc(b.entity_url) + '" target="_blank" rel="noopener">‘' + esc(b.name) + '’ GenRank 페이지 ↗</a>' +
            '<a class="btn" href="' + esc(c.cat_url) + '" target="_blank" rel="noopener">GenRank ' + esc(c.name) + ' 순위 ↗</a>' +
            '<a class="btn" href="' + esc(c.q_url) + '" target="_blank" rel="noopener">GenRank 질문 원문 ↗</a>' +
            '<a class="btn btn-ghost" href="https://search.naver.com/search.naver?query=' + q + '" target="_blank" rel="noopener">네이버에서 ‘' + esc(b.name) + ' vs ' + esc(b.leader_name) + '’ 검색 ↗</a>' +
            '<a class="btn btn-ghost" href="https://search.danawa.com/dsearch.php?query=' + qd + '" target="_blank" rel="noopener">다나와에서 ‘' + esc(b.name) + '’ 가격 확인 ↗</a>' +
            '<a class="btn btn-ghost" href="https://www.google.com/search?q=' + qg + '" target="_blank" rel="noopener">Google에서 비교 후기 검색 ↗</a>' +
            (b.item_id ? '<a class="btn" href="' + esc(root) + '/items/' + esc(b.item_id) + '/index.html">‘' + esc(c.name) + '’ 근거 페이지 →</a>' : "") +
          '</div>' +
          '<p class="dc-copyline"><button type="button" class="btn btn-ghost" data-diag-copy data-query="' + esc(b.name + " vs " + b.leader_name + " " + b.cat_name + " 비교") + '">검색어 복사</button> <span class="muted">검색어: ' + esc(b.name + " vs " + b.leader_name + " " + b.cat_name + " 비교") + '</span></p>' +
        '</li>' +
      '</ol>' +
    '</article>';
  }

  function diagDayHtml(scn, d) {
    var today = todayKST();
    var rows = itemsOf(scn).map(function (it) { return { it: it, target: addDays(d, it.offset), offset: it.offset }; });
    var n = rows.length;
    var warn = rows.filter(function (r) { return r.it.signals && r.it.signals.consensus.warning; });
    var severe = rows.filter(function (r) { return r.it.signals && r.it.signals.consensus.agree <= 1; });
    var highVol = rows.filter(function (r) { return r.it.signals && r.it.signals.volatility.level === "high"; });
    var wait = rows.filter(function (r) { return r.it.verdict_code === "wait"; });
    var go = rows.filter(function (r) { return r.it.verdict_code === "go"; });
    var risky = warn.slice().sort(function (a, b) { return a.it.signals.consensus.agree - b.it.signals.consensus.agree; }).slice(0, 5);
    var riskyHtml = risky.map(function (r) {
      var sg = r.it.signals;
      return '<li class="pk ' + (sg.consensus.warning ? "pk-dissent" : "pk-agree") + '">' +
        '<span class="pk-m"><a href="' + esc(root) + '/items/' + esc(r.it.id) + '/index.html">' + esc(r.it.name) + '</a></span>' +
        '<span class="pk-v">AI 합의 ' + sg.consensus.agree + '/' + sg.consensus.total + ' · 변동 ' + esc(sg.volatility.level_label) + '</span>' +
        '<span class="pk-s">' + esc(r.it.verdict_short) + ' · ' + ddayText(r.offset) + ' (' + mdDot(r.target) + ')</span></li>';
    }).join("");
    var daysLeft = diffDays(d, today);
    var dl = daysLeft >= 0 ? ("오늘부터 " + daysLeft + "일 남음") : ("오늘 기준 " + Math.abs(daysLeft) + "일 지남");
    var title = scn.nav + " 결정표 " + n + "개 항목 중 " + warn.length + "개가 AI 이견 경고 — " + wait.length + "개는 ‘한 에디션 더 보기(보류)’";
    var applyHref = location.pathname + "?s=" + scn.id + "&d=" + iso(d) + "#dday-title";
    return '<article class="diag-card diag-card-day">' +
      '<header class="dc-head">' +
        '<p class="dc-kicker">진단 대상 · <b>' + esc(scn.nav) + '</b> D-day ' + esc(fullDate(d)) + ' (' + esc(dl) + ') · GenRank.com ' + esc(DATA.meta.week_label) + '</p>' +
        '<h3 class="dc-title" data-dc-title>' + esc(title) + '</h3>' +
        '<p class="dc-verdict"><span class="stamp stamp-wait">보류 ' + wait.length + '</span> <span>지금 결정 ' + go.length + ' · 비교 ' + (n - go.length - wait.length) + ' · 보류 ' + wait.length + '</span></p>' +
      '</header>' +
      '<ol class="dc-steps">' +
        '<li class="dc-step dc-step-1">' +
          '<p class="dc-n">① 지금 정할 항목 중 AI 분열·편향 상태</p>' +
          '<p class="dc-big"><span data-dc-big>' + warn.length + '</span><span>/' + n + '</span></p>' +
          '<p class="dc-lead">6개 AI 중 3곳 이하만 공식 1위를 가장 많이 언급한 항목이 <b>' + warn.length + '개</b>, 그중 0~1곳만 동의한 ‘완전 분열’이 <b>' + severe.length + '개</b>입니다. 가장 위험한 항목부터:</p>' +
          '<ul class="picks6" aria-label="위험 신호가 큰 항목">' + (riskyHtml || '<li class="pk pk-agree"><span class="pk-m">위험 항목 없음</span><span class="pk-v">모든 항목 4/6 이상 동의</span><span class="pk-s">좋은 상태</span></li>') + '</ul>' +
        '</li>' +
        '<li class="dc-step dc-step-2">' +
          '<p class="dc-n">② 최근 10주, 1위 자리가 흔들린 항목</p>' +
          '<p class="dc-big">' + highVol.length + '<span>/' + n + '</span></p>' +
          '<p class="dc-lead">10주간 1위 교체 3회 이상 또는 3위권 새 진입 7회 이상(흔들림)인 항목이 <b>' + highVol.length + '개</b>입니다. “한 에디션 더 보고 정하세요” 판정(보류)은 ' + wait.length + '개, “지금 정해도 돼요”(확정)는 ' + go.length + '개입니다.</p>' +
        '</li>' +
        '<li class="dc-step dc-step-3">' +
          '<p class="dc-n">③ 결정표로 이어서 하기</p>' +
          '<div class="dc-actions">' +
            '<a class="btn btn-primary" href="' + esc(applyHref) + '">이 날짜로 D-day 결정표 열기 →</a>' +
            '<a class="btn" href="' + esc(root) + '/' + esc(scn.path) + '/index.html">' + esc(scn.title) + ' 전체 보기</a>' +
            '<a class="btn btn-ghost" href="' + esc(root) + '/items/index.html">품목 사전 ' + n + '개 항목 →</a>' +
          '</div>' +
        '</li>' +
      '</ol>' +
    '</article>';
  }

  function diagFind(query) {
    var q = normQ(query);
    var cats = [], brands = [];
    if (!q) return { cats: cats, brands: brands };
    var d = DATA.diag;
    Object.keys(d.categories).forEach(function (k) {
      var c = d.categories[k];
      var nn = normQ(c.name);
      if (nn === q) cats.push({ c: c, score: 0 });
      else if (nn.indexOf(q) !== -1) cats.push({ c: c, score: 1 });
      else if (k.toLowerCase().indexOf(q) !== -1) cats.push({ c: c, score: 2 });
    });
    d.brands.forEach(function (b, i) {
      var nn = normQ(b.name);
      if (nn === q) brands.push({ b: b, i: i, score: 0 });
      else if (nn.indexOf(q) !== -1) brands.push({ b: b, i: i, score: 1 });
      else if (q.length >= 2 && q.indexOf(nn) !== -1 && nn.length >= 2) brands.push({ b: b, i: i, score: 2 });
    });
    cats.sort(function (a, b) { return a.score - b.score; });
    brands.sort(function (a, b) { var d1 = a.score - b.score; if (d1) return d1; var d2 = b.b.brand_picks - a.b.brand_picks; if (d2) return d2; return (a.b.rank || 99) - (b.b.rank || 99); });
    return { cats: cats, brands: brands };
  }

  function diagCandidatesHtml(res) {
    var out = '<article class="diag-card diag-card-pick"><header class="dc-head"><p class="dc-kicker">검색 결과 · 여러 개 일치</p><h3 class="dc-title">어느 것을 진단할까요?</h3></header><div class="dc-actions">';
    res.cats.forEach(function (x) {
      out += '<button type="button" class="btn" data-diag-pick="cat" data-diag-key="' + esc(x.c.key) + '">카테고리 · ' + esc(x.c.name) + '</button>';
    });
    res.brands.slice(0, 10).forEach(function (x) {
      out += '<button type="button" class="btn" data-diag-pick="brand" data-diag-idx="' + x.i + '">브랜드 · ' + esc(x.b.name) + ' <small>' + esc(x.b.cat_name) + '</small></button>';
    });
    out += "</div></article>";
    return out;
  }

  function diagRunSearch(query) {
    var resultEl = $("[data-diag-result]");
    if (!resultEl) return;
    if (!normQ(query)) {
      statusRegion.set("empty", "브랜드나 카테고리 이름을 입력해 주세요. 예: 조명, 필립스 휴, 닥터바이");
      return;
    }
    var res = diagFind(query);
    var total = res.cats.length + res.brands.length;
    if (total === 0) {
      statusRegion.set("empty", "검색 결과 0건 — ‘" + query + "’에 해당하는 브랜드·카테고리가 없어요. 담은 대상은 카테고리 " + Object.keys(DATA.diag.categories).length + "개와 각 카테고리 상위 브랜드 " + DATA.diag.brands.length + "개입니다. 예: 조명, 필립스 휴, 인터넷");
      return;
    }
    try {
      var exactCats = res.cats.filter(function (x) { return x.score === 0; });
      var exactBrands = res.brands.filter(function (x) { return x.score === 0; });
      if (total === 1) {
        resultEl.innerHTML = res.cats.length ? diagCatHtml(res.cats[0].c) : diagBrandHtml(res.brands[0].b);
        statusRegion.end();
        return;
      }
      if (exactCats.length === 1 && exactBrands.length === 0) {
        resultEl.innerHTML = diagCatHtml(exactCats[0].c);
        statusRegion.end();
        return;
      }
      if (exactCats.length === 0 && exactBrands.length === 1) {
        resultEl.innerHTML = diagBrandHtml(exactBrands[0].b);
        statusRegion.end();
        return;
      }
      resultEl.innerHTML = diagCandidatesHtml(res);
      statusRegion.set("info", "검색 결과 " + total + "건 — 아래에서 하나를 골라 주세요.");
    } catch (err) {
      statusRegion.set("error", "진단을 그리지 못했어요. 새로고침하거나 다른 이름으로 다시 검색해 주세요.");
      try { if (window.console && console.warn) console.warn("diag render error", err); } catch (e) {}
    }
  }

  function switchDiagTab(mode) {
    DIAG_TAB = mode;
    $all("[data-diag-tab]").forEach(function (b) {
      var on = b.getAttribute("data-diag-tab") === mode;
      b.classList.toggle("is-on", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    $all("[data-diag-panel]").forEach(function (p) { p.hidden = p.getAttribute("data-diag-panel") !== mode; });
  }

  function initDiag() {
    var wrap = $("[data-diag]");
    if (!wrap) return; // sub pages carry no diagnostic tool
    var form = $("#diag-form");
    var dateForm = $("#diag-date-form");
    var input = $("#diag-q");
    if (!diagReady()) {
      statusRegion.set("error", "진단 데이터(data.js)를 불러오지 못했어요. 정적 HTML의 기본 진단 카드는 그대로 볼 수 있고, 새로고침하면 다시 시도합니다.");
    }
    if (form) {
      form.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var q = input ? input.value : "";
        if (!diagReady()) { statusRegion.set("error", "진단 데이터를 불러오지 못해 진단할 수 없어요. 새로고침해 주세요."); return; }
        if (!normQ(q)) { statusRegion.set("empty", "브랜드나 카테고리 이름을 입력해 주세요. 예: 조명, 필립스 휴, 닥터바이"); if (input) input.focus(); return; }
        statusRegion.begin("진단 결과를 계산하는 중…");
        setTimeout(function () { try { diagRunSearch(q); } catch (err) { statusRegion.set("error", "진단 중 오류가 났어요. 새로고침해 주세요."); } }, 120);
      });
    }
    if (dateForm) {
      dateForm.addEventListener("submit", function (ev) {
        ev.preventDefault();
        if (!diagReady()) { statusRegion.set("error", "진단 데이터를 불러오지 못해 진단할 수 없어요. 새로고침해 주세요."); return; }
        var scnId = $("#diag-scn") ? $("#diag-scn").value : "move-in";
        var dv = $("#diag-date") ? $("#diag-date").value : "";
        var scn = scenarioById(scnId);
        var dd = parseISODate(dv);
        if (!scn || !dd) { statusRegion.set("empty", "날짜를 골라 주세요. 예: 2027-01-12"); return; }
        statusRegion.begin("내 D-day를 계산하는 중…");
        setTimeout(function () {
          try {
            var r = $("[data-diag-result]");
            if (r) r.innerHTML = diagDayHtml(scn, dd);
            statusRegion.end();
          } catch (err) { statusRegion.set("error", "D-day 진단을 그리지 못했어요. 새로고침해 주세요."); }
        }, 120);
      });
    }
    wrap.addEventListener("click", function (ev) {
      var t = ev.target;
      var tab = t.closest ? t.closest("[data-diag-tab]") : null;
      if (tab) { switchDiagTab(tab.getAttribute("data-diag-tab")); return; }
      var pick = t.closest ? t.closest("[data-diag-pick]") : null;
      if (pick) {
        if (!diagReady()) { statusRegion.set("error", "진단 데이터를 불러오지 못했어요."); return; }
        try {
          var html = pick.getAttribute("data-diag-pick") === "cat"
            ? diagCatHtml(DATA.diag.categories[pick.getAttribute("data-diag-key")])
            : diagBrandHtml(DATA.diag.brands[+pick.getAttribute("data-diag-idx")]);
          var resEl = $("[data-diag-result]");
          if (resEl) resEl.innerHTML = html;
          statusRegion.end();
          if (resEl && resEl.scrollIntoView) resEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } catch (err) { statusRegion.set("error", "진단을 그리지 못했어요. 새로고침해 주세요."); }
        return;
      }
      var cp = t.closest ? t.closest("[data-diag-copy]") : null;
      if (cp) { copyText(cp.getAttribute("data-query") || "", "검색어를 복사했어요"); return; }
    });
  }

  function init() {
    try { initDiag(); } catch (err) { statusRegion.set("error", "진단 도구를 준비하지 못했어요. 새로고침해 주세요."); }
    try { initCore(); } catch (err) { renderError(err); }
  }


    function scenarioById(id) {
    for (var i = 0; i < DATA.scenarios.length; i++) if (DATA.scenarios[i].id === id) return DATA.scenarios[i];
    return null;
  }
  function itemsOf(scn) {
    return scn.item_ids.map(function (id) { return DATA.items[id]; }).filter(Boolean);
  }
  function variantsKey() {
    return Object.keys(state.variants).sort().map(function (k) { return k + "=" + state.variants[k]; }).join("&");
  }
  function variantLabel(scn) {
    var labels = [];
    scn.variants.forEach(function (v) {
      if (v.key === "taste") return;
      v.options.forEach(function (o) { if (o.value === state.variants[v.key]) labels.push(o.label); });
    });
    labels.push(state.variants.taste === "value" ? "알뜰 기준" : "제대로 기준");
    return labels.join(" · ");
  }
  function allowed(item) {
    var v = item.variants || {};
    for (var k in v) {
      if (Object.prototype.hasOwnProperty.call(v, k) && state.variants[k] && v[k].indexOf(state.variants[k]) === -1) return false;
    }
    return true;
  }
  function itemQuestionText(item) {
    if (item.q_by_variant) {
      for (var k in state.variants) {
        if (item.q_by_variant[state.variants[k]] !== undefined) return item.q_by_variant[state.variants[k]];
      }
    }
    return item.q_text;
  }
  function bucketIndex(scn, offset) {
    for (var i = 0; i < scn.bucket_labels.length; i++) if (offset <= scn.bucket_labels[i].max) return i;
    return scn.bucket_labels.length - 1;
  }

  // ------------------------------------------------------------------- build
  function buildPlan() {
    var scn = scenarioById(state.scenario);
    var today = todayKST();
    var rows = [];
    itemsOf(scn).forEach(function (item) {
      if (!allowed(item)) return;
      var target = addDays(state.date, item.offset);
      rows.push({ item: item, target: target, offset: item.offset, bucket: bucketIndex(scn, item.offset), isLate: target < today });
    });
    rows.sort(function (a, b) { return a.target - b.target || (a.item.id < b.item.id ? -1 : 1); });
    var buckets = [];
    scn.bucket_labels.forEach(function (b, i) {
      var rs = rows.filter(function (r) { return r.bucket === i; });
      if (!rs.length) return;
      rs.sort(function (a, b) { return a.target - b.target; });
      buckets.push({ index: i, label: b.label, note: b.note, from: rs[0].target, to: rs[rs.length - 1].target, rows: rs });
    });
    var counts = { go: 0, compare: 0, wait: 0 };
    rows.forEach(function (r) { counts[r.item.verdict_code] = (counts[r.item.verdict_code] || 0) + 1; });
    return { scn: scn, today: today, rows: rows, buckets: buckets, counts: counts, daysLeft: diffDays(state.date, today) };
  }

  function rowHtml(r) {
    var it = r.item;
    var best = state.variants.taste !== "value";
    var top3 = it.top3.map(function (p, i) {
      var chosen = best && i === 0 ? " is-chosen" : "";
      return '<li class="pick pick-' + (i + 1) + chosen + '">' +
        '<span class="rk" aria-hidden="true">' + (i + 1) + "</span>" +
        '<a class="pname" href="' + esc(p.entity_url) + '" target="_blank" rel="noopener">' + esc(p.name) + "</a>" +
        '<span class="pscore">' + fmtScore(p.score) + "</span>" +
        '<span class="pdelta ' + esc(p.delta_dir) + '">' + esc(p.delta_text) + "</span></li>";
    }).join("");
    var valueLine = "";
    if (it.value_pick) {
      var vp = it.value_pick;
      valueLine = '<p class="value-line' + (best ? "" : " is-chosen") + '"><span class="vtag">알뜰 질문 1순위</span>' +
        '<a href="' + esc(vp.url) + '" target="_blank" rel="noopener">' + esc(vp.name) + "</a>" +
        '<span class="vmeta">4주 답변 ' + vp.trials + "개 중 " + vp.mentions + "번 언급" + (vp.low_sample ? " · 표본 적음" : "") + "</span></p>";
    }
    var cites = "";
    if (it.cites && it.cites.length) {
      cites = '<p class="cites"><span class="ctag">AI가 인용한 원문</span>' + it.cites.map(function (c) {
        return '<a href="' + esc(c.url) + '" target="_blank" rel="noopener nofollow">' + esc(c.domain) + "</a>";
      }).join('<span class="sep">·</span>') + "</p>";
    }
    var sigs = "";
    if (it.signals) {
      var sg = it.signals;
      sigs = '<p class="sigs" aria-label="GenRank.com 응답에서 직접 계산한 신호">' +
        '<span class="sig sig-cons' + (sg.consensus.warning ? " warn" : "") + '" title="최근 4주 matrix 응답에서 6개 AI 중 몇 곳이 공식 1위를 가장 많이 언급했는지">AI 합의 ' + sg.consensus.agree + "/" + sg.consensus.total + (sg.consensus.warning ? " · 이견" : "") + "</span>" +
        '<span class="sig sig-vol sig-vol-' + esc(sg.volatility.level) + '" title="' + esc(sg.volatility.signal) + '">변동 ' + esc(sg.volatility.level_label) + "</span>" +
        '<span class="sig sig-src" title="citations 응답에서 상위 3개 도메인이 인용에서 차지하는 비중">출처 집중 ' + sg.sources.top3_pct + "%</span></p>";
    }
    return '<li class="row' + (r.isLate ? " is-late" : "") + '" data-item="' + esc(it.id) + '" data-offset="' + r.offset + '" data-verdict="' + esc(it.verdict_code) + '">' +
      '<div class="row-when">' +
        '<span class="date-md">' + mdDot(r.target) + "</span>" +
        '<span class="date-wd">' + weekday(r.target) + "</span>" +
        '<span class="dday">' + ddayText(r.offset) + "</span>" +
        '<span class="late-tag"' + (r.isLate ? "" : " hidden") + ">지금 바로</span>" +
      "</div>" +
      '<div class="row-main">' +
        '<div class="row-title"><h3><a href="' + esc(root) + "/items/" + esc(it.id) + '/index.html">' + esc(it.name) + "</a></h3>" +
        '<span class="kind">' + esc(it.kind) + "</span>" +
        '<a class="gr-link" href="' + esc(it.cat_url) + '" target="_blank" rel="noopener">GenRank ' + esc(it.cat_name) + ' 순위 ↗</a></div>' +
        '<p class="qline"><span class="qtag">AI에게 묻는 말</span> “' + esc(itemQuestionText(it)) + '” <a class="gr-link" href="' + esc(it.q_url) + '" target="_blank" rel="noopener">GenRank 질문 원문 ↗</a></p>' +
        '<ol class="picks" aria-label="GenRank.com ' + esc(DATA.meta.week_label) + ' AI 추천 1~3위">' + top3 + "</ol>" +
        valueLine + cites + sigs +
      "</div>" +
      '<div class="row-side">' +
        '<div class="verdict-line"><span class="stamp stamp-' + esc(it.verdict_code) + '">' + esc(it.verdict_short) + "</span>" +
        '<span class="verdict-text">' + esc(it.verdict_label) + "</span></div>" +
        '<p class="why">' + esc(it.why) + "</p>" +
        '<div class="row-actions"><a class="detail-link" href="' + esc(root) + "/items/" + esc(it.id) + '/index.html">근거·원문 보기 →</a>' +
        '<label class="check"><input type="checkbox" data-check="' + esc(it.id) + '"><span>정함</span></label></div>' +
      "</div>" +
    "</li>";
  }

  function render() {
    var planEl = $("[data-plan]");
    if (!planEl) return;
    var p = buildPlan();
    var scn = p.scn;

    var dateEl = $("[data-plan-date]", planEl);
    if (dateEl) { dateEl.textContent = fullDate(state.date); dateEl.setAttribute("datetime", iso(state.date)); }
    var variantEl = $("[data-plan-variant]", planEl);
    if (variantEl) variantEl.innerHTML = esc(scn.event_label) + ' <span class="dot">·</span> ' + esc(variantLabel(scn)) + (p.daysLeft < 0 ? ' <span class="dot">·</span> 지난 날짜' : "");
    var subEl = $("[data-plan-sub]", planEl);
    if (subEl) {
      var dtext = p.daysLeft >= 0
        ? "오늘(" + fullDate(p.today) + ")부터 " + p.daysLeft + "일 남았어요"
        : "오늘(" + fullDate(p.today) + ") 기준으로 " + Math.abs(p.daysLeft) + "일 지났어요";
      subEl.textContent = dtext + "  ·  항목 " + p.rows.length + "개  ·  지금 결정 " + p.counts.go + " · 비교 " + p.counts.compare + " · 보류 " + p.counts.wait;
    }
    var tl = $("[data-timeline]", planEl);
    if (tl) {
      if (!p.buckets.length) {
        tl.innerHTML = '<li class="data-error"><b>선택한 조건에 맞는 항목이 없어요.</b> 다른 기준(예: 원룸·투룸 ↔ 아파트)을 골라 보시거나, <a href="' + esc(root) + '/items/index.html">품목 사전</a>에서 전체 항목을 볼 수 있어요.</li>';
      } else {
        tl.innerHTML = p.buckets.map(function (b) {
          return '<li class="bucket"><div class="bucket-head">' +
            '<p class="bucket-date">' + (b.from.getTime() === b.to.getTime() ? mdDate(b.from) : mdDate(b.from) + " – " + mdDate(b.to)) + "</p>" +
            "<h3>" + esc(b.label) + "</h3>" +
            '<p class="bucket-note">' + esc(b.note) + "</p></div>" +
            '<ol class="rows">' + b.rows.map(rowHtml).join("") + "</ol></li>";
        }).join("");
      }
    }
    planEl.setAttribute("data-scenario", scn.id);
    planEl.setAttribute("data-date", iso(state.date));
    restoreChecks();
    updateProgress();
  }

  // ------------------------------------------------------------- check state
  function storeKey() { return STORE_PREFIX + state.scenario + ":" + iso(state.date); }
  function loadChecks() {
    try { return JSON.parse(localStorage.getItem(storeKey()) || "[]"); } catch (e) { return []; }
  }
  function saveChecks(list) {
    try { localStorage.setItem(storeKey(), JSON.stringify(list)); } catch (e) { /* private mode */ }
  }
  function restoreChecks() {
    var saved = loadChecks();
    $all("[data-check]").forEach(function (cb) { cb.checked = saved.indexOf(cb.getAttribute("data-check")) !== -1; });
  }
  function updateProgress() {
    var boxes = $all("[data-check]");
    var done = boxes.filter(function (b) { return b.checked; }).length;
    var prog = $("[data-progress]");
    var bar = $("[data-progress-bar]");
    if (prog) prog.textContent = done + " / " + boxes.length;
    if (bar) bar.style.width = boxes.length ? Math.round((done / boxes.length) * 100) + "%" : "0%";
  }
  function onCheckChange(ev) {
    var cb = ev.target.closest("[data-check]");
    if (!cb) return;
    var saved = loadChecks();
    var id = cb.getAttribute("data-check");
    var idx = saved.indexOf(id);
    if (cb.checked && idx === -1) saved.push(id);
    if (!cb.checked && idx !== -1) saved.splice(idx, 1);
    saveChecks(saved);
    updateProgress();
  }

  // ------------------------------------------------------------------ exports
  function downloadBlob(blob, filename) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url; a.download = filename; document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 600);
  }
  function icsEscape(s) {
    return String(s || "").replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n");
  }
  function icsDate(d) { return d.getUTCFullYear() + pad(d.getUTCMonth() + 1) + pad(d.getUTCDate()); }
  function buildICS(p) {
    var scn = p.scn;
    var lines = [
      "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//D-day 결정표//GenRank.com data//KO", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
      "X-WR-CALNAME:" + icsEscape("D-day 결정표 · " + scn.nav + " (" + iso(state.date) + ")")
    ];
    var stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+Z$/, "Z");
    p.rows.forEach(function (r) {
      var d0 = icsDate(r.target), d1 = icsDate(addDays(r.target, 1));
      var it = r.item;
      var desc = [
        "AI 추천 1~3위 (GenRank.com " + DATA.meta.week_label + "): " + it.top3.map(function (t) { return (t.rank) + ". " + t.name + " (" + fmtScore(t.score) + ")"; }).join(", "),
        "판정: " + it.verdict_label + " — " + it.why,
        it.value_pick ? "알뜰 질문 1순위: " + it.value_pick.name : "",
        "할 일: " + it.action,
        "근거: " + new URL(root + "/items/" + it.id + "/", location.href).href,
        "출처: GenRank.com"
      ].filter(Boolean).join("\n");
      lines.push(
        "BEGIN:VEVENT",
        "UID:" + iso(state.date) + "-" + it.id + "@dday-decision",
        "DTSTAMP:" + stamp,
        "DTSTART;VALUE=DATE:" + d0,
        "DTEND;VALUE=DATE:" + d1,
        "SUMMARY:" + icsEscape(ddayText(r.offset) + " · " + it.name + " — 정하기"),
        "DESCRIPTION:" + icsEscape(desc),
        "TRANSP:TRANSPARENT",
        "END:VEVENT"
      );
    });
    lines.push("END:VCALENDAR");
    return lines.join("\r\n") + "\r\n";
  }
  function buildText(p) {
    var out = [];
    out.push("D-day 결정표 · " + p.scn.nav + " · " + fullDate(state.date) + " (" + variantLabel(p.scn) + ")");
    out.push("데이터: GenRank.com " + DATA.meta.week_label + " 한국어 지수 · 출처: GenRank.com");
    p.buckets.forEach(function (b) {
      out.push("");
      out.push("[" + b.label + " · " + mdDate(b.from) + " – " + mdDate(b.to) + "]");
      b.rows.forEach(function (r) {
        var it = r.item;
        out.push("□ " + mdDate(r.target) + " (" + ddayText(r.offset) + ") " + it.name + " — [" + it.verdict_short + "] " + it.top3.map(function (t) { return t.rank + ". " + t.name; }).join(" / ") + (it.value_pick ? " · 알뜰: " + it.value_pick.name : ""));
        out.push("   할 일: " + it.action);
      });
    });
    out.push("");
    out.push("판정 기준: 1위 연속 주수·상위 3 유지·언급한 AI 서비스 수·1·2위 점수 차. GenRank.com 점수가 아닌 이 서비스의 참고 의견입니다.");
    return out.join("\n");
  }
  function copyText(text, okMsg) {
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.left = "-999px";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); toast(okMsg); } catch (e) { toast("복사가 막혔어요. 직접 선택해 복사해 주세요."); }
      ta.remove();
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast(okMsg); }, fallback);
    } else fallback();
  }

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function fitText(ctx, text, maxW) {
    var s = String(text == null ? "" : text);
    if (ctx.measureText(s).width <= maxW) return s;
    while (s.length > 1 && ctx.measureText(s + "…").width > maxW) s = s.slice(0, -1);
    return s + "…";
  }
  function drawShare(p) {
    var W = 1080, H = 1350;
    var c = document.createElement("canvas"); c.width = W; c.height = H;
    var ctx = c.getContext("2d");
    var paper = "#f4efe5", ink = "#1c1b17", muted = "#6c675c", hair = "#d8d0c0", accent = "#c8452c";
    ctx.fillStyle = paper; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = hair; ctx.lineWidth = 2; ctx.strokeRect(36, 36, W - 72, H - 72);
    ctx.fillStyle = ink; ctx.textBaseline = "top";
    ctx.font = '700 26px "Noto Sans KR", sans-serif';
    ctx.fillText("D-DAY 결정표", 72, 64);
    ctx.font = '400 24px "Noto Sans KR", sans-serif'; ctx.fillStyle = muted;
    var wtxt = DATA.meta.week_label + " · 출처: GenRank.com";
    ctx.textAlign = "right"; ctx.fillText(wtxt, W - 72, 66); ctx.textAlign = "left";
    ctx.strokeStyle = ink; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(72, 108); ctx.lineTo(W - 72, 108); ctx.stroke();
    ctx.fillStyle = ink;
    ctx.font = '900 58px "Noto Serif KR", serif';
    ctx.fillText(fullDate(state.date), 72, 128);
    ctx.font = '500 28px "Noto Sans KR", sans-serif'; ctx.fillStyle = muted;
    ctx.fillText(p.scn.event_label + " · " + variantLabel(p.scn) + " · 항목 " + p.rows.length + "개", 72, 200);
    ctx.fillStyle = ink; ctx.font = '700 22px "Noto Sans KR", sans-serif';
    ctx.fillText("D-day", 72, 252); ctx.fillText("항목", 190, 252); ctx.fillText("AI 추천 1~3위 (GenRank.com)", 470, 252); ctx.textAlign = "right"; ctx.fillText("판정", W - 72, 252); ctx.textAlign = "left";
    ctx.strokeStyle = ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(72, 284); ctx.lineTo(W - 72, 284); ctx.stroke();
    var n = p.rows.length;
    var rowH = Math.min(86, Math.floor((H - 430) / Math.max(1, n)));
    var fontName = Math.min(27, Math.max(17, rowH - 34));
    p.rows.forEach(function (r, i) {
      var y = 296 + i * rowH;
      var it = r.item;
      ctx.fillStyle = ink; ctx.font = '500 ' + Math.max(17, fontName - 4) + 'px "IBM Plex Mono", monospace';
      ctx.fillText(ddayText(r.offset), 72, y + rowH / 2 - 12);
      ctx.font = '700 ' + fontName + 'px "Noto Serif KR", serif';
      ctx.fillText(fitText(ctx, it.name, 262), 190, y + rowH / 2 - fontName * 0.6);
      ctx.font = '400 ' + (fontName - 3) + 'px "Noto Sans KR", sans-serif';
      var names = it.top3.map(function (t) { return t.name; }).join(" · ");
      ctx.fillStyle = "#43413a";
      ctx.fillText(fitText(ctx, names, W - 72 - 470 - 86), 470, y + rowH / 2 - (fontName - 3) * 0.6);
      ctx.fillStyle = it.verdict_code === "wait" ? accent : ink;
      ctx.textAlign = "right"; ctx.font = '700 ' + (fontName - 2) + 'px "Noto Sans KR", sans-serif';
      ctx.fillText(it.verdict_short, W - 72, y + rowH / 2 - (fontName - 2) * 0.6); ctx.textAlign = "left";
      ctx.strokeStyle = hair; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(72, y + rowH - 0.5); ctx.lineTo(W - 72, y + rowH - 0.5); ctx.stroke();
    });
    ctx.strokeStyle = ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(72, H - 108); ctx.lineTo(W - 72, H - 108); ctx.stroke();
    ctx.fillStyle = muted; ctx.font = '400 20px "Noto Sans KR", sans-serif';
    ctx.fillText(fitText(ctx, "판정은 GenRank.com 공개 지수로 계산한 참고 의견 · konenne00-debug.github.io/konenne-toolkit/dday-decision", W - 144), 72, H - 84);
    c.toBlob(function (blob) {
      if (blob) { downloadBlob(blob, "dday-" + state.scenario + "-" + iso(state.date) + ".png"); toast("공유 이미지(PNG)를 내려받았어요"); }
    }, "image/png");
  }

  function onAction(ev) {
    var btn = ev.target.closest("[data-act]");
    if (!btn) return;
    var act = btn.getAttribute("data-act");
    var p = buildPlan();
    if (act === "ics") {
      downloadBlob(new Blob([buildICS(p)], { type: "text/calendar;charset=utf-8" }), "dday-" + state.scenario + "-" + iso(state.date) + ".ics");
      toast("캘린더 파일(.ics)을 내려받았어요 — 열어서 일정으로 가져오세요");
    } else if (act === "copy") {
      copyText(buildText(p), "체크리스트를 복사했어요");
    } else if (act === "link") {
      copyText(location.href, "공유 링크를 복사했어요");
    } else if (act === "print") {
      window.print();
    } else if (act === "share") {
      drawShare(p);
    }
  }

  // -------------------------------------------------------------- URL & form
  function syncURL(replace) {
    var params = new URLSearchParams(location.search);
    if (page === "home") params.set("s", state.scenario);
    params.set("d", iso(state.date));
    Object.keys(state.variants).forEach(function (k) { params.set(k, state.variants[k]); });
    var qs = params.toString();
    var url = location.pathname + (qs ? "?" + qs : "") + location.hash;
    if (replace) history.replaceState(null, "", url);
  }

  function setScenario(scnId, useDefaultDate) {
    var scn = scenarioById(scnId);
    if (!scn) return;
    state.scenario = scn.id;
    state.variants = {};
    scn.variants.forEach(function (v) { state.variants[v.key] = v.default; });
    if (useDefaultDate !== false) state.date = addDays(todayKST(), scn.default_offset_days);
    syncForm();
    render();
    syncURL(true);
  }

  function syncForm() {
    var scn = scenarioById(state.scenario);
    if (!scn) return;
    var dateInput = $("#event-date");
    if (dateInput) dateInput.value = iso(state.date);
    var lbl = $("[data-event-label]");
    if (lbl) lbl.textContent = scn.event_label;
    $all("[data-scn-btn]").forEach(function (b) {
      var on = b.getAttribute("data-scn-btn") === scn.id;
      b.classList.toggle("is-on", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    $all("[data-variant-group]").forEach(function (g) {
      var scnAttr = g.getAttribute("data-scn");
      if (scnAttr && scnAttr !== scn.id) { g.hidden = true; return; }
      g.hidden = false;
      var key = g.getAttribute("data-variant-group");
      $all('input[data-variant="' + key + '"]', g).forEach(function (inp) { inp.checked = (inp.value === state.variants[key]); });
    });
    var hint = $("[data-date-hint]");
    if (hint) {
      var days = diffDays(state.date, todayKST());
      hint.textContent = days >= 0 ? "오늘(" + fullDate(todayKST()) + ")부터 " + days + "일 남았어요." : "오늘(" + fullDate(todayKST()) + ") 기준으로 " + Math.abs(days) + "일 지난 날짜예요.";
    }
  }

  function showFormError(msg) {
    var el = $("#form-msg");
    if (!el) { toast(msg); return; }
    if (msg) { el.textContent = msg; el.hidden = false; } else { el.hidden = true; el.textContent = ""; }
  }

  function renderError(err) {
    var msg = '<div class="data-error data-fallback" role="alert"><b>결정표를 그리지 못했어요.</b><br>' +
      '잠시 후 다시 시도하거나 새로고침해 주세요. 정적 페이지에 들어 있는 기본 결정표는 그대로 볼 수 있고, ' +
      '원본 지수는 <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com 한국어 지수</a>에서 확인할 수 있어요. ' +
      '<button type="button" class="btn" onclick="location.reload()">새로고침</button></div>';
    $all("[data-plan]").forEach(function (el) { el.innerHTML = msg; });
    try { if (window.console && console.warn) console.warn("dday-decision render error", err); } catch (e) {}
  }

  function initCore() {
    // data missing (data.js failed to load / blocked) -> friendly fallback panel
    if (!DATA || !DATA.items || !DATA.scenarios || document.documentElement.getAttribute("data-data-error") === "1") {
      var fb = '<div class="data-error data-fallback" role="alert"><b>결정표 데이터를 불러오지 못했어요.</b><br>' +
        '같은 스냅샷을 정적 페이지에도 그대로 담아 두었으니, 새로고침하거나 잠시 뒤 다시 열어 주세요. ' +
        '계속 비어 있다면 원본 지수 <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com 한국어 지수</a>에서 확인할 수 있어요. ' +
        '<button type="button" class="btn" onclick="location.reload()">다시 불러오기</button></div>';
      $all("[data-plan]").forEach(function (el) { el.innerHTML = fb; });
      statusRegion.set("error", "결정표 데이터(data.js)를 불러오지 못했어요. 정적 HTML에 담긴 기본 결정표를 보여 주고 있으며, 새로고침하면 다시 시도합니다.");
      var form0 = $("#builder");
      if (form0) form0.addEventListener("submit", function (e) { e.preventDefault(); showFormError("데이터를 불러오지 못해 결정표를 만들 수 없어요. 새로고침해 주세요."); });
      return;
    }

    // stale edition notice: a newer Korean edition should already be out
    var staleEl = $("#stale-note");
    if (staleEl && DATA.meta && DATA.meta.next_edition) {
      var nextEd = parseISODate(DATA.meta.next_edition);
      if (nextEd && todayKST() >= nextEd) {
        staleEl.hidden = false;
        staleEl.textContent = "새 주차(" + DATA.meta.next_edition_label + " 시작) 에디션이 나온 뒤 아직 스냅샷이 갱신되지 않았어요. 이 화면은 " + DATA.meta.week_label + "(" + DATA.meta.fetched_at_kst + " 갱신) 기준입니다.";
      }
    }

    var scnIds = DATA.scenarios.map(function (s) { return s.id; });
    var form = $("#builder");
    if (!form) return; // static pages (item dictionary, criteria, 404) need no plan script

    // Read the URL first (state defaults are filled in without touching the URL yet).
    var params = new URLSearchParams(location.search);
    var startId = state.scenario;
    if (page === "home" && params.get("s") && scnIds.indexOf(params.get("s")) !== -1) startId = params.get("s");
    if (scnIds.indexOf(startId) === -1) startId = scnIds[0];
    var startScn = scenarioById(startId);
    state.scenario = startScn.id;
    state.variants = {};
    startScn.variants.forEach(function (v) { state.variants[v.key] = v.default; });
    state.date = addDays(todayKST(), startScn.default_offset_days);

    var badDate = null;
    var dParam = params.get("d");
    if (dParam) {
      var pd = parseISODate(dParam);
      if (pd) state.date = pd;
      else badDate = dParam;
    }
    startScn.variants.forEach(function (v) {
      var val = params.get(v.key);
      if (val && v.options.some(function (o) { return o.value === val; })) state.variants[v.key] = val;
    });

    syncForm();
    render();
    syncURL(true);
    if (badDate) showFormError("주소의 날짜(“" + badDate + "”)를 읽을 수 없어 오늘 기준 기본 날짜로 열었어요.");

    // events
    if (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var di = $("#event-date");
        var d = parseISODate(di ? di.value : "");
        if (!d) { showFormError("날짜를 골라 주세요. 예: 2027-01-12"); if (di) di.focus(); return; }
        showFormError("");
        state.date = d;
        syncForm();
        // show a busy state first; on a slow device this stays visible while the plan renders
        showFormError("결정표를 만드는 중…");
        var msgEl = $("#form-msg");
        if (msgEl) msgEl.classList.add("is-busy");
        setTimeout(function () {
          try {
            render(); syncURL(true);
            if (msgEl) msgEl.classList.remove("is-busy");
            showFormError("");
            var planEl = $("[data-plan]");
            if (planEl) planEl.scrollIntoView({ behavior: "smooth", block: "start" });
            toast("결정표를 만들었어요 — 항목 " + buildPlan().rows.length + "개");
          } catch (err) {
            if (msgEl) msgEl.classList.remove("is-busy");
            showFormError("결정표를 만들지 못했어요. 잠시 후 다시 시도하거나 새로고침해 주세요.");
            renderError(err);
          }
        }, 120);
      });
      form.addEventListener("change", function (e) {
        var t = e.target;
        if (t.matches("[data-variant]")) {
          state.variants[t.getAttribute("data-variant")] = t.value;
          showFormError("");
          syncForm(); render(); syncURL(true);
        } else if (t.id === "event-date") {
          var d = parseISODate(t.value);
          if (d) { state.date = d; showFormError(""); syncForm(); render(); syncURL(true); }
          else showFormError("날짜를 골라 주세요. 예: 2027-01-12");
        }
      });
      form.addEventListener("click", function (e) {
        var b = e.target.closest("[data-scn-btn]");
        if (!b) return;
        showFormError("");
        setScenario(b.getAttribute("data-scn-btn"), true);
        var planEl = $("[data-plan]");
        if (planEl) planEl.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }

    document.addEventListener("change", onCheckChange);
    document.addEventListener("click", onAction);
  }

  window.addEventListener("error", function (ev) {
    if (ev && ev.target && ev.target.tagName === "SCRIPT") {
      document.documentElement.setAttribute("data-data-error", "1");
    }
  }, true);

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
