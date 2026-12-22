# 🏆 GenRank 개발 트랙 출품작 — 동네 한 마디 (v7.1 · 2026-12-23)

**한 줄:** AI 6곳에 “미용실 추천해 줘”라고만 물으면 동네가 필요한 11개 업종 128개 질문에서 **76번** “어느 지역?”이라고 되묻습니다. **동네 이름 한 마디**를 붙이면 6곳 모두 그 동네 미용실을 부릅니다 — 그 한 줄, 전화하기 전 30초, 6곳이 실제로 이름을 댄 가게를 25개 동네별로 보여 주는 도구입니다.

- **쓰는 사람과 순간:** 토요일 오전 10시, **청량리(동대문구)에 사는 직장인**이 미용실에 전화를 걸기 전 30초 — “AI에게 뭐라고 물어야 우리 동네 가게를 알려 주지?”
- **배포 주소(로그인 없음):** https://konenne00-debug.github.io/konenne-toolkit/dongne-hanmadi/
- **작품 폴더:** [`dongne-hanmadi/`](./dongne-hanmadi/) — 상세 문서 [dongne-hanmadi/README.md](./dongne-hanmadi/README.md)
- **데이터:** 출처: GenRank.com 한국어 지수 **2026년 52주차** (2026-12-20 측정 · 방법론 v7.2 · 실행 `completed`) · 사용 API **6개 경로 · 43회 호출** (`GET /runs` · `/models` · `/regions` · `/categories` · `/categories/{key}/questions` · `/questions/results`) · 전국 질문 266개(24개 업종) + 동네 미용실 질문 25개(서울 23개 구 · 해운대 · 분당)

## 실행 방법 (3줄 — 빌드·서버·API 키 없이 바로 열림)

```bash
cd dongne-hanmadi && python3 -m http.server 8080          # 1) 로컬 실행 → http://localhost:8080/  (배포본: https://konenne00-debug.github.io/konenne-toolkit/dongne-hanmadi/)
GENRANK_API_KEY="발급받은_키" python3 dongne-hanmadi/scripts/fetch_genrank.py --fresh && python3 dongne-hanmadi/scripts/compute.py   # 2) API v2 6개 경로 43회 → data/fetched.json → data/snapshot.json·regional.json
python3 dongne-hanmadi/scripts/build_site.py && python3 dongne-hanmadi/scripts/check_site.py   # 3) 정적 320쪽 + OG 320장 + sitemap 재생성 · 내부 링크 7,925개·meta·키 노출 점검
```
- 요구 사항: Python 3.12+, `jinja2`, `pillow` — `pip install -r dongne-hanmadi/requirements.txt`.
- API 키는 환경변수 `GENRANK_API_KEY`로만 읽고 저장소·화면·스냅샷·로그 어디에도 쓰지 않습니다 (`scripts/fetch_genrank.py` `api_get()` 88–90행, `scripts/check_site.py`가 키 패턴 0건 매 빌드 검사).
- **주간 자동 갱신:** [`dongne-hanmadi/scripts/update-dongne.yml`](./dongne-hanmadi/scripts/update-dongne.yml) 템플릿(저장소의 GitHub App에 workflows 권한이 없어 루트 `.github/workflows/`에는 두지 않았습니다 — 루트에 복사하면 월요일 07:00 KST·Secrets `GENRANK_API_KEY`로 자동 실행) + `dongne-hanmadi/scripts/refresh_week.sh`(cron 등록용).
- **상태 시험:** `/?sim=datafail`(동네 목록 실패) · `/?sim=slow`(위치 4초 지연) · `/?sim=empty`(0건 검색) — 아래 안내 문구가 그대로 뜹니다.

## 빈 결과·오류·느린 응답 처리 코드 — `dongne-hanmadi/static/app.js`

```js
// 동네 검색 0건 (빈 결과) — 108행: "‘…’ 동네는 이번 호에 없어요. 이번 호 측정 동네 25곳: … (서울 23개 구·해운대·분당)"
// 동네 목록 로드 실패 — loadIndex(): "동네 목록을 불러오지 못했어요. 새로고침하거나 아래 칩으로 골라 주세요." (datalist 폴백)
// 위치 확인이 늦을 때 — 4초 뒤 slow, 권한 거부(코드 1)·시간 초과(코드 3)는 각각 다른 문구 (122–153행)
setStatus("pick-status", "위치를 확인하는 중…");
var slow = setTimeout(function () { setStatus("pick-status", "위치 확인이 늦어요. 직접 동네를 고르세요."); }, 4000);
// 복사 실패 — 205행: "복사가 안 되면 길게 눌러 선택하세요." / 새 에디션 토스트 / 404.html — "그 동네는 이번 호에 없어요" + 25개 동네 링크
```
그 밖에 **API 오류(빌드 때)**: `fetch_genrank.py`는 `429/503`이면 `Retry-After`만큼 기다려 최대 5회 다시 보내고, 그래도 실패하면 빌드를 멈추고 **이전 호 스냅샷·페이지를 그대로 둡니다**(화면엔 지난 호 측정 주가 남음). `?sim=`로 위 상태를 바로 볼 수 있고, JS 없이도 모든 내용이 정적 HTML에 들어 있습니다.

![데스크톱 홈 — 동네 한 마디](./dongne-hanmadi/screenshots/desktop-home.png)

| 동네를 말하기 전 → 후 | 동네 페이지 — “청량리 미용실 추천해 줘” · 전화하기 전 30초 | 모바일 홈 (390px) |
|---|---|---|
| ![전/후](./dongne-hanmadi/screenshots/desktop-beforeafter.png) | ![동네](./dongne-hanmadi/screenshots/desktop-region.png) | ![모바일 홈](./dongne-hanmadi/screenshots/mobile-home.png) |

