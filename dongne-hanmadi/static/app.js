/* 동네 한 마디 — 동네 찾기·위치·복사·저장·공유 카드·캘린더.
   모든 상태는 이 브라우저 안에서만 다룬다 (서버 전송·쿠키·추적 없음). */
(function () {
  "use strict";

  var body = document.body;
  var root = body.getAttribute("data-root") || "./";
  var toastEl = document.getElementById("toast");
  var toastTimer = null;

  function toast(msg, ms) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.hidden = true; }, ms || 2600);
  }

  function setStatus(id, msg, ok) {
    var el = document.getElementById(id);
    if (!el) return;
    el.textContent = msg || "";
    el.classList.toggle("ok", !!ok);
  }

  /* ---------- storage helpers ---------- */
  var SAVE_KEY = "dongne.region";
  var PICK_KEY = "dongne.picks";
  var WEEK_KEY = "dongne.week";

  function readSaved() {
    try { return localStorage.getItem(SAVE_KEY) || ""; } catch (e) { return ""; }
  }
  function readPicks() {
    try { return JSON.parse(localStorage.getItem(PICK_KEY) || "[]"); } catch (e) { return []; }
  }
  function writePicks(arr) {
    try { localStorage.setItem(PICK_KEY, JSON.stringify(arr.slice(0, 60))); } catch (e) {}
  }

  /* ---------- region index ---------- */
  var regionIndex = null;
  var regionPromise = null;
  function loadIndex() {
    if (regionIndex) return Promise.resolve(regionIndex);
    if (!regionPromise) {
      regionPromise = fetch(root + "data/regions_index.json", { cache: "no-cache" })
        .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
        .then(function (d) { regionIndex = d; return d; })
        .catch(function () {
          // 폴백: datalist의 option에서 읽는다 (파일로 직접 열었을 때 등)
          var dl = document.getElementById("region-list");
          var arr = [];
          if (dl) {
            Array.prototype.forEach.call(dl.options, function (o) {
              arr.push({ s: "", n: o.textContent || o.value, w: o.value, a: [], y: null, x: null });
            });
          }
          regionIndex = arr;
          if (!arr.length) {
            setStatus("pick-status", "동네 목록을 불러오지 못했어요. 새로고침하거나 아래 칩으로 골라 주세요.");
          }
          return arr;
        });
    }
    return regionPromise;
  }

  function matchRegion(list, q) {
    var term = (q || "").replace(/\s+/g, " ").trim().toLowerCase();
    if (!term) return { exact: null, many: [] };
    var exact = [], partial = [];
    list.forEach(function (r) {
      var names = [r.w, r.n].concat(r.a || []).filter(Boolean).map(function (x) { return String(x).toLowerCase(); });
      var bare = String(r.n || "").replace(/(특별시|광역시|특별자치시|특별자치도|도|시|구)$/, "").toLowerCase();
      if (bare) names.push(bare);
      if (names.indexOf(term) !== -1) exact.push(r);
      else if (names.some(function (n) { return n.indexOf(term) !== -1 || term.indexOf(n) !== -1; })) partial.push(r);
    });
    return { exact: exact, many: partial };
  }

  function goRegion(r) {
    if (!r || !r.s) return false;
    window.location.href = root + "d/" + r.s + "/index.html";
    return true;
  }

  /* ---------- picker ---------- */
  var form = document.getElementById("pick-form");
  if (form) {
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var input = document.getElementById("region-input");
      var q = input ? input.value : "";
      setStatus("pick-status", "찾는 중…");
      loadIndex().then(function (list) {
        var m = matchRegion(list, q);
        if (m.exact.length === 1) {
          setStatus("pick-status", "“" + m.exact[0].w + "” — " + m.exact[0].n + " 페이지로 이동합니다.", true);
          goRegion(m.exact[0]);
          return;
        }
        if (m.exact.length > 1 || m.many.length) {
          var cands = (m.exact.length ? m.exact : m.many).slice(0, 6).map(function (r) { return r.w + "(" + r.n + ")"; });
          setStatus("pick-status", "여러 동네가 맞아요: " + cands.join(", ") + " — 동네 이름을 더 정확히 적어 주세요.");
          return;
        }
        // 0건: 빈 결과 안내
        var preview = list.slice(0, 8).map(function (r) { return r.w; }).join(", ");
        setStatus("pick-status", "‘" + q.trim() + "’ 동네는 이번 호에 없어요. 이번 호 측정 동네 25곳: " + preview + " 등. (서울 23개 구·해운대·분당)");
      });
    });
  }

  /* ---------- geolocation ---------- */
  var geoBtn = document.getElementById("geo-btn");
  function haversine(lat1, lng1, lat2, lng2) {
    var R = 6371, toRad = Math.PI / 180;
    var dLat = (lat2 - lat1) * toRad, dLng = (lng2 - lng1) * toRad;
    var a = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(lat1 * toRad) * Math.cos(lat2 * toRad) * Math.sin(dLng / 2) * Math.sin(dLng / 2);
    return 2 * R * Math.asin(Math.sqrt(a));
  }
  if (geoBtn) {
    geoBtn.addEventListener("click", function () {
      var target = document.getElementById("pick-status");
      if (!navigator.geolocation) {
        setStatus("pick-status", "이 브라우저에서는 위치를 쓸 수 없어요. 동네 이름을 직접 넣어 주세요.");
        return;
      }
      setStatus("pick-status", "위치를 확인하는 중…");
      var slow = setTimeout(function () {
        if (target && /확인하는 중/.test(target.textContent)) {
          setStatus("pick-status", "위치 확인이 늦어요. 직접 동네를 고르세요.");
        }
      }, 4000);
      navigator.geolocation.getCurrentPosition(function (pos) {
        clearTimeout(slow);
        loadIndex().then(function (list) {
          var best = null, bestD = Infinity;
          list.forEach(function (r) {
            if (r.y == null || r.x == null) return;
            var d = haversine(pos.coords.latitude, pos.coords.longitude, r.y, r.x);
            if (d < bestD) { bestD = d; best = r; }
          });
          if (!best) { setStatus("pick-status", "가까운 동네를 찾지 못했어요. 동네 이름을 직접 넣어 주세요."); return; }
          setStatus("pick-status", "가장 가까운 측정 동네는 ‘" + best.w + "’(" + best.n + ")입니다 — 이동합니다.", true);
          goRegion(best);
        });
      }, function (err) {
        clearTimeout(slow);
        var msg = "위치를 확인할 수 없어요. 동네 이름을 직접 넣어 주세요.";
        if (err && err.code === 1) msg = "위치 권한이 꺼져 있어요. 동네 이름을 직접 넣어 주세요.";
        if (err && err.code === 3) msg = "위치 확인이 늦어요. 직접 동네를 고르세요.";
        setStatus("pick-status", msg);
      }, { timeout: 8000, maximumAge: 300000 });
    });
  }

  /* ---------- saved region line on home ---------- */
  var savedLine = document.getElementById("saved-line");
  if (savedLine) {
    var saved = readSaved();
    if (saved) {
      loadIndex().then(function (list) {
        var hit = list.filter(function (r) { return r.s === saved; })[0];
        if (!hit) return;
        savedLine.hidden = false;
        savedLine.innerHTML = "";
        var a = document.createElement("a");
        a.href = root + "d/" + hit.s + "/index.html";
        a.textContent = hit.w + " 미용실 보기 →";
        savedLine.appendChild(document.createTextNode("저장한 내 동네: "));
        savedLine.appendChild(a);
        savedLine.appendChild(document.createTextNode(" (" + hit.n + ")"));
      });
    }
  }

  /* ---------- copy / share ---------- */
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      try {
        var ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand("copy");
        document.body.removeChild(ta);
        ok ? resolve() : reject(new Error("copy failed"));
      } catch (e) { reject(e); }
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll("[data-copy]"), function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.getAttribute("data-copy") || "";
      copyText(text).then(function () {
        toast("질문을 복사했어요: “" + text + "”");
        setStatus("page-status", "복사했어요. ChatGPT·네이버 AI·Gemini에 붙여 넣어 보세요.", true);
      }).catch(function () {
        toast("복사가 안 되면 길게 눌러 선택하세요.", 3500);
        setStatus("page-status", "복사가 안 돼요. 화면의 “" + text + "”를 길게 눌러 선택하세요.");
      });
    });
  });

  Array.prototype.forEach.call(document.querySelectorAll(".share-btn"), function (btn) {
    btn.addEventListener("click", function () {
      var data = { title: btn.getAttribute("data-share-title") || document.title, text: btn.getAttribute("data-share-text") || "", url: location.href };
      if (navigator.share) {
        navigator.share(data).then(function () { toast("공유했어요."); }).catch(function () { /* 취소 포함 */ });
      } else {
        copyText(location.href).then(function () { toast("링크를 복사했어요."); }).catch(function () { toast("주소창의 링크를 복사해 주세요."); });
      }
    });
  });

  /* ---------- save region / pick shop ---------- */
  Array.prototype.forEach.call(document.querySelectorAll("[data-save-region]"), function (btn) {
    btn.addEventListener("click", function () {
      var slug = btn.getAttribute("data-save-region");
      var name = btn.getAttribute("data-save-name");
      try { localStorage.setItem(SAVE_KEY, slug); localStorage.setItem("dongne.region.name", name || ""); } catch (e) {}
      toast("‘" + name + "’을(를) 내 동네로 저장했어요. 다음에 첫 화면에 뜹니다.");
      setStatus("page-status", "저장했어요. 이 브라우저에만 남습니다.", true);
      btn.textContent = "저장됨";
      btn.disabled = true;
    });
  });

  function syncPickButtons() {
    var picks = readPicks();
    Array.prototype.forEach.call(document.querySelectorAll(".pick-btn"), function (btn) {
      var on = picks.indexOf(btn.getAttribute("data-pick")) !== -1;
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      btn.textContent = on ? "찜됨" : "찜";
    });
  }
  Array.prototype.forEach.call(document.querySelectorAll(".pick-btn"), function (btn) {
    btn.addEventListener("click", function () {
      if (!btn.hasAttribute("data-pick")) return;
      var name = btn.getAttribute("data-pick");
      var picks = readPicks();
      var i = picks.indexOf(name);
      if (i === -1) { picks.push(name); toast("‘" + name + "’을(를) 찜했어요."); }
      else { picks.splice(i, 1); toast("찜을 풀었어요."); }
      writePicks(picks);
      syncPickButtons();
    });
  });
  syncPickButtons();

  /* ---------- share card PNG (1080×1350) ---------- */
  function wrapCanvas(ctx, text, maxW) {
    var lines = [], cur = "";
    for (var i = 0; i < text.length; i++) {
      var t = cur + text[i];
      if (ctx.measureText(t).width <= maxW || !cur) cur = t;
      else { lines.push(cur); cur = text[i]; }
    }
    if (cur) lines.push(cur);
    return lines;
  }

  function drawCard(data) {
    var W = 1080, H = 1350;
    var c = document.createElement("canvas");
    c.width = W; c.height = H;
    var x = c.getContext("2d");
    x.fillStyle = "#f3eee0"; x.fillRect(0, 0, W, H);
    x.strokeStyle = "#cfc6af"; x.lineWidth = 3; x.strokeRect(40, 40, W - 80, H - 80);
    x.fillStyle = "#1b1a16";
    x.font = "700 46px 'Noto Serif KR', 'Noto Serif CJK KR', serif";
    x.fillText("동네 한 마디", 78, 122);
    x.fillStyle = "#6e6859"; x.font = "500 26px 'Noto Sans KR', sans-serif";
    x.fillText(data.note || "", 78, 166);
    // seal
    x.strokeStyle = "#b33a26"; x.lineWidth = 4; x.strokeRect(W - 168, 84, 90, 90);
    x.fillStyle = "#b33a26"; x.font = "700 40px 'Noto Serif KR', serif"; x.fillText("52", W - 148, 146);
    // title
    x.fillStyle = "#1b1a16"; x.font = "900 72px 'Noto Serif KR', 'Noto Serif CJK KR', serif";
    var tl = wrapCanvas(x, data.title || "", W - 156);
    var ty = 278;
    tl.slice(0, 3).forEach(function (ln) { x.fillText(ln, 78, ty); ty += 88; });
    x.strokeStyle = "#b33a26"; x.lineWidth = 4; x.beginPath(); x.moveTo(78, ty - 28); x.lineTo(W - 78, ty - 28); x.stroke();
    // top list
    var y = ty + 52;
    (data.top || []).slice(0, 3).forEach(function (t, i) {
      x.fillStyle = "#b33a26"; x.font = "700 58px 'Noto Serif KR', 'Noto Serif CJK KR', serif";
      x.fillText(String(i + 1), 80, y);
      x.fillStyle = "#1b1a16"; x.font = "700 44px 'Noto Serif KR', 'Noto Serif CJK KR', serif";
      var lines = wrapCanvas(x, t.name || "", W - 78 - 170);
      x.fillText(lines[0] || "", 152, y);
      x.fillStyle = "#6e6859"; x.font = "400 27px 'Noto Sans KR', sans-serif";
      x.fillText((t.mentions || 0) + "번 이름이 오름 · 6곳 중 " + (t.models || 0) + "곳", 152, y + 40);
      y += 150;
    });
    x.fillStyle = "#4a463b"; x.font = "400 28px 'Noto Sans KR', sans-serif";
    x.fillText("출처: GenRank.com · 2026년 52주차 (2026-12-20 측정)", 78, H - 132);
    x.fillStyle = "#6e6859";
    var urlText = data.url || "";
    var urlSize = 25;
    x.font = "500 " + urlSize + "px 'IBM Plex Mono', monospace";
    while (urlSize > 13 && x.measureText(urlText).width > W - 156) { urlSize -= 1; x.font = "500 " + urlSize + "px 'IBM Plex Mono', monospace"; }
    x.fillText(urlText, 78, H - 88);
    return c;
  }

  Array.prototype.forEach.call(document.querySelectorAll(".card-btn"), function (btn) {
    btn.addEventListener("click", function () {
      var tpl = document.getElementById("card-data");
      if (!tpl) { toast("카드 데이터를 찾지 못했어요."); return; }
      try {
        var data = JSON.parse((tpl.content && tpl.content.textContent) || tpl.textContent || tpl.innerHTML);
        var canvas = drawCard(data);
        canvas.toBlob(function (blob) {
          if (!blob) { toast("카드를 만들지 못했어요."); return; }
          var a = document.createElement("a");
          a.href = URL.createObjectURL(blob);
          a.download = "dongne-card-" + (btn.getAttribute("data-card-region") || "card") + ".png";
          document.body.appendChild(a); a.click(); a.remove();
          setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
          toast("공유 카드(1080×1350 PNG)를 내려받았어요.");
        }, "image/png");
      } catch (e) {
        toast("카드를 만들지 못했어요. 브라우저를 바꿔 보세요.");
      }
    });
  });

  /* ---------- .ics — 다음 호 알림 ---------- */
  var icsBtn = document.getElementById("ics-btn");
  if (icsBtn) {
    icsBtn.addEventListener("click", function () {
      try {
        var d = (icsBtn.getAttribute("data-ics-date") || "").replace(/-/g, "");
        var title = icsBtn.getAttribute("data-ics-title") || "동네 한 마디 새 편 보기";
        var url = location.href;
        var lines = [
          "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//dongne-hanmadi//KO", "CALSCALE:GREGORIAN",
          "BEGIN:VEVENT",
          "UID:" + Date.now() + "@dongne-hanmadi",
          "DTSTAMP:" + d + "T000000Z",
          "DTSTART;TZID=Asia/Seoul:" + d + "T100000",
          "DTEND;TZID=Asia/Seoul:" + d + "T103000",
          "SUMMARY:" + title.replace(/[,;]/g, " "),
          "DESCRIPTION:GenRank.com 새 측정 주. 동네 한 마디에서 " + url.replace(/[,;]/g, " "),
          "URL:" + url,
          "BEGIN:VALARM", "TRIGGER:-PT30M", "ACTION:DISPLAY", "DESCRIPTION:동네 한 마디 새 편", "END:VALARM",
          "END:VEVENT", "END:VCALENDAR"
        ];
        var blob = new Blob([lines.join("\r\n")], { type: "text/calendar;charset=utf-8" });
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "dongne-next-edition.ics";
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
        toast("캘린더 파일(.ics)을 내려받았어요 — 다음 호 측정일 오전 10시에 알려 드려요.");
      } catch (e) {
        toast("캘린더 파일을 만들지 못했어요.");
      }
    });
  }

  /* ---------- 상태 시험 (?sim=datafail|slow|empty) ---------- */
  var sim = "";
  try { sim = new URLSearchParams(location.search).get("sim") || ""; } catch (e) {}
  if (sim === "datafail" && document.getElementById("pick-status")) {
    setStatus("pick-status", "동네 목록을 불러오지 못했어요. 새로고침하거나 아래 칩으로 골라 주세요.");
  } else if (sim === "empty" && document.getElementById("pick-form")) {
    var simInput = document.getElementById("region-input");
    if (simInput) { simInput.value = "없는동네"; form.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true })); }
  } else if (sim === "slow") {
    var simGeo = document.getElementById("geo-btn");
    if (simGeo) {
      simGeo.addEventListener("click", function (ev) {
        ev.stopImmediatePropagation();
        setStatus("pick-status", "위치를 확인하는 중…");
        setTimeout(function () { setStatus("pick-status", "위치 확인이 늦어요. 직접 동네를 고르세요."); }, 4000);
      }, true);
    }
  }

  /* ---------- 다음 새 측정까지 D-day ---------- */
  var cd = document.getElementById("countdown");
  if (cd) {
    var next = cd.getAttribute("data-next") || "";
    if (next) {
      var target = new Date(next + "T00:00:00+09:00");
      var now = new Date();
      var days = Math.ceil((target - now) / 86400000);
      cd.textContent = days > 0 ? "다음 새 측정(새 에디션) " + next + " · D-" + days : "새 측정일(" + next + ")이 지났어요 — 다음 갱신을 기다리는 중입니다.";
    }
  }

  /* ---------- 새 에디션 안내 ---------- */
  try {
    var curWeek = body.getAttribute("data-week-start") || "";
    var seen = localStorage.getItem(WEEK_KEY);
    if (curWeek) {
      if (seen && seen !== curWeek) toast("새 에디션(" + curWeek + " 측정)이 나왔어요.", 3600);
      localStorage.setItem(WEEK_KEY, curWeek);
    }
  } catch (e) {}
})();
