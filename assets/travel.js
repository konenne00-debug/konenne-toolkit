/* 오사카 주유패스 본전 계산기 */
(function () {
  "use strict";

  var PASS = {
    "1": { jpy: 3500, klook: 28200, label: "1일권" },
    "2": { jpy: 5000, klook: 40300, label: "2일권" }
  };
  var RIDE_FARE = 200;
  var STORE_KEY = "kt.travel.v1";
  var CL_KEY = "kt.travel.checklist.v1";
  var DEFAULT_ON = ["우메다 스카이빌딩 공중정원", "오사카성 천수각", "츠텐카쿠 전망대", "돈보리 리버크루즈"];

  var $ = function (id) { return document.getElementById(id); };
  var boxes = Array.prototype.slice.call(document.querySelectorAll(".check-row input[type=checkbox]"));
  var passRadios = Array.prototype.slice.call(document.querySelectorAll('input[name="pass"]'));
  var ridesInput = $("rides");
  var useTransit = $("use-transit");
  var fxInput = $("fx");

  var nfKR = new Intl.NumberFormat("ko-KR");

  function yen(n) { return "¥" + nfKR.format(Math.round(n)); }
  function won(n) { return "₩" + nfKR.format(Math.round(n)); }
  function fx() {
    var v = parseFloat(fxInput.value);
    if (!isFinite(v) || v < 300) v = 810;
    return v;
  }
  function jpyToKrw(n) { return (n * fx()) / 100; }

  function state() {
    var pass = "1";
    passRadios.forEach(function (r) { if (r.checked) pass = r.value; });
    var rides = parseInt(ridesInput.value, 10);
    if (!isFinite(rides) || rides < 0) rides = 0;
    if (rides > 20) rides = 20;
    return {
      pass: pass,
      ids: boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.dataset.name; }),
      rides: rides,
      transit: useTransit.checked,
      fx: fx()
    };
  }

  function save() {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(state())); } catch (e) {}
  }
  function load() {
    var raw;
    try { raw = localStorage.getItem(STORE_KEY); } catch (e) { return; }
    if (!raw) {
      boxes.forEach(function (b) { b.checked = DEFAULT_ON.indexOf(b.dataset.name) > -1; });
      return;
    }
    try {
      var s = JSON.parse(raw);
      if (s.pass) passRadios.forEach(function (r) { r.checked = r.value === s.pass; });
      if (typeof s.rides === "number") ridesInput.value = s.rides;
      if (typeof s.transit === "boolean") useTransit.checked = s.transit;
      if (typeof s.fx === "number") fxInput.value = s.fx;
      if (Array.isArray(s.ids)) boxes.forEach(function (b) { b.checked = s.ids.indexOf(b.dataset.name) > -1; });
    } catch (e) {}
  }

  function render() {
    var s = state();
    var pass = PASS[s.pass];
    var attr = 0;
    boxes.forEach(function (b) { if (b.checked) attr += parseInt(b.dataset.price, 10); });
    var transitYen = s.transit ? s.rides * RIDE_FARE : 0;
    var total = attr + transitYen;
    var diff = total - pass.jpy;
    var pct = Math.round((total / pass.jpy) * 100);

    $("sum-jpy").textContent = yen(total);
    $("sum-krw").textContent = "약 " + won(jpyToKrw(total));
    $("row-attractions").textContent = yen(attr);
    $("row-rides-label").textContent = s.transit ? s.rides + "회" : "미포함";
    $("row-transit").textContent = yen(transitYen);
    $("row-pass-label").textContent = pass.label;
    $("row-pass").textContent = yen(pass.jpy);
    $("checked-count").textContent = s.ids.length + "곳 선택";

    var card = $("result");
    card.classList.remove("is-win", "is-lose", "is-even");

    if (total === 0) {
      card.classList.add("is-lose");
      $("diff-label").textContent = "아직 체크한 곳이 없습니다";
      $("diff-value").textContent = "−" + yen(pass.jpy);
      $("diff-note").textContent = "갈 곳을 체크하면 단품 합계와 차액이 바로 계산됩니다.";
    } else if (diff > 0) {
      card.classList.add("is-win");
      $("diff-label").textContent = "패스가 이만큼 남습니다";
      $("diff-value").textContent = "+" + yen(diff);
      $("diff-note").textContent = "약 " + won(jpyToKrw(diff)) + " 이득 · 단품 합계가 패스 가격의 " + pct + "%입니다.";
    } else if (diff < 0) {
      card.classList.add("is-lose");
      $("diff-label").textContent = "패스가 이만큼 손해입니다";
      $("diff-value").textContent = "−" + yen(-diff);
      $("diff-note").textContent = "본전까지 " + yen(-diff) + " (약 " + won(jpyToKrw(-diff)) + ") 남았습니다. 단품 요금이 더 큰 곳을 한두 곳 넣거나, 교통을 더 타는 날에 쓰세요.";
    } else {
      card.classList.add("is-even");
      $("diff-label").textContent = "딱 본전입니다";
      $("diff-value").textContent = "±¥0";
      $("diff-note").textContent = "어느 쪽을 사도 같습니다. 패스로 동선이 단순해지는 쪽을 고르세요.";
    }

    var meterPct = Math.max(0, Math.min(100, (total / pass.jpy) * 100));
    $("meter-fill").style.width = meterPct.toFixed(1) + "%";
    $("meter-pct").textContent = pct + "%";

    $("buy-official").textContent = yen(pass.jpy) + " ≈ " + won(jpyToKrw(pass.jpy));
    $("buy-klook").textContent = won(pass.klook);
    $("cta-klook").innerHTML = "클룩에서 " + pass.label + " 보기 <span style=\"font-size:11px;opacity:.7;\">제휴</span>";
  }

  /* 체크리스트 */
  var clBoxes = Array.prototype.slice.call(document.querySelectorAll(".cl-item input[type=checkbox]"));
  function renderChecklist() {
    var done = clBoxes.filter(function (b) { return b.checked; }).length;
    var total = clBoxes.length;
    var pct = total ? Math.round((done / total) * 100) : 0;
    var bar = $("cl-progress");
    bar.querySelector("i").style.width = pct + "%";
    bar.setAttribute("aria-valuenow", String(pct));
    $("cl-count").textContent = done + " / " + total;
  }
  function saveChecklist() {
    try {
      localStorage.setItem(CL_KEY, JSON.stringify(clBoxes.filter(function (b) { return b.checked; }).map(function (b) { return b.dataset.cl; })));
    } catch (e) {}
  }
  function loadChecklist() {
    var raw;
    try { raw = localStorage.getItem(CL_KEY); } catch (e) { return; }
    if (!raw) return;
    try {
      var list = JSON.parse(raw);
      if (Array.isArray(list)) clBoxes.forEach(function (b) { b.checked = list.indexOf(b.dataset.cl) > -1; });
    } catch (e) {}
  }

  /* 이벤트 */
  boxes.forEach(function (b) { b.addEventListener("change", function () { render(); save(); }); });
  passRadios.forEach(function (r) { r.addEventListener("change", function () { render(); save(); }); });
  ridesInput.addEventListener("input", function () { render(); save(); });
  ridesInput.addEventListener("blur", function () {
    if (ridesInput.value === "" || parseInt(ridesInput.value, 10) < 0) ridesInput.value = "0";
    render(); save();
  });
  useTransit.addEventListener("change", function () { render(); save(); });
  fxInput.addEventListener("input", render);
  fxInput.addEventListener("change", save);

  Array.prototype.forEach.call(document.querySelectorAll(".stepper button"), function (btn) {
    btn.addEventListener("click", function () {
      var step = parseInt(btn.dataset.step, 10);
      var v = parseInt(ridesInput.value, 10) || 0;
      v = Math.max(0, Math.min(20, v + step));
      ridesInput.value = String(v);
      render(); save();
    });
  });

  clBoxes.forEach(function (b) {
    b.addEventListener("change", function () { renderChecklist(); saveChecklist(); });
  });
  $("cl-reset").addEventListener("click", function () {
    clBoxes.forEach(function (b) { b.checked = false; });
    renderChecklist(); saveChecklist();
  });

  load();
  loadChecklist();
  render();
  renderChecklist();
})();