| 모바일 — 동네 페이지 (390px) | 공유 카드 PNG (1080×1350) | 업종 페이지 — 미용실 |
|---|---|---|
| ![모바일 동네](./dongne-hanmadi/screenshots/mobile-region.png) | ![카드](./dongne-hanmadi/screenshots/card-sample.png) | ![업종](./dongne-hanmadi/screenshots/desktop-category.png) |

스크린샷은 배포본과 같은 정적 빌드를 1280×900(PC)·390×844(모바일)에서 캡처해 `dongne-hanmadi/screenshots/`에 넣은 파일입니다. 360·390·1280px 모두 가로 넘침 0(`scrollWidth == clientWidth`), Playwright `scripts/qa_playwright.py` 통과(콘솔 오류 0).

## 이번 주 발견 5건 (모두 빌드 때 GenRank.com API 원본 응답에서 계산 — `dongne-hanmadi/scripts/compute.py`)

| # | 발견 | 숫자 |
|---|---|---|
| 01 | 되묻는 AI는 두 곳 — GPT-6 Luna · 네이버 AI탭 | 동네가 필요한 11개 업종·질문 128개, 응답 **649개 중 76번** 되묻기(39 + 37). 동네와 상관없는 13개 업종 138개 질문에서는 **2번** |
| 02 | 동네를 말하면 6곳이 답한다 | 25개 동네 미용실 질문 × 6곳 = **150/150개 응답**이 가게 이름을 댐 · 동네 평균 **57.7곳**(24~87곳) |
| 03 | 25개 동네 ‘가장 많이 불린 미용실’이 **25곳 모두 다르다** | 준오헤어는 8개 동네 1위지만 모두 다른 지점, 나머지 17개 동네는 다른 가게 |
| 04 | 서울 23개 구 중 10개 구는 행정구 이름을 쓰지 않는다 | 동대문구→청량리 · 동작구→사당 · 강북구→수유 · 금천구→가산 · 관악구→신림 · 광진구→건대 · 중구→을지로 · 서대문구→신촌 · 성동구→성수 · 양천구→목동 |
| 05 | 동네 없는 미용실 질문의 1위는 ‘준오헤어’ | 전국 미용실 질문 10개에서 이름이 오른 횟수 합 **43번** — 동네를 붙이면 브랜드가 아니라 지점 단위로 갈림 |

**동네 미용실 AI 답변 150개에서 무엇을 말했나(`KW_TERMS`):** 영업시간 **27** · 전화 **13** · 주차 38 · 가격 85 · 예약 119 · 할인 49 · 후기 74 · 리뷰 68 · **환불 0 · 취소 0** → 동네 페이지 **‘전화하기 전 30초’**에서 “AI 답만 믿지 말고 전화로 묻기”로 이어집니다.

- **페이지 320쪽:** `/` 첫 화면(내 동네 한 마디 → 전/후 → 발견 5건 → 동네 이름 사전 → 업종별 되묻기 대장) · `/d/` + 25개 동네(질문 한 줄·복사·저장·공유 카드 PNG·.ics·**전화하기 전 30초**·6곳이 꼽은 미용실 12곳·AI 6곳 응답) · `/c/` + 24개 업종 · `/q/` + 266개 질문 · `/about/` 계산법·화면 규격·상태 시험. sitemap 320 · 페이지별 title/meta/og:image·twitter 320 · OG 320장 · 내부 링크 7,925개 모두 존재(`check_site.py`: OK).
- **GenRank.com 연결(첫 HTML):** 홈 HTML에 GenRank.com 질문·카테고리·브랜드 페이지 링크 **40개**(질문 `genrank_q` 26 · 업종 `genrank_c` 11 · 브랜드 `genrank_e` 3), 동네 페이지마다 질문 1 + 가게 12 + 업종 1. 모든 숫자 옆에 측정 주 `2026-12-20(52주차)`.
- **계산법·한계:** 되묻기 규칙(`_is_askback()`)과 ‘가장 많이 불린 곳’ 집계는 `/about/`에 공개. 이 값은 GenRank.com 공식 점수·순위가 아닙니다. 동네별 페이지는 이번 호에 미용실 25개 동네만 엽니다.

---

> 아래는 이전 회차(2026-12-22) **D-day 결정표 v6** 기록입니다. `dday-decision/` 폴더와 배포는 그대로 유지됩니다.

# 🏆 GenRank 개발 트랙 출품작 — D-day 결정표 · AI 편향·역전 감시기 (v6)

**한 줄:** 이사·입주 날짜나 강아지를 데려오는 날을 넣으면 그날까지 정해야 할 항목마다 **GenRank.com 한국어 지수(AI 6곳 추천 1~3위)와 ‘지금 정해도 되는지’ 판정(확정·비교·보류)** 을 **D-day 일정표**로 채워 주고, **결정표 바로 아래에는 원본 응답에서 찾은 이번 주 뉴스형 발견 5건과 「AI 믿고 사도 될까? 3초 역전·분열 진단기」** 가 이어지는 **결정 시점 판정기 + AI 편향·역전 감시기**입니다.

