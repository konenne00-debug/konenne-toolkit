/* 프리랜서·부업 실수령액 계산기 */
(function () {
  "use strict";

  var STORE_KEY = "kt.freelance.v1";
  var WITHHOLD = 0.033;
  var VAT = 0.1;
  var ROUND_UNIT = 10000;

  var $ = function (id) { return document.getElementById(id); };
  var nf = new Intl.NumberFormat("ko-KR");
  function won(n) { return "₩" + nf.format(Math.round(n)); }
  function num(n) { return nf.format(Math.round(n)); }
  function numOf(el, fallback) {
    var v = parseFloat(el.value);
    return isFinite(v) && v >= 0 ? v : fallback;
  }
  /* 금액 입력은 천 단위 쉼표로 보여 주고, 값은 숫자만 읽습니다 */
  function money(el, fallback) {
    var d = (el.value || "").replace(/[^\d]/g, "");
    if (!d) return fallback || 0;
    var v = parseInt(d, 10);
    return isFinite(v) ? v : (fallback || 0);
  }
  function formatMoney(el) {
    var d = (el.value || "").replace(/[^\d]/g, "").replace(/^0+(?=\d)/, "");
    el.value = d ? nf.format(parseInt(d, 10)) : "";
  }

  /* 크몽 판매 수수료: 서비스 이용료 구간 누진 + 결제망 3.3%, 합계에 부가세 10% */
  function kmongServiceFee(g) {
    var s = 0;
    s += Math.min(g, 700000) * 0.164;
    if (g > 700000) s += Math.min(g - 700000, 1300000) * 0.094;
    if (g > 2000000) s += (g - 2000000) * 0.044;
    return s;
  }
  function platformFee(g, platform, customRate) {
    if (platform === "none") return 0;
    if (platform === "custom") return g * (customRate / 100);
    var service = kmongServiceFee(g);
    return (service + g * 0.033) * (1 + VAT);
  }

  function settings() {
    var platform = $("platform").value;
    return {
      gross: money($("gross"), 0),
      platform: platform,
      customRate: numOf($("custom-rate"), 10),
      withholding: $("withholding").checked,
      vatIn: $("vat-in").checked
    };
  }

  function compute(gross, s) {
    var fee = platformFee(gross, s.platform, s.customRate);
    var after = Math.max(0, gross - fee);
    var tax = s.withholding ? after * WITHHOLD : 0;
    var net = Math.max(0, after - tax);
    return { gross: gross, fee: fee, tax: tax, net: net };
  }

  /* 목표 실수령 → 필요 견적가 (net(g)가 증가함수이므로 이분 탐색) */
  function solveGross(target, s) {
    if (target <= 0) return 0;
    var lo = 0, hi = Math.max(10000000, target * 3);
    while (compute(hi, s).net < target && hi < 2e9) hi *= 2;
    for (var i = 0; i < 80; i++) {
      var mid = (lo + hi) / 2;
      if (compute(mid, s).net >= target) hi = mid; else lo = mid;
      if (hi - lo < 0.5) break;
    }
    return Math.ceil(hi);
  }

  function renderA() {
    var s = settings();
    var r = compute(s.gross, s);
    var g = r.gross;

    $("net").textContent = won(r.net);
    $("a-gross").textContent = won(g);
    $("a-fee").textContent = "−" + won(r.fee);
    $("a-fee-label").textContent = s.platform === "kmong" ? "크몽 판매 수수료" : (s.platform === "custom" ? "플랫폼 수수료" : "플랫폼 수수료 (없음)");
    $("a-tax").textContent = s.withholding ? "−" + won(r.tax) : "미적용";
    $("a-net").textContent = won(r.net);

    var vatRow = $("a-vat");
    var vatLabel = $("a-vat-label");
    if (s.vatIn && g > 0) {
      vatRow.hidden = false; vatLabel.hidden = false;
      vatRow.textContent = won(g / (1 + VAT));
    } else {
      vatRow.hidden = true; vatLabel.hidden = true;
    }

    var feePct = g > 0 ? (r.fee / g) * 100 : 0;
    var taxPct = g > 0 ? (r.tax / g) * 100 : 0;
    var netPct = g > 0 ? (r.net / g) * 100 : 0;
    $("st-fee").style.width = feePct + "%";
    $("st-tax").style.width = taxPct + "%";
    $("st-net").style.width = netPct + "%";
    $("stack-legend").textContent = "수수료 " + feePct.toFixed(1) + "% · 세금 " + taxPct.toFixed(1) + "% · 실수령 " + netPct.toFixed(1) + "%";

    if (g > 0) {
      $("eff-note").textContent = "실효 공제율 " + (100 - netPct).toFixed(2) + "% · 판매 금액의 " + netPct.toFixed(1) + "%가 남습니다" + (s.vatIn ? " (부가세는 신고 시 별도 납부)" : "");
      $("net-note").textContent = s.withholding ? "플랫폼 수수료와 원천징수를 뺀 금액" : "플랫폼 수수료를 뺀 금액 (원천징수 미적용)";
    } else {
      $("eff-note").textContent = "판매 금액을 입력하면 공제율이 계산됩니다.";
      $("net-note").textContent = "공제 후 실수령액";
    }
  }

  function renderB() {
    var s = settings();
    var target = money($("target"), 0);
    var q = solveGross(target, s);
    var rounded = Math.ceil(q / ROUND_UNIT) * ROUND_UNIT;
    var netAtRounded = compute(rounded, s).net;

    $("quote-min").textContent = won(q);
    $("quote-min-note").textContent = "목표 " + won(target) + "을 남기는 최소 견적가";
    $("quote-round").textContent = won(rounded);
    $("quote-round-net").textContent = won(netAtRounded);
    $("quote-vat").textContent = won(rounded / (1 + VAT));
    var pname = $("platform").selectedOptions[0].textContent.replace(/\s*\(.*\)$/, "");
    $("quote-note").textContent = pname + " 기준 · 원천징수 " + (s.withholding ? "적용" : "미적용") +
      " · 부가세 별도 표기는 공급가액 기준입니다.";
  }

  function renderC() {
    var v = money($("vat-input"), 0);
    var dir = $("vat-dir").value;
    var supply = dir === "incl" ? v / (1 + VAT) : v;
    var tax = supply * VAT;
    $("v-supply").textContent = won(supply);
    $("v-tax").textContent = won(tax);
    $("v-total").textContent = won(supply + tax);
  }

  function renderAll() { renderA(); renderB(); renderC(); }

  function save() {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(settings())); } catch (e) {}
  }
  function load() {
    var raw;
    try { raw = localStorage.getItem(STORE_KEY); } catch (e) { return; }
    if (!raw) return;
    try {
      var s = JSON.parse(raw);
      if (typeof s.gross === "number") $("gross").value = nf.format(s.gross);
      if (s.platform) { $("platform").value = s.platform; }
      if (typeof s.customRate === "number") $("custom-rate").value = s.customRate;
      if (typeof s.withholding === "boolean") $("withholding").checked = s.withholding;
      if (typeof s.vatIn === "boolean") $("vat-in").checked = s.vatIn;
    } catch (e) {}
  }

  function syncCustom() {
    $("custom-wrap").hidden = $("platform").value !== "custom";
  }

  function markChips(group, value) {
    Array.prototype.forEach.call($(group).querySelectorAll(".chip"), function (c) {
      c.classList.toggle("is-on", parseFloat(c.dataset.v) === value);
    });
  }

  ["gross", "vat-input"].forEach(function (id) {
    $(id).addEventListener("input", function () {
      formatMoney($(id));
      if (id === "gross") { renderA(); renderB(); save(); } else { renderC(); }
    });
  });
  $("custom-rate").addEventListener("input", function () { renderA(); renderB(); save(); });
  $("target").addEventListener("input", function () { formatMoney($("target")); renderB(); });
  $("platform").addEventListener("change", function () {
    syncCustom();
    renderAll(); save();
  });
  $("withholding").addEventListener("change", function () { renderAll(); save(); });
  $("vat-in").addEventListener("change", function () { renderA(); save(); });
  $("vat-dir").addEventListener("change", renderC);

  Array.prototype.forEach.call($("gross-chips").querySelectorAll(".chip"), function (c) {
    c.addEventListener("click", function () {
      $("gross").value = nf.format(parseFloat(c.dataset.v));
      markChips("gross-chips", parseFloat(c.dataset.v));
      renderA(); renderB(); save();
    });
  });
  Array.prototype.forEach.call($("target-chips").querySelectorAll(".chip"), function (c) {
    c.addEventListener("click", function () {
      $("target").value = nf.format(parseFloat(c.dataset.v));
      markChips("target-chips", parseFloat(c.dataset.v));
      renderB();
    });
  });

  load();
  syncCustom();
  markChips("gross-chips", money($("gross"), 0));
  markChips("target-chips", money($("target"), 0));
  renderAll();
})();
