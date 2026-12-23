/* 유치원인 척 — 이름 확인 · 환불 계산기 · 복사/공유 · 이름 거르기.
   모든 처리는 이 브라우저 안에서만. 서버 전송·쿠키·저장 없음. */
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

  /* ---------- 이름 색인 ---------- */
  var nameIndex = null, namePromise = null;
  var SIM = "";
  try { SIM = new URLSearchParams(location.search).get("sim") || ""; } catch (e) {}
  function loadIndex() {
    if (nameIndex) return Promise.resolve(nameIndex);
    if (!namePromise) {
      if (SIM === "datafail" || SIM === "error") {
        setStatus("check-status", "이름 목록을 불러오지 못했어요. 새로고침하거나 이름을 직접 넣어 확인해 주세요.");
        namePromise = Promise.reject(new Error("sim " + SIM));
        namePromise.catch(function () {});
        return namePromise;
      }
      if (SIM === "slow") {
        namePromise = new Promise(function (resolve) {
          setTimeout(function () {
            fetch(root + "data/names_index.json", { cache: "no-cache" }).then(function (r) { return r.json(); })
              .then(function (d) { nameIndex = d; resolve(d); })
              .catch(function () { nameIndex = []; resolve([]); });
          }, 3200);
        });
        return namePromise;
      }
      namePromise = fetch(root + "data/names_index.json", { cache: "no-cache" })
        .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
        .then(function (d) { nameIndex = d; return d; })
        .catch(function () {
          var dl = document.getElementById("name-list");
          var arr = [];
          if (dl) Array.prototype.forEach.call(dl.options, function (o) { arr.push({ n: o.value, s: "", c: "", m: 0, q: [] }); });
          if (!arr.length) setStatus("check-status", "이름 목록을 불러오지 못했어요. 새로고침하거나 이름을 직접 넣어 확인해 주세요.");
          nameIndex = arr;
          return arr;
        });
    }
    return namePromise;
  }

  function norm(s) { return String(s || "").replace(/\s+/g, " ").trim().toLowerCase(); }

  function matchName(list, q) {
    var t = norm(q);
    if (!t) return { exact: null, partial: [] };
    var ex = null, par = [];
    for (var i = 0; i < list.length; i++) {
      var n = norm(list[i].n);
      if (n === t) { ex = list[i]; break; }
      if (n.indexOf(t) !== -1 || t.indexOf(n) !== -1) par.push(list[i]);
    }
    if (!ex && par.length) par.sort(function (a, b) { return (b.m || 0) - (a.m || 0); });
    return { exact: ex, partial: par };
  }

  /* 이름 문자열 규칙 — about/index.html#rule 과 같은 규칙 */
  function ruleClass(q) {
    var t = String(q || "");
    if (/국제학교|외국인학교|School|Academy/i.test(t)) return "intl";
    if (t.indexOf("놀이학교") !== -1) return "name_nori";
    if (t.indexOf("영어유치원") !== -1) return "name_engyuchi";
    if (t.indexOf("유치원") !== -1) return "yuchiwon_real";
    if (t.indexOf("학원") !== -1) return "hagwon";
    return "brand";
  }

  var VERDICT = {
    name_engyuchi: {
      stamp: "유치원이 아닙니다", ok: false,
      text: "이름에 ‘영어유치원’이 들어 있지만, 교육부는 “영어유치원은 잘못된 표현입니다. 유치원이 아닙니다! ‘학원’입니다”라고 밝힙니다. 유아교육법 제28조의2는 유치원이 아니면 ‘유치원’ 또는 이와 유사한 명칭을 쓰지 못하게 합니다."
    },
    name_nori: {
      stamp: "유치원이 아닙니다", ok: false,
      text: "이름에 ‘놀이학교’가 들어 있습니다. 교육부는 “○○영어유치원 또는 ○○놀이학교 등 유치원 또는 이와 유사한 명칭을 사용하는 것은 위법”이라고 밝혔습니다."
    },
    hagwon: {
      stamp: "학원입니다", ok: false,
      text: "이름에 ‘학원’이 들어 있습니다. 유치원(유아교육법)이 아니라 학원법 적용 대상입니다 — 교습비 상한·공개, 환불 기준(학원법 시행령 별표 4)."
    },
    intl: {
      stamp: "유치원이 아닙니다", ok: false,
      text: "국제학교·외국인학교 이름입니다. 유치원(유아교육법)이 아닙니다 — 입학 자격·학비·과정은 학교에 직접 확인하세요."
    },
    yuchiwon_real: {
      stamp: "유치원 이름 — 확인 필요", ok: null,
      text: "이름에 ‘유치원’이 들어 있습니다. 실제 유치원(유아교육법)인지 유치원알리미에서 검색해 확인하세요. 영어유치원 질문에서 나온 ‘○○유치원’ 이름이라면 학원으로 등록됐을 수 있습니다."
    },
    brand: {
      stamp: "확인 필요", ok: null,
      text: "이름만으로는 유치원인지 학원인지 알 수 없습니다. 유치원알리미에서 검색해 유치원으로 나오지 않으면 유치원이 아닙니다."
    }
  };

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function renderVerdict(inputName, found, cls) {
    var panel = document.getElementById("check-result");
    if (!panel) return;
    var v = VERDICT[cls] || VERDICT.brand;
    panel.hidden = false;
    panel.innerHTML = "";
    panel.classList.toggle("is-ok", v.ok === true);
    panel.classList.toggle("is-muted", v.ok === null);

    var top = el("div", "vp-top");
    top.appendChild(el("span", "stamp" + (v.ok === true ? " stamp-ok" : (v.ok === null ? " stamp-muted" : "")), v.stamp));
    top.appendChild(el("span", "vp-name", inputName));
    panel.appendChild(top);
    panel.appendChild(el("p", "vp-text", v.text));

    if (found) {
      var qs = found.q || [];
      var first = qs[0];
      var meta = "AI 6곳이 이 이름을 " + found.m + "번 불렀습니다";
      if (first) meta += " — “" + first.t + "”에서 " + first.m + "번 · 6곳 중 " + first.d + "곳";
      panel.appendChild(el("p", "vp-meta", meta));
    } else {
      panel.appendChild(el("p", "vp-meta", "AI가 댄 이름 목록에서는 찾지 못했어요. 이름 문자열 규칙으로 판정했습니다."));
    }

    var links = el("p", "vp-links");
    if (found && found.s) {
      var a1 = el("a", null, "이 이름 자세히 보기 →");
      a1.href = root + "n/" + encodeURIComponent(found.s) + "/index.html";
      links.appendChild(a1);
    }
    var l2 = el("a", null, "유치원알리미에서 검색");
    l2.href = "https://e-childschoolinfo.moe.go.kr/"; l2.target = "_blank"; l2.rel = "noopener";
    links.appendChild(l2);
    var l3 = el("a", null, "학원민원서비스");
    l3.href = "https://hakwon.sen.go.kr/"; l3.target = "_blank"; l3.rel = "noopener";
    links.appendChild(l3);
    var l4 = el("a", null, "환불 계산기");
    l4.href = root + "refund/index.html";
    links.appendChild(l4);
    var l5 = el("a", null, "교육부 안내");
    l5.href = "https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=340&boardSeq=93954&lev=0&m=020501&opType=N&page=81&s=moe"; l5.target = "_blank"; l5.rel = "noopener";
    links.appendChild(l5);
    panel.appendChild(links);
    void l2; void l3; void l4;
  }

  var checkForm = document.getElementById("check-form");
  if (checkForm) {
    checkForm.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var input = document.getElementById("name-input");
      var q = input ? input.value : "";
      if (!norm(q)) {
        setStatus("check-status", "이름을 넣어 주세요.");
        return;
      }
      setStatus("check-status", "찾는 중…");
      var slowTimer = setTimeout(function () {
        var st = document.getElementById("check-status");
        if (st && /찾는 중/.test(st.textContent)) setStatus("check-status", "생각보다 오래 걸리고 있어요 — 이름 목록을 불러오는 중입니다…");
      }, 1200);
      loadIndex().then(function (list) {
        clearTimeout(slowTimer);
        var m = matchName(list, q);
        var found = m.exact || (m.partial.length ? m.partial[0] : null);
        if (found) {
          var cls = found.c || ruleClass(found.n);
          renderVerdict(found.n, found, cls);
          setStatus("check-status", "AI가 댄 이름에서 찾았습니다.", true);
        } else {
          renderVerdict(q.trim(), null, ruleClass(q));
          setStatus("check-status", "AI가 댄 이름 " + list.length + "개에는 없지만, 이름 규칙으로 판정했습니다.");
        }
      }).catch(function () {
        clearTimeout(slowTimer);
        setStatus("check-status", "이름 목록을 불러오지 못했어요. 새로고침하거나 이름을 직접 넣어 확인해 주세요.");
        renderVerdict(q.trim(), null, ruleClass(q));
      });
    });
  }

  /* ---------- 상태 시험 (?sim=empty|datafail|slow|error) ---------- */
  if (SIM === "empty" && checkForm) {
    var simInput = document.getElementById("name-input");
    if (simInput) { simInput.value = "없는이름xyz"; checkForm.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true })); }
  } else if (SIM === "datafail" || SIM === "error") {
    setStatus("check-status", "이름 목록을 불러오지 못했어요. 새로고침하거나 이름을 직접 넣어 확인해 주세요.");
  } else if (SIM === "slow" && checkForm) {
    var simInput2 = document.getElementById("name-input");
    if (simInput2) { simInput2.value = "폴리어학원"; checkForm.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true })); }
  }

  /* ---------- 내 목록 (localStorage) ---------- */
  var LIST_KEY = "yuchi.mylist";
  function readList() {
    try { return JSON.parse(localStorage.getItem(LIST_KEY) || "[]"); } catch (e) { return []; }
  }
  function writeList(arr) {
    try { localStorage.setItem(LIST_KEY, JSON.stringify(arr.slice(0, 100))); } catch (e) {}
  }
  function hasInList(slug) {
    return readList().some(function (x) { return x.s === slug; });
  }

  var saveBtn = document.getElementById("save-name-btn");
  if (saveBtn) {
    var sName = saveBtn.getAttribute("data-save-name");
    var sSlug = saveBtn.getAttribute("data-save-slug");
    function syncSaveBtn() {
      var on = hasInList(sSlug);
      saveBtn.setAttribute("aria-pressed", on ? "true" : "false");
      saveBtn.textContent = on ? "내 목록에 담김" : "내 목록에 담기";
    }
    syncSaveBtn();
    saveBtn.addEventListener("click", function () {
      var arr = readList();
      var i = arr.findIndex(function (x) { return x.s === sSlug; });
      if (i === -1) { arr.push({ n: sName, s: sSlug }); toast("‘" + sName + "’을(를) 내 목록에 담았어요. 첫 화면에 남습니다."); setStatus("page-status", "담았어요. 이 브라우저에만 남고, 첫 화면 ‘내가 담은 이름’에서 다시 볼 수 있습니다.", true); }
      else { arr.splice(i, 1); toast("내 목록에서 뺐어요."); setStatus("page-status", "내 목록에서 뺐어요."); }
      writeList(arr);
      syncSaveBtn();
    });
  }

  var mlBody = document.getElementById("mylist-body");
  if (mlBody) {
    function renderList() {
      var arr = readList();
      mlBody.innerHTML = "";
      if (!arr.length) {
        var pr = el("p", "fine", "아직 담은 이름이 없어요 — 이름 페이지에서 [내 목록에 담기]를 누르면 여기에 쌓입니다.");
        mlBody.appendChild(pr);
        return;
      }
      var cnt = el("p", "fine", "이 브라우저에 담긴 이름 " + arr.length + "개 · 이 브라우저에만 남습니다.");
      mlBody.appendChild(cnt);
      var ul = el("ul", "name-grid");
      arr.forEach(function (x) {
        var li = el("li");
        var a = el("a");
        a.href = root + "n/" + encodeURIComponent(x.s) + "/index.html";
        a.appendChild(el("span", "nm", x.n));
        a.appendChild(el("span", "mt", "다시 보기 →"));
        li.appendChild(a); ul.appendChild(li);
      });
      mlBody.appendChild(ul);
      var clearBtn = el("button", "btn ghost", "내 목록 비우기");
      clearBtn.type = "button";
      clearBtn.addEventListener("click", function () { writeList([]); renderList(); toast("내 목록을 비웠어요."); });
      mlBody.appendChild(el("p")).appendChild(clearBtn);
    }
    renderList();
  }

  /* ---------- .ics — 다음 새 측정 알림 ---------- */
  Array.prototype.forEach.call(document.querySelectorAll("#ics-btn, #ics-home"), function (btn) {
    btn.addEventListener("click", function () {
      try {
        var d = (btn.getAttribute("data-ics-date") || "").replace(/-/g, "");
        var title = btn.getAttribute("data-ics-title") || "유치원인 척 새 편 보기";
        var lines = [
          "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//yuchiwon-cheok//KO", "CALSCALE:GREGORIAN",
          "BEGIN:VEVENT",
          "UID:" + Date.now() + "@yuchiwon-cheok",
          "DTSTAMP:" + d + "T000000Z",
          "DTSTART;TZID=Asia/Seoul:" + d + "T100000",
          "DTEND;TZID=Asia/Seoul:" + d + "T103000",
          "SUMMARY:" + title.replace(/[,;]/g, " "),
          "DESCRIPTION:GenRank.com 새 측정 주 — 유치원인 척에서 다시 보기 " + location.origin + root,
          "URL:" + location.href,
          "BEGIN:VALARM", "TRIGGER:-PT30M", "ACTION:DISPLAY", "DESCRIPTION:유치원인 척 새 편", "END:VALARM",
          "END:VEVENT", "END:VCALENDAR"
        ];
        var blob = new Blob([lines.join("\r\n")], { type: "text/calendar;charset=utf-8" });
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "yuchiwon-next-edition.ics";
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
        toast("캘린더 파일(.ics)을 내려받았어요 — 다음 새 측정일에 알려 드려요.");
      } catch (e) {
        toast("캘린더 파일을 만들지 못했어요.");
      }
    });
  });

  /* ---------- 환불 계산기 ---------- */
  function factor(pct) {
    if (pct <= 0) return { f: 1, label: "교습 시작 전 — 전액" };
    if (pct < 100 / 3) return { f: 2 / 3, label: "총 교습시간의 1/3 경과 전 — 2/3" };
    if (pct < 50) return { f: 1 / 2, label: "총 교습시간의 1/3 경과 후 ~ 1/2 경과 전 — 1/2" };
    return { f: 0, label: "총 교습시간의 1/2 경과 후 — 없음" };
  }
  function won(n) { return Math.round(n).toLocaleString("ko-KR") + "원"; }

  var refundForm = document.getElementById("refund-form");
  function calcRefund() {
    if (!refundForm) return;
    var modeEl = refundForm.querySelector('input[name="mode"]:checked');
    var mode = modeEl ? modeEl.value : "month";
    var amountEl = document.getElementById("rr-amount");
    var detailEl = document.getElementById("rr-detail");
    var statusEl = "refund-status";
    var rows = document.querySelectorAll(".field-row");
    Array.prototype.forEach.call(rows, function (r) { r.hidden = r.getAttribute("data-mode") !== mode; });

    if (mode === "month") {
      var paid = Number(document.getElementById("paid").value);
      var ratio = Number(document.getElementById("ratio").value);
      if (!(paid > 0) || !(ratio >= 0 && ratio <= 100)) {
        setStatus(statusEl, "납부한 교습비와 지난 비율(0~100%)을 숫자로 넣어 주세요.");
        amountEl.textContent = "—";
        detailEl.textContent = "값을 확인해 주세요.";
        return;
      }
      var f = factor(ratio);
      var out = paid * f.f;
      setStatus(statusEl, "", true);
      amountEl.textContent = won(out);
      detailEl.textContent = "납부한 교습비 " + won(paid) + " × " + f.label + " (" + Math.round(ratio) + "% 경과 → 반환율 " + Math.round(f.f * 100) + "%). 반환사유 발생일부터 5일 이내 반환(학원법 시행령 제18조제3항).";
    } else {
      var monthly = Number(document.getElementById("monthly").value);
      var months = Number(document.getElementById("months").value);
      var done = Number(document.getElementById("done").value);
      var ratio2 = Number(document.getElementById("ratio2").value);
      if (!(monthly > 0) || !(months >= 2) || !(done >= 0 && done < months) || !(ratio2 >= 0 && ratio2 <= 100)) {
        setStatus(statusEl, "월 교습비·전체 개월·지난 개월·이번 달 비율을 다시 넣어 주세요(지난 개월은 전체보다 작아야 합니다).");
        amountEl.textContent = "—";
        detailEl.textContent = "값을 확인해 주세요.";
        return;
      }
      var f2 = factor(ratio2);
      var thisMonth = monthly * f2.f;
      var rest = months - done - 1;
      var total = thisMonth + rest * monthly;
      setStatus(statusEl, "", true);
      amountEl.textContent = won(total);
      detailEl.textContent = "이번 달 반환 대상 " + won(thisMonth) + "(" + f2.label + ") + 남은 " + rest + "개월 × " + won(monthly) + " = " + won(total) + ". 미리 낸 나머지 달은 전액 반환.";
    }
  }
  if (refundForm) {
    refundForm.addEventListener("submit", function (ev) { ev.preventDefault(); calcRefund(); });
    Array.prototype.forEach.call(refundForm.querySelectorAll('input[name="mode"]'), function (r) {
      r.addEventListener("change", calcRefund);
    });
    var resetBtn = document.getElementById("refund-reset");
    if (resetBtn) resetBtn.addEventListener("click", function () {
      document.getElementById("paid").value = 6000000;
      document.getElementById("ratio").value = 25;
      document.getElementById("monthly").value = 900000;
      document.getElementById("months").value = 6;
      document.getElementById("done").value = 2;
      document.getElementById("ratio2").value = 40;
      calcRefund();
    });
    calcRefund();
  }

  /* ---------- 이름 거르기 (/names/) ---------- */
  var filter = document.getElementById("name-filter");
  if (filter) {
    filter.addEventListener("input", function () {
      var q = norm(filter.value);
      var shown = 0;
      Array.prototype.forEach.call(document.querySelectorAll(".name-class"), function (sec) {
        var vis = 0;
        Array.prototype.forEach.call(sec.querySelectorAll("li[data-name]"), function (li) {
          var hit = !q || norm(li.getAttribute("data-name")).indexOf(q) !== -1;
          li.hidden = !hit;
          if (hit) vis++;
        });
        sec.hidden = vis === 0;
        shown += vis;
      });
      var cnt = document.getElementById("filter-count");
      if (cnt) cnt.textContent = shown.toLocaleString("ko-KR") + "곳";
    });
  }

  /* ---------- 복사 / 공유 ---------- */
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(text);
    return new Promise(function (resolve, reject) {
      try {
        var ta = document.createElement("textarea");
        ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
        document.body.appendChild(ta); ta.select();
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
        toast("복사했어요: “" + text + "”");
        setStatus("page-status", "복사했어요. 유치원알리미·학원민원서비스에서 이 이름을 검색해 보세요.", true);
      }).catch(function () {
        toast("복사가 안 되면 길게 눌러 선택하세요.", 3500);
        setStatus("page-status", "복사가 안 돼요. 화면의 이름을 길게 눌러 선택하세요.");
      });
    });
  });
  Array.prototype.forEach.call(document.querySelectorAll(".share-btn"), function (btn) {
    btn.addEventListener("click", function () {
      var data = { title: btn.getAttribute("data-share-title") || document.title, text: btn.getAttribute("data-share-text") || "", url: location.href };
      if (navigator.share) {
        navigator.share(data).then(function () { toast("공유했어요."); }).catch(function () {});
      } else {
        copyText(location.href).then(function () { toast("링크를 복사했어요."); }).catch(function () { toast("주소창의 링크를 복사해 주세요."); });
      }
    });
  });
})();