- **배포 주소(로그인 없음):** https://konenne00-debug.github.io/konenne-toolkit/dday-decision/
- **작품 폴더:** [`dday-decision/`](./dday-decision/) — 상세 문서 [dday-decision/README.md](./dday-decision/README.md) · 시연 영상 https://youtu.be/7c0PvTaczeo
- **데이터:** 출처: GenRank.com 한국어 지수 **2026년 52주차** (2026-12-20 측정 · 방법론 v7.2) · 실행 상태 `completed`(2026-12-20 01:32 KST) · 스냅샷 갱신 2026-12-22 13:51 KST · 사용 API 9개 엔드포인트 · 180회 호출
- **여는 순간:** **이사 3주 전 일요일 밤**, 입주 청소·인터넷 설치처럼 예약이 먼저 마감되는 항목 앞에서 “지금 1위를 골라도 되는지” 확인할 때 / 강아지를 데려오기로 한 **금요일 저녁**, 첫 사료·배변패드부터 살 때.

## 실행 방법 (3줄 — 빌드·서버·API 키 없이 바로 열림)

```bash
cd dday-decision && python3 -m http.server 8080          # 1) 로컬 실행 → http://localhost:8080/  (배포본: https://konenne00-debug.github.io/konenne-toolkit/dday-decision/)
GENRANK_API_KEY="발급받은_키" python3 dday-decision/scripts/fetch_genrank.py --fresh   # 2) GenRank.com API v2 9개 엔드포인트 → dday-decision/data/snapshot.json (2.05초 간격·429/503 재시도 4회)
python3 dday-decision/scripts/build_site.py --out dday-decision && python3 dday-decision/scripts/check_site.py --out dday-decision  # 3) 정적 31쪽+뉴스 발견+진단 데이터 재생성·점검
```
- 요구 사항: Python 3.12+, `jinja2`, `pillow`(OG 이미지, 없어도 빌드됨) — `pip install -r dday-decision/requirements.txt`.
- API 키는 환경변수 `GENRANK_API_KEY`로만 읽고 저장소·화면·스냅샷 어디에도 쓰지 않습니다(`check_site.py`가 키 패턴 0건 매 빌드 검사).
- 주간 자동 갱신: `dday-decision/.github/workflows/update-dday-genrank.yml` (매주 월요일 07:00 KST, Secrets `GENRANK_API_KEY`).

## 빈 결과·오류·느린 응답 처리 코드 — `dday-decision/static/app.js`의 `statusRegion`

진단기 전용 상태 영역 `#diag-status`(`role="status" aria-live="polite"`) 하나에 **빈 결과(empty)·오류(error)·계산 중(busy→0.9초 뒤 slow)·복수 후보(info)** 를 모두 씁니다. 실제 코드(요지):

```js
var statusRegion = (function () {
  var el = null, slowTimer = null;
  function node() { return el || (el = $("[data-status-region]")); }
  function set(kind, msg) { var n = node(); if (!n) return; n.setAttribute("data-kind", kind || ""); n.textContent = msg || ""; n.hidden = !msg; }
  function begin(msg) { clearTimeout(slowTimer); set("busy", msg || "진단 결과를 계산하는 중…");
    slowTimer = setTimeout(function () { var n = node(); if (n && n.getAttribute("data-kind") === "busy") set("slow", "생각보다 오래 걸리고 있어요. 화면이 멈춘 것은 아니니 조금만 기다려 주세요."); }, 900); }
  function end() { clearTimeout(slowTimer); set("", ""); }
  return { set: set, begin: begin, end: end, node: node };
})();
// 검색 0건(빈 결과):  if (total === 0) { statusRegion.set("empty", "검색 결과 0건 — ‘" + query + "’에 해당하는 브랜드·카테고리가 없어요…"); return; }
// 느린 응답:          statusRegion.begin("진단 결과를 계산하는 중…");  setTimeout(run, 120);   // 0.9초 안에 안 끝나면 slow
// 오류:              catch (err) { statusRegion.set("error", "진단을 그리지 못했어요. 새로고침하거나 다른 이름으로 다시 검색해 주세요."); }
// 데이터 없음:        if (!diagReady()) statusRegion.set("error", "진단 데이터(data.js)를 불러오지 못했어요…");
```
그 밖에 결정표 폼의 날짜 오류·빈 결과는 `#form-msg(role="alert")`, `data.js` 실패는 폴백 패널([다시 불러오기]), 새 주차 미반영은 상단 노란 띠, API 429/503은 `fetch_genrank.py`의 `Retry-After` 최대 4회 재시도(실패 시 빌드 중단)가 각각 처리합니다.

![데스크톱 홈 — 첫 화면 D-day 빌더와 결정표](./dday-decision/screenshots/desktop-home.png)

| 데스크톱 — 뉴스 발견 5건 | 데스크톱 — 3초 진단기 | 모바일 홈 (390px) |
|---|---|---|
| ![데스크톱 발견](./dday-decision/screenshots/desktop-findings.png) | ![데스크톱 진단기](./dday-decision/screenshots/desktop-diag.png) | ![모바일 홈](./dday-decision/screenshots/mobile-home.png) |

| 모바일 — 뉴스 발견 (390px) | 모바일 — 3초 진단기 (390px) | 모바일 — 품목 근거 (390px) |
|---|---|---|
| ![모바일 발견](./dday-decision/screenshots/mobile-findings.png) | ![모바일 진단기](./dday-decision/screenshots/mobile-diag.png) | ![모바일 품목](./dday-decision/screenshots/mobile-item.png) |

- 스크린샷은 배포본과 같은 정적 빌드를 **1440×900(PC)·390×844(모바일)** 으로 캡처해 저장소에 넣은 파일입니다: `dday-decision/screenshots/{desktop-home,desktop-findings,desktop-diag,desktop-item,desktop-criteria,mobile-home,mobile-findings,mobile-diag,mobile-item}.png`. 모바일 390px에서 가로 넘침 0(`scrollWidth == clientWidth`).

---

## v6 구성 — 첫 화면은 D-day 결정표(즉시 입력) → 결정표 바로 아래 뉴스 발견 5건 → 3초 진단기

홈은 **① 히어로(왼쪽 설명 + 오른쪽 ‘내 날짜로 만들기’ 폼) → ② 이번 주 데이터 띠·API 배지 → ③ 기본 D-day 결정표(15항목, 정적 HTML) → ④ 「이번 주 AI 추천에서 실제로 벌어진 5가지」 → ⑤ 3초 역전·분열 진단기 → ⑥ 보조 지표(26개 카테고리 평균) → ⑦ 오류 안내 → ⑧ 사용법·링크** 순서입니다. 첫 화면에서 날짜를 넣고 [결정표 만들기]를 누르면 그 자리에서 판정·신호 칩이 붙은 결정표가 나옵니다(v4에서 사용자와 문제 8.3·핵심 기능 9.2를 받은 구조 그대로). 그 아래에 v5에서 데이터의 새 쓰임 6.5(새 사실 2.5/5)를 받은 뉴스 발견 카드가 이어집니다.

## 결정표 아래 — 「이번 주 AI 추천에서 실제로 벌어진 5가지」 (Fact-verified News Findings)

평균 합의율 같은 요약 수치를 내리지 않고, **2026년 52주차 원본 응답에서 찾은 이름·숫자가 박힌 사건**을 첫 화면에 헤드라인으로 박았습니다. 모든 계산은 `dday-decision/scripts/compute.py`의 `compute_findings()`가 빌드 때마다 원본 응답에서 새로 셉니다(하드코딩 없음 — 다음 주 에디션은 같은 규칙으로 새 사건을 고름).

| # | 사건 | 헤드라인 (실제 수치) | 원본 응답 필드 |
|---|---|---|---|
| 01 | **완전 분열 0/6** | `AI 6곳 중 0곳이 '필립스 휴'를 1위로 꼽았다` — 조명 공식 1위(76.7점)인데 6개 AI 모두 다른 브랜드를 더 많이 불렀고, 4주 언급 합계 17회로 이케아(21)·아르테미데(19)·루이스폴센(18)보다 적다. 누가 누구를 꼽았는지 6행 대립 표(이케아 2곳·루이스폴센 2곳·마켓비 1곳·루메나 무드등 SPACE S 1곳)를 함께 보여 준다. | `rankings.rankings[]`, `matrix.rows[].cells[].mentions`, `matrix.rows[].total.mentions` |
| 02 | **4주 역전 +9계단** | `'닥터바이 아이즈 5.0' 4주 만에 11위 → 2위 (+9계단) — 1위와 0.96점 차, AI 합의는 2/6` — 반려동물 건강 및 영양제에서 11.22 11위 → 12.20 2위. 1위 포티플로라(46.1)와 45.2점으로 0.96점 차이고 1위를 최다 언급한 AI는 2곳뿐. | `history.points[].rank`, `rankings.rankings[].score`, `matrix` |
| 03 | **이번 주 1위 교체 3건** | `이번 주 1위 교체 3건 — LG전자·코웨이·자연퐁 스팀워시가 자리를 빼앗았다` — 공기청정기(삼성→LG전자, 18.0% 차), 정수기(코웨이 아이콘 정수기 3→코웨이 — 1·2위가 같은 회사 제품, AI 합의 1/6), 세제(커클랜드→자연퐁 스팀워시, 6.6% 차). | `rankings.previous_rank`, `history` |
| 04 | **출처 쏠림 61%** | `'인터넷 및 IPTV' 추천 근거의 61%가 딱 3개 사이트에서 나왔다` — 인용 44건 중 27건이 ajd.co.kr(10)·blog.naver.com(9)·netpick.co.kr(8)에 집중. 26개 카테고리 평균 39%의 1.6배, 출처 유형 ‘기타’ 54.5%. | `citations.domains[].responses`, `citations.types[].responses` |
| 05 | **초박빙 0.3%** | `'산책용품 및 반려견 의류' 1·2위 차 0.3% — '바잇미' 28.2 vs '그립 트렉스' 28.1, AI 합의 2/6` — 0.08점 차, 10주간 1위 교체 2회, 3위 BOOCCE 4주 만에 +8계단. | `rankings.rankings[].score`, `history`, `matrix` |

한 줄 더: 최근 10주 동안 1위 자리가 가장 많이 뒤집힌 카테고리는 **매트리스·소형 주방가전(각 6회)**. 계산법 전문은 `/criteria/#findings`.

## 이어서 — 「AI 믿고 사도 될까? 3초 역전·분열 진단기」

홈 두 번째 블록. 브랜드·카테고리 이름(카테고리 26개 + 브랜드 208개, `<datalist>` 자동완성)을 넣거나 ‘내 D-day 날짜’를 고르면 한 카드에 세 단계가 나옵니다.

1. **① 지금 1위, AI 분열·편향 상태인가** — `matrix`(최근 4주)에서 6개 AI가 각각 가장 많이 언급한 브랜드를 뽑아 공식 1위와 같은 수 `agree/6`을 세고, 6개 AI의 선택을 6행으로 나열(일치=먹색, 이견=감색). 0곳 ‘완전 분열’ · 3곳 이하 ‘이견 경고’ · 6곳 ‘만장일치’. `citations` 상위 3개 도메인 비중·출처 유형(편향 체크)도 함께. 브랜드 검색 시 그 브랜드를 최다 언급한 AI 수와 AI별 언급 횟수 6개.
2. **② 최근 10주, 1위 자리는 몇 번 뒤집혔나** — `history`의 주별 1위 교체 횟수(`leader_changes`)·현재 1위 연속 주수(`streak`)·주별 1위 기록을 칩으로. 브랜드 검색 시 그 브랜드의 최근 6주 순위 추이도.
3. **③ 직접 비교·확인** — GenRank.com 카테고리(`/ko-kr/c/{key}`)·브랜드(`/ko-kr/e/{slug}`)·질문(`/ko-kr/q/{slug}`) 직링크 + 공개 검색 버튼(네이버 `‘1위 vs 2위 카테고리 비교’`, 다나와 `‘1위’ 가격`, Google 비교 후기) + 검색어 복사.
- **내 D-day 날짜로 진단**: 이사·입주 16항목 / 강아지 첫 주 10항목 중 ‘이견 경고’·‘흔들림’·‘보류’ 항목 수와 가장 위험한 항목 5개를 세고, 그 날짜로 D-day 결정표를 여는 링크를 만듭니다.
- 데이터: `assets/data.js`의 `window.DDAY.diag`(모델 6 · 카테고리 26 · 브랜드 208) — 전부 `data/snapshot.json`에서 빌드 때 생성.

## 레이아웃·반응형 규칙 표 (1440px 데스크톱 / 390px 모바일)

| 영역 | 1440px 데스크톱 | 390px 모바일 | CSS 규칙 (`dday-decision/static/style.css`) |
|---|---|---|---|
| 전체 폭 | `.wrap` 최대 `1120px`, 좌우 패딩 `24px` (콘텐츠 1072px) | 좌우 패딩 `18px` (콘텐츠 354px) | `.wrap{max-width:1120px;padding:0 24px}` / `@media (max-width:680px){.wrap{padding:0 18px}}` |
| 헤더 | 로고·메뉴 6개·측정 주 한 줄, `min-height:62px`, sticky | 로고 줄 + 메뉴 가로 스크롤 한 줄(2줄), 측정 주 숨김 | `@media (max-width:980px){.head-meta{display:none}}`, `@media (max-width:680px){.head-in{flex-wrap:wrap}.nav{order:3;flex-basis:100%;overflow-x:auto}}` |
| 첫 화면(마스트헤드) | `.mh-grid` 2단 `minmax(0,1.3fr) / minmax(300px,.7fr)`, H1 `clamp(2.1rem,4.1vw,3.35rem)` → 2줄 | 1단, H1 `2rem` (3줄), CTA 버튼 2+1줄 | `@media (max-width:980px){.mh-grid{grid-template-columns:1fr}}`, `@media (max-width:680px){.mh-copy h1{font-size:2rem}}` |
| 뉴스 발견 카드 | 1열 리스트, 카드 안 `.nc-body` 2단(`1fr / 152px` 지표 상자), 헤드라인 `clamp(1.45rem,2.9vw,2.15rem)`(01번은 `clamp(1.8rem,3.8vw,2.9rem)`) | 1단, 지표 상자는 가로 배지(`0/6 · 6개 AI 합의`), 헤드라인 `1.35rem`(01번 `1.55rem`) | `.nc-body{grid-template-columns:minmax(0,1fr) 152px}`, `@media (max-width:980px){.nc-body{grid-template-columns:1fr}.nc-metric{display:flex}}`, `@media (max-width:680px){.nc-headline{font-size:1.35rem}}` |
| 발견 표·추이 칩 | 표 최대 `720px`, 4~5열, 추이 칩 6개 한 줄 | 표는 `.table-scroll{overflow-x:auto}` 가로 스크롤, 글자 `12px`, 추이 칩 `flex:1 1 33%` 3개씩 2줄 | `.table-scroll{overflow-x:auto}`, `@media (max-width:680px){.news-table{font-size:12px}.nc-trail li{flex:1 1 33%}}` |
| 3초 진단기 | 탭 2개(`width:fit-content`), 입력+버튼 한 줄, 결과 카드 `.dc-steps` 3단(`repeat(3,minmax(0,1fr))`, 간격 22px) | 탭 2개 50/50, 입력·셀렉트·버튼 `flex:1 1 100%`, 결과 3단 → 1단 세로 스택, 버튼 100% 폭 | `.dc-steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}`, `@media (max-width:980px){.dc-steps{grid-template-columns:1fr}}`, `@media (max-width:680px){.diag-row .btn,.diag-input{flex:1 1 100%}.dc-actions .btn{flex:1 1 100%}}` |
| D-day 결정표 | 폼·바로가기 2단(`1fr / 1fr`), 타임라인 행 `.row` `70px + 1fr + 사이드` | 1단, `.row` 세로 1열(날짜 → 본문 → 판정), `.opts` 2열 유지 | `@media (max-width:980px){.row{grid-template-columns:70px minmax(0,1fr)}.row-side{grid-column:2}}`, `@media (max-width:680px){.row{grid-template-columns:1fr}.row-side{grid-column:1}}` |
| 인쇄 | — | — | `@media print{...}` 헤더·폼·버튼·신호 숨기고 결정표만 출력 |

미디어쿼리 3개(`max-width:980px` → 2단을 1단으로, `max-width:680px` → 390px 모바일 세부, `print`)만으로 동작하며, 390px에서 `document.documentElement.scrollWidth - clientWidth == 0`을 QA로 확인했습니다(홈·진단 결과·품목 페이지).

## 오류·빈 결과·느린 응답 처리 (`statusRegion`)

`dday-decision/static/app.js`에 진단기 전용 상태 영역 **`statusRegion`**을 두고, 모든 비정상 경로를 `#diag-status`(`role="status" aria-live="polite"`)에 씁니다.

| 상황 | 코드 경로 | 화면 문구 |
|---|---|---|
| 검색어 없음 / 공백 | `statusRegion.set("empty", …)` | “브랜드나 카테고리 이름을 입력해 주세요. 예: 조명, 필립스 휴, 닥터바이” |
| 검색 결과 0건 | `diagRunSearch()` → `statusRegion.set("empty", …)` | “검색 결과 0건 — ‘…’에 해당하는 브랜드·카테고리가 없어요. 담은 대상은 카테고리 26개와 … 예: 조명, 필립스 휴, 인터넷” |
| 후보 여러 개 | `statusRegion.set("info", …)` + 후보 버튼 | “검색 결과 4건 — 아래에서 하나를 골라 주세요.” |
| 계산 중·느린 응답 | `statusRegion.begin()` → 900ms 뒤 자동 `set("slow", …)` | “진단 결과를 계산하는 중…” → “생각보다 오래 걸리고 있어요. 화면이 멈춘 것은 아니니 조금만 기다려 주세요.” |
| 데이터 없음(`data.js`/`DDAY.diag` 없음) | `initDiag()` → `statusRegion.set("error", …)` | “진단 데이터(data.js)를 불러오지 못했어요. 정적 HTML의 기본 진단 카드는 그대로 볼 수 있고, 새로고침하면 다시 시도합니다.” |
| 렌더 중 예외 | `try/catch` → `statusRegion.set("error", …)` | “진단을 그리지 못했어요. 새로고침하거나 다른 이름으로 다시 검색해 주세요.” |
| 결정표 폼 오류 | `#form-msg`(role=alert) | 날짜 없음·잘못된 날짜·빈 결과·렌더 오류·data.js 폴백 패널 |
| API 429/503(빌드 때) | `fetch_genrank.py` `Retry-After` 최대 4회 재시도, 실패 시 빌드 중단 | 낡은 스냅샷을 새 것처럼 내보내지 않음 |

## 실행 방법

```bash
# 1) 정적으로 바로 열기 (빌드·서버·API 키 불필요)
cd dday-decision && python3 -m http.server 8080      # → http://localhost:8080/
#    배포본: https://konenne00-debug.github.io/konenne-toolkit/dday-decision/

# 2) 데이터 새로 받기 — 실제 GenRank.com API v2 호출 코드 (키는 환경변수로만, 저장소·화면에 0건)
pip install -r dday-decision/requirements.txt
GENRANK_API_KEY="발급받은_키" python3 dday-decision/scripts/fetch_genrank.py --fresh   # → dday-decision/data/snapshot.json
python3 dday-decision/scripts/build_site.py --out dday-decision --today 2026-12-22   # 정적 31쪽 + 뉴스 발견 + 진단 데이터 다시 생성
python3 dday-decision/scripts/check_site.py --out dday-decision                        # 키 패턴 0건·메타·og·sitemap 점검

# 3) 주간 자동 갱신: dday-decision/.github/workflows/update-dday-genrank.yml — 매주 월요일 07:00 KST
#    (저장소 루트 .github/workflows/ 로 두면 활성화 · Secrets: GENRANK_API_KEY)
```

## 사용한 GenRank.com API v2 경로 (빌드 타임 GET · language=ko · Bearer $GENRANK_API_KEY)

| 엔드포인트 | 호출 | 어디에 썼나 |
|---|---|---|
| `GET /runs` | 1 | 최신 **완료된** 한국어 에디션 주차·실행 상태(`completed`)·완료 시각 확인 |
| `GET /models` | 1 | 패널 6개 AI 서비스·가중치 (진단기 6개 AI 행) |
| `GET /categories` | 1 | 카테고리 이름·질문/브랜드 수 |
| `GET /categories/{key}/rankings` | 26 | 공식 카테고리 순위·점수·지난주 순위 (뉴스 01·03·05, 결정표 1~3위) |
| `GET /categories/{key}/history` | 26 | 주별 순위 기록 → 1위 연속 주수, 10주 변동성, **뉴스 02(11위→2위)·03(1위 교체)·05(2회 교체)**, 진단 ② |
| `GET /categories/{key}/matrix` | 26 | 6개 AI 4주 언급 횟수 → **뉴스 01(0/6 완전 분열)·02(합의 2/6)**, 진단 ① |
| `GET /categories/{key}/citations` | 26 | 인용 도메인·출처 유형 → **뉴스 04(61% 쏠림)**, 진단 ① 편향 체크 |
| `GET /categories/{key}/questions` | 26 | 카테고리 질문 목록 |
| `GET /questions/{slug}/results` | 47 | 이번 주 AI별 실제 답변·최근 4주 언급·인용 URL |

- **호출 코드:** `dday-decision/scripts/fetch_genrank.py` + `genrank_client.py` (2.05초 간격, 429/503 `Retry-After` 재시도 4회, 디스크 캐시, 호출 수 기록). API 키는 환경변수로만 읽고 코드·화면·스냅샷 어디에도 없습니다.
- **스냅샷:** `dday-decision/data/snapshot.json` — `meta`에 실행 주차(`week_code` 2026-52)·`run_status`·완료/갱신 시각·**엔드포인트 ledger(9개, 호출 수)** 기록.
- **화면 연결:** 뉴스 카드·진단 카드·모든 항목 행과 근거 26쪽에 측정 주(2026년 52주차)와 그 데이터가 나온 GenRank.com 카테고리·브랜드·질문·에디션 직링크.

## 이 서비스만 아는 세 가지 신호 (+ 뉴스 발견)

1. **6개 AI 합의율·이견 경고** — `matrix`에서 6개 AI가 각각 가장 많이 언급한 브랜드가 공식 1위와 같은지 세어 합의율 계산. 3곳 이하면 ‘이견 경고’. (52주차: 평균 47% · 1개 만장일치 · 18개 경고 · 가장 갈린 곳 ‘조명’ 0/6)
2. **최근 10주 변동성·급상승/하락** — `history`의 1위 교체 횟수·3위권 새 진입·4주 순위 변화. (52주차: 1위 교체 0회 3/26 · 이번 주 1위 교체 3개 · 최대 급상승 ‘닥터바이 아이즈 5.0’ 11위→2위)
3. **출처 집중도** — `citations`의 1위·상위 3개 도메인 인용 비중. (52주차: 상위 3개 평균 39% · 최다 ‘인터넷 및 IPTV’ 61%)

## 검색 노출·판정 기준

- 31쪽 개별 `title`·`meta description`·`canonical`·페이지별 `og:image`(1200×630)·JSON-LD·`sitemap.xml`·`robots.txt`. 첫 HTML에 뉴스 발견 5건·진단 카드·결정표·표·차트 포함(SSG).
- 판정 기준·신호 계산법·**뉴스 발견 계산법(`#findings`)**·**진단기 규칙(`#diag-method`)**·API 표: https://konenne00-debug.github.io/konenne-toolkit/dday-decision/criteria/

# 코넨네 툴킷 (Konenne Toolkit) — 니치 웹툴·정보 사이트 1호

여행과 수입, 두 가지 판단을 숫자로 돕는 정적 사이트입니다. 빌드 도구 없이 HTML·CSS·JS만으로 동작하며, 서버비가 들지 않는 GitHub Pages에 그대로 올릴 수 있습니다.

- 사이트명: 코넨네 툴킷 (Konenne Toolkit)
- 운영: 코넨네스튜디오
- 요금·수수료 확인일: 2026-12-17

## 페이지

| 파일 | 역할 |
|---|---|
| `index.html` | 허브. 코넨네 바로가기(라인 스티커·여행·외주 링크), 두 도구 소개, 자료 출처, 광고·제휴 고지, FAQ |
| `travel-pass.html` | **오사카 주유패스 본전 계산기** + 준비물 체크리스트 + 예시 표 + FAQ |
| `freelance-calc.html` | **프리랜서·부업 실수령액 계산기** + 목표 수익 역산 + 부가세 변환 + 수수료 구조 표 + FAQ |
| `portfolio.html` | **코넨네스튜디오 포트폴리오** — 네오 조선 도트 아트 3작품, LINE 스티커 5세트, 굿즈 라인업·저작권 원칙 (2026.12.21) |
| `about.html` | 사이트 소개, 자료 출처, 광고·제휴 고지, 개인정보처리방침(애드센스 대응), 문의, 업데이트 기록 |
| `robots.txt` / `sitemap.xml` | 검색·광고 크롤러용 |
| `assets/style.css` | 디자인 시스템 전체(단일 파일) |
| `assets/travel.js` / `assets/freelance.js` | 계산 로직. 외부 라이브러리 없음 |
| `assets/og-*.png` | OG 미리보기 이미지 3종(1200×630) |
| `assets/favicon.svg` | 파비콘 |

## 링크 허브 (`index.html` 상단)

인스타그램 프로필에는 이 사이트 주소(`https://konenne00-debug.github.io/konenne-toolkit/`) 하나만 걸고, 방문자는 상단 ‘코넨네 바로가기’에서 원하는 곳으로 바로 이동합니다. 외부 링크는 새 탭으로 열립니다.

| 묶음 | 버튼 | 연결 |
|---|---|---|
| 💚 코넨네 라인 스티커 | 작가 전체 보기 | `https://line.me/S/shop/sticker/author/6908374` |
| | 1탄 한옥 파스텔 도트 해치 | `https://line.me/S/sticker/38831640` |
| | 2탄 한옥 민화 까치호랑이 도트 | `https://line.me/S/sticker/38831950` |
| | 3탄 한옥 도트 꼬마 저승사자 | `https://line.me/S/sticker/38841939` |
| ✈️ 고단가 해외여행 투어·패스 & 계산기 | 여행 패스 비교 계산기 | `./travel-pass.html` (같은 탭) |
| | 오늘의 여행·꿀템 전체 모음 | `https://realistrue.tistory.com/` |
| | 최신 여행 글 3개 | `/49` 나트랑 선셋 디너 크루즈 · `/50` 클룩 발리 패스 · `/51` USJ 스튜디오 패스 |
| 💼 코넨네스튜디오 외주 의뢰 | 크몽 전문가 페이지 | `https://kmong.com/@코넨네스튜디오` |
| | Fiverr 번역 | `https://www.fiverr.com/s/emdAAKE` |

- 티스토리에 새 여행 글이 올라오면 `index.html`의 ‘최신 글’ 버튼 3개(제목·지역 라벨·주소)를 가장 최신 번호로 바꿉니다.
- 라인 스티커가 새로 승인되면 같은 형식(`.linkbtn` + `.lb-tag`)으로 버튼을 추가합니다.
- 스타일은 `assets/style.css`의 `link hub` 블록(`.linkhub`, `.linkgroup`, `.linkbtn`)에 있습니다. 980px 이하에서는 1열로 쌓입니다.

## 디자인 기준

- 따뜻한 종이색 바탕(`#fbfaf7`) + 잉크색 본문(`#16161a`) + 버밀리언 포인트(`#a8402a`)
- Noto Sans KR 400/500/700, 큰 제목은 자간을 조여 편집지 느낌으로
- 그림자·그라데이션·광택 없음, 각진 모서리(2px), 1px 괘선으로 구획
- 브레이크포인트: 980px(계산기 2단 → 1단), 760px(모바일), 420px(소형)
- 표는 640px 이하에서 행마다 `data-label` 기반 라벨-값 카드로 전환
- 모션 최소화 설정(`prefers-reduced-motion`) 존중

## 계산 로직과 가정

### 여행 패스 (`assets/travel.js`)

- 패스 가격: 1일권 ¥3,500 / 2일권 ¥5,000 (스룻토 간사이 공식, 2026-12-17 확인)
- 명소 20곳의 단품 요금 합계 + 교통(1회 200엔 × 횟수) vs 패스 가격
- 명소별 시간·휴관 주의는 목록 하단 설명에 표기. 임시 휴관·운행 중지 시설(오사카 쿠라시노 곤자쿠칸, HEP FIVE 관람차)과 기간 제외 시설(국립국제미술관 2026-11-04~2027-03-31)은 제외
- 환율은 참고값(기본 ¥100 = 810원)이며 사용자가 바꿀 수 있음. 실제 카드 청구액은 결제일 환율
- 구매처 비교: 공식 엔화 가격 vs 클룩 원화 가격(1일 ₩28,200 / 2일 ₩40,300)
- 선택 상태는 `localStorage`(`kt.travel.v1`), 체크리스트는 `kt.travel.checklist.v1`

### 프리랜서 (`assets/freelance.js`)

- 크몽 판매 수수료: 서비스 이용료 누진(70만 원까지 16.4%, 200만 원까지 9.4%, 초과 4.4%) + 결제망 이용료 3.3%, 두 항목 합계의 부가세 10%
- 원천징수 3.3%는 플랫폼 수수료를 뺀 정산액에 적용(개인·사업자 미등록 가정). 체크 해제 시 미적용
- 목표 실수령 → 견적가 역산은 이분 탐색(1원 단위), 권장가는 만 원 올림
- 검산 예: 350만 원 판매 → 수수료 460,350원, 정산 3,039,650원(크몽 공식 예시와 일치). 여기에 3.3% 원천징수를 적용하면 실수령 2,939,342원
- 모든 값은 참고용이며 세무 조언이 아님을 페이지에 명시

## 로컬에서 보기

```bash
cd work/niche_site
python3 -m http.server 8000
# http://127.0.0.1:8000/
```

스크린샷·동작 검증(헤드리스 Chromium):

```bash
LD_LIBRARY_PATH=/workspace/work/kmong/web5/sysroot/usr/lib/x86_64-linux-gnu python3 scripts/render.py
```

- 결과: `shots/*-desktop-full.png`(1440px 전체), `shots/*-desktop-hero.png`, `shots/*-mobile-full.png`(390px 전체), `shots/*-mobile-hero.png`
- 계산기 상태별 캡처: `travel-pass-desktop-result-2day.png`, `travel-pass-desktop-result-noride.png`, `freelance-calc-desktop-card.png`, `freelance-calc-desktop-states.png`
- OG 이미지 재생성: `python3 scripts/make_og.py` (같은 `LD_LIBRARY_PATH` 필요)

## 배포 (GitHub Pages)

1. 공개 주소가 정해지면 기준 URL을 한 번에 치환합니다.

   ```bash
   python3 scripts/set_base.py https://<사용자명>.github.io/konenne-toolkit/
   ```

   `{{SITE_URL}}` 자리표시자가 canonical·og:url·og:image·sitemap.xml·robots.txt에서 모두 바뀝니다. 남은 자리표시자가 0인지 스크립트가 확인해 줍니다.

2. GitHub에 공개 저장소(`konenne-toolkit`)를 만들고 이 폴더 내용을 푸시합니다. 저장소 루트에 `index.html`이 오도록 하고, `scripts/`·`shots/`는 올려도 되고 빼도 됩니다(사이트 동작과 무관).

3. 저장소 Settings → Pages → Source를 `Deploy from a branch`, 브랜치 `main` / 폴더 `/ (root)`로 설정합니다.

4. `https://<사용자명>.github.io/konenne-toolkit/` 이 200으로 열리는지 확인합니다.

## 애드센스 붙일 때

1. `about.html#privacy`에 개인정보처리방침, `about.html#policy`에 광고·제휴 고지가 이미 있습니다. 애드센스 신청 시 이 주소를 제출하면 됩니다.
2. 승인 후 발급되는 스크립트는 각 페이지 `<head>` 끝에 한 번씩 넣습니다.
3. 광고 단위 위치 추천: (a) `index.html` 도구 카드 아래, (b) `travel-pass.html` 계산기와 ‘계산기 쓰기 전에 알아 둘 네 가지’ 사이, (c) `freelance-calc.html` 수수료 구조 표 아래. 계산기 안쪽에는 넣지 않습니다(오조작 방지).

## 갱신 규칙

- 요금·수수료가 바뀌면 `travel.js`의 `PASS`, 명소 `data-price`, `freelance.js`의 요율 상수와 본문 표를 같은 날 고칩니다.
- 각 페이지 하단 ‘최근 확인’ 날짜와 `about.html` 업데이트 기록, `sitemap.xml`의 `lastmod`를 함께 갱신합니다.
