# AI 편향·역전 감시기 · D-day 결정표 — 이번 주 AI 추천의 ‘분열·역전·쏠림’을 뉴스로 쓰고 3초 진단하는 도구 (v5)

**배포 주소:** https://konenne00-debug.github.io/konenne-toolkit/dday-decision/
**데이터 출처:** [GenRank.com](https://www.genrank.com/ko-kr) 한국어 지수 — **2026년 52주차** (2026-12-20 측정 · 방법론 v7.2) · GenRank 실행 상태 `completed` (2026-12-20 01:32 KST 완료) · 스냅샷 갱신 2026-12-22 13:51 KST
**이번 주 GenRank 실행 주차:** `2026-52` · **사용 API:** 9개 엔드포인트 · 180회 호출 (`GET https://www.genrank.com/api/v2/...`, 빌드 타임)

> **v5 한 줄:** GenRank.com 2026년 52주차 원본 응답(`history`·`matrix`·`citations`)에서 **이 서비스가 아니면 알 수 없던 뉴스형 사실 5건**을 찾아 홈 첫 화면 헤드라인으로 쓰고, 브랜드·카테고리나 내 D-day 날짜를 넣으면 **① AI 분열·편향 상태 ② 10주 1위 교체 횟수 ③ 직접 비교·확인 링크**를 3초 만에 내주는 **3초 역전·분열 진단기**, 그리고 날짜별 **D-day 결정표**(이사·입주 16항목 + 강아지 첫 주 10항목)로 이어 줍니다. 모든 숫자는 GenRank.com API v2 응답에서 직접 셉니다.

![데스크톱 홈 — AI 편향·역전 감시기](./screenshots/desktop-home.png)

| 데스크톱 — 뉴스 발견 5건 | 데스크톱 — 3초 역전·분열 진단기 | 모바일 홈 (390px) |
|---|---|---|
| ![데스크톱 발견](./screenshots/desktop-findings.png) | ![데스크톱 진단기](./screenshots/desktop-diag.png) | ![모바일 홈](./screenshots/mobile-home.png) |

## 1. 무엇을 하는 서비스인가

**한 사람의 한 순간**: “이번 달 말 이사 들어간다. 입주 청소는 언제, 무엇부터 예약하고 사야 하지?” / “주말에 강아지를 데려온다. 첫 주에 뭘 준비해야 하지?”
→ **이사 3주 전 일요일 밤**, 입주 청소·인터넷 설치처럼 예약이 먼저 마감되는 항목 앞에서 “지금 1위를 골라도 되는지, 한 주 더 지켜봐야 하는지”를 묻는 사람.

GenRank.com은 AI 서비스 6곳에 한국어 질문 6천여 개를 매주 묻고, 답변에 나온 브랜드의 순위를 주간 에디션으로 공개합니다. D-day 결정표는 이 순위를 **사전처럼 보여 주는 데서 멈추지 않고**, 날짜가 정해진 준비 일정으로 다시 씁니다.

| 일반적인 순위 사이트 | D-day 결정표 |
|---|---|
| 순위표·차트를 본다 | 내 입주일을 넣으면 **D-21 · D-14 · D-7 · D-1** 날짜가 붙은 결정표가 된다 |
| 점수가 높은 브랜드가 1위 | 그 1위가 **흔들리는지**를 10주 기록·6개 AI 서비스 언급·인용 출처로 계산해 **확정·비교·보류** 판정을 낸다 |
| 하나의 점수만 보여 준다 | **6개 AI 합의율**, **10주 변동성**, **출처 집중도** — 이 서비스만 계산하는 세 신호를 함께 붙인다 |
| 브라우저에서 끝난다 | **캘린더(.ics)** · 체크리스트 복사 · **공유 이미지(PNG)** · 공유 링크로 내보내고, ‘정함’ 체크로 진행률을 남긴다 |

### 실제로 써 보는 순서 (1분)
1. 첫 화면에서 **입주하는 날**을 고르고(기본값: 오늘+21일), **제대로(AI 종합 1위) / 알뜰(가성비 질문 1순위)** 와 **원룸·투룸 / 아파트**를 누른 뒤 **[결정표 만들기]**.
2. 바로 아래 **D-day 타임라인**이 나옵니다. 항목마다 AI 추천 1~3위, 판정 도장(확정/비교/보류)과 이유 한 줄, AI가 인용한 원문 도메인, 그리고 **`AI 합의 5/6 · 변동 보통 · 출처 집중 51%`** 신호 칩이 붙습니다.
3. **캘린더 .ics**를 내려받거나, **체크리스트 복사**, **공유 이미지**를 눌러 가족 단톡에 보내 보세요. 항목의 **[근거·원문 보기 →]**를 누르면 품목별 근거 페이지로 갑니다.
4. 오른쪽 위 탭에서 **강아지 첫 주**로 바꾸면 같은 방식의 10개 항목 결정표가 나옵니다.
5. 아무 항목이나 **[정함]**을 체크해 보세요. 진행률이 브라우저(localStorage)에 남고, 주소(URL)를 복사하면 같은 날짜·조건의 결정표를 다시 열 수 있습니다.

### 페이지 구성
| 경로 | 내용 |
|---|---|
| `/` | 첫 화면 + 이번 주 3가지 신호 + 결정표 만들기 + 기본 결정표 (정적 HTML에 내용 포함) |
| `/move-in/` | 이사·입주 D-day 결정표 (16개 항목) |
| `/puppy-first-week/` | 강아지 데려오는 날 — 첫 주 결정표 (10개 항목) |
| `/items/` | 품목 사전 26개 항목 목록 |
| `/items/{id}/` | 품목별 근거 페이지 26장: **세 가지 신호**, 공식 카테고리 순위 Top 10, 최근 10주 1위 추이 차트, 6개 AI 서비스 4주 언급 횟수, 이번 주 AI별 답변, 인용 원문 목록, 알뜰 질문 |
| `/criteria/` | 판정 기준·**신호 계산법**·**사용한 API 경로 표**·출처 표기·한계 |
| `/sitemap.xml` · `/robots.txt` · `/404.html` | 검색 노출용. `noindex`·차단 없음 |

### 판정 규칙 (요약 — 전체는 `/criteria/`)
카테고리마다 다음 네 값을 GenRank.com API 응답에서 셉니다.

| 이름 | 계산 |
|---|---|
| 1위 연속 주수 | 최신 에디션부터 거꾸로, 현재 1위가 `history`에서 `rank = 1`인 연속 주수 |
| 상위 3 유지 | 이번 주 상위 3개 중 `previous_rank ≤ 3`인 브랜드 수 |
| 언급한 AI 서비스 수 | `matrix`(4주 창)에서 1위 브랜드의 `mentions > 0`인 서비스 수 (6곳 중) |
| 1·2위 점수 차 | (1위 점수 − 2위 점수) ÷ 1위 점수 |

- **확정 — 지금 정해도 돼요**: 이번 주 1위 유지, 1위 3주 이상 연속, 상위 3개 전원 유지, 6곳 중 4곳 이상 언급, 1·2위 점수 차 3% 이상
- **보류 — 한 에디션 더 보고 정하세요**: 이번 주 1위 교체 · 1·2위 점수 차 3% 미만 · 1위 연속 2주 미만 · 언급 서비스 3곳 이하 중 하나
- **비교 — 후보 2개로 좁혀 두세요**: 그 외

---

## 2. 이 서비스만 알 수 있는 세 가지 신호 (GenRank.com API 응답에서 직접 계산)

카테고리마다 `snapshot.json`에 저장한 **API 원본 응답**에서 빌드 때마다 새로 셉니다. 홈 상단 카드, 품목 행의 신호 칩, 품목 근거 페이지에 같은 숫자가 붙습니다.

| 신호 | API 응답 | 계산 | 읽는 법 |
|---|---|---|---|
| **① 6개 AI 합의율 · 이견 경고** | `GET /categories/{key}/matrix` (최근 4주, 서비스별 `mentions`) | 6개 AI 서비스마다 **가장 많이 언급한 브랜드**를 찾아, 공식 1위와 같은 서비스 수 ÷ 6 | 4곳 이상 동의 = 합의. **3곳 이하면 ‘이견 경고’** — AI마다 1위가 갈림 |
| **② 최근 10주 변동성 · 급상승/하락** | `GET /categories/{key}/history` (주별 `rank`) | **1위 교체 횟수**, **3위권 새 진입 횟수**, 상위 3개 브랜드의 4주 전 → 지금 순위 변화(10위권 밖 = 11위) | **안정** = 1위 교체 0회·3위권 진입 4회 이하 / **흔들림** = 이번 주 1위 교체·교체 3회↑·3위권 진입 7회↑ / **보통** = 그 외·4주 새 3칸↑ 급상승·하락 |
| **③ 출처 집중도** | `GET /categories/{key}/citations` (도메인별 `responses`, `types`) | 1위 도메인 비중, 상위 3개 도메인 비중 (분모 = 전체 출처 유형 응답 수) | 높을수록 AI가 소수 사이트만 읽고 추천 → 다른 출처로 교차 확인 근거 |

**2026년 52주차 기준 예시**: 평균 합의율 47% (1개 카테고리 6/6 만장일치, 18개 카테고리 이견 경고 · 가장 갈린 곳 ‘조명’ 0/6) · 10주간 1위 교체 0회인 카테고리 3/26, 이번 주 1위 교체 3개, 4주 최대 급상승 ‘닥터바이 아이즈 5.0’ 11위→2위(+9칸) · 인용 상위 3개 도메인 평균 비중 39%, 가장 집중된 곳 ‘인터넷 및 IPTV’ 61% (1위 `ajd.co.kr`). *숫자는 스냅샷을 갱신하면 화면이 새 응답으로 다시 계산합니다.*

> 세 신호와 ‘결정 판정’은 **이 서비스의 계산값**이며 GenRank.com이 발표한 점수가 아닙니다. GenRank.com 점수·순위를 다시 가중하거나 바꾸지 않습니다.

---

## 2-1. 홈 첫 화면 — 「이번 주 AI 추천에서 실제로 벌어진 5가지」 (Fact-verified News Findings)

평균 합의율 같은 요약 수치 대신, 원본 응답에서 **이름과 숫자가 박힌 사건**만 골라 첫 화면에 헤드라인으로 박았습니다. `scripts/compute.py`의 `compute_findings()`가 빌드 때마다 원본 응답에서 새로 계산하므로(하드코딩 없음), 다음 주 에디션에서는 같은 규칙이 새 사건을 고릅니다. 계산 규칙은 `/criteria/#findings`에 공개했습니다.

| # | 사건 | 2026년 52주차 헤드라인 | 근거 필드 |
|---|---|---|---|
| 01 | **완전 분열 0/6** | `AI 6곳 중 0곳이 '필립스 휴'를 1위로 꼽았다` — 조명 공식 1위(76.7점)인데 6개 AI 모두 다른 브랜드를 더 많이 불렀다(이케아 2곳·루이스폴센 2곳·마켓비 1곳·루메나 무드등 SPACE S 1곳). 4주 언급 합계 17회로 이케아 21·아르테미데 19·루이스폴센 18보다 적다. 6개 AI × 최다 언급 브랜드 **대립 표** 포함. | `rankings.rankings[]` · `matrix.rows[].cells[].mentions` · `matrix.rows[].total.mentions` |
| 02 | **4주 역전 +9계단** | `'닥터바이 아이즈 5.0' 4주 만에 11위 → 2위 (+9계단) — 1위와 0.96점 차, AI 합의는 2/6` — 11.22 11위 → 11.29 5위 → 12.06 2위 → 12.20 2위. 1위 포티플로라(46.1)와 45.2점 차, 1위를 최다 언급한 AI 2곳. | `history.points[].rank` · `rankings.rankings[].score` · `matrix` |
| 03 | **이번 주 1위 교체 3건** | `LG전자·코웨이·자연퐁 스팀워시가 자리를 빼앗았다` — 공기청정기(Samsung Electronics→LG전자, 18.0% 차) · 정수기(코웨이 아이콘 정수기 3→코웨이, 1·2위 모두 코웨이, AI 합의 1/6) · 세제(커클랜드→자연퐁 스팀워시, 6.6% 차). | `rankings.rankings[].previous_rank` · `history` |
| 04 | **출처 쏠림 61%** | `'인터넷 및 IPTV' 추천 근거의 61%가 딱 3개 사이트에서 나왔다` — 인용 44건 중 27건이 ajd.co.kr 10·blog.naver.com 9·netpick.co.kr 8. 26개 카테고리 평균 39%의 1.6배. 출처 유형 기타 54.5%·포털 22.7%·소셜 9.1%. | `citations.domains[].responses` · `citations.types[].responses` |
| 05 | **초박빙 0.3%** | `'산책용품 및 반려견 의류' 1·2위 차 0.3% — '바잇미' 28.2 vs '그립 트렉스' 28.1, AI 합의 2/6` — 0.08점 차, 10주 1위 교체 2회, 3위 BOOCCE 4주 만에 +8계단. | `rankings.rankings[].score` · `history` · `matrix` |

- 한 줄 더: 10주간 1위가 가장 많이 바뀐 카테고리는 **매트리스·소형 주방가전(각 6회)**.
- 각 카드에는 근거 필드명·측정 주·GenRank.com 카테고리/브랜드 직링크와 해당 **품목 근거 페이지** 링크가 붙습니다.

## 2-2. 「AI 믿고 사도 될까? 3초 역전·분열 진단기」

홈 두 번째 블록(`#diag`). 브랜드·카테고리 이름(카테고리 26 + 브랜드 208, `<datalist>` 자동완성)을 넣거나 ‘내 D-day 날짜’ 탭을 고르면 한 카드에 세 단계가 나옵니다. 데이터는 `assets/data.js`의 `window.DDAY.diag`(빌드 때 `snapshot.json`에서 생성).

| 단계 | 무엇을 보여 주나 | 계산 |
|---|---|---|
| ① 지금 1위, AI 분열·편향 상태인가 | 합의 `agree/6` 큰 숫자 + 6개 AI가 각각 가장 많이 언급한 브랜드 6행(일치=먹색, 이견=감색), 편향 체크(상위 3개 도메인 비중·출처 유형) | `matrix`(최근 4주)에서 서비스별 최다 언급 브랜드 vs 공식 1위. 0곳 ‘완전 분열’ · 3곳 이하 ‘이견 경고’ · 6곳 ‘만장일치’. 브랜드 검색 시 그 브랜드가 최다 언급인 AI 수(`brand_picks`)와 AI별 언급 6개 |
| ② 최근 10주, 1위 자리는 몇 번 뒤집혔나 | 1위 교체 횟수·현재 1위 연속 주수·주별 1위 기록 칩. 브랜드 검색 시 그 브랜드의 최근 6주 순위 추이 | `history`의 주별 `rank` |
| ③ 직접 비교·확인 | GenRank.com 카테고리(`/ko-kr/c/{key}`)·브랜드(`/ko-kr/e/{slug}`)·질문(`/ko-kr/q/{slug}`) 직링크 + 네이버 ‘1위 vs 2위 카테고리 비교’·다나와 ‘1위 가격’·Google 비교 후기 검색 버튼 + 검색어 복사 | 검색어 예: `조명 필립스 휴 vs 이케아 비교` |
| 내 D-day 날짜로 진단 | 이사·입주 16항목 / 강아지 첫 주 10항목 중 ‘이견 경고’·‘흔들림’·‘보류’ 항목 수, 가장 위험한 항목 5개, 그 날짜로 결정표를 여는 링크 | 항목의 `signals.consensus.warning` · `signals.volatility.level` · `verdict_code` |

**빈 결과·오류·느린 응답 처리 (`static/app.js`의 `statusRegion`)** — 진단기 전용 상태 영역 `#diag-status`(`role="status" aria-live="polite"`)에 모든 비정상 경로를 씁니다.

| 상황 | 코드 | 문구 |
|---|---|---|
| 빈 검색어 | `statusRegion.set("empty", …)` | “브랜드나 카테고리 이름을 입력해 주세요. 예: 조명, 필립스 휴, 닥터바이” |
| 검색 결과 0건 | `diagRunSearch()` → `statusRegion.set("empty", …)` | “검색 결과 0건 — ‘…’에 해당하는 브랜드·카테고리가 없어요. 담은 대상은 카테고리 26개와 각 카테고리 상위 브랜드 208개입니다…” |
| 후보 여러 개 | `statusRegion.set("info", …)` + 후보 버튼 | “검색 결과 4건 — 아래에서 하나를 골라 주세요.” |
| 계산 중 / 느린 응답 | `statusRegion.begin()` → 900ms 뒤 `set("slow", …)` | “진단 결과를 계산하는 중…” → “생각보다 오래 걸리고 있어요…” |
| 데이터 없음 · 렌더 오류 | `initDiag()`·`try/catch` → `statusRegion.set("error", …)` | “진단 데이터(data.js)를 불러오지 못했어요…” / “진단을 그리지 못했어요…” |

## 2-3. 레이아웃·반응형 규칙 표 (1440px 데스크톱 / 390px 모바일)

| 영역 | 1440px 데스크톱 | 390px 모바일 | CSS 규칙 (`static/style.css`) |
|---|---|---|---|
| 전체 폭 | `.wrap` 최대 `1120px`, 패딩 `24px` (콘텐츠 1072px) | 패딩 `18px` (콘텐츠 354px) | `.wrap{max-width:1120px;padding:0 24px}` / `@media (max-width:680px){.wrap{padding:0 18px}}` |
| 헤더 | 로고 · 메뉴 6개 · 측정 주, sticky `min-height:62px` | 로고 줄 + 메뉴 가로 스크롤, 측정 주 숨김 | `@media (max-width:980px){.head-meta{display:none}}` · `@media (max-width:680px){.head-in{flex-wrap:wrap}.nav{order:3;flex-basis:100%;overflow-x:auto}}` |
| 첫 화면 | `.mh-grid` 2단 `1.3fr / .7fr`, H1 `clamp(2.1rem,4.1vw,3.35rem)` → 2줄 | 1단, H1 `2rem` → 3줄, CTA 2+1줄 | `@media (max-width:980px){.mh-grid{grid-template-columns:1fr}}` · `@media (max-width:680px){.mh-copy h1{font-size:2rem}}` |
| 뉴스 카드 | 1열 리스트, `.nc-body` 2단(`1fr / 152px` 지표 상자), 헤드라인 `clamp(1.45rem,2.9vw,2.15rem)`(01번 `clamp(1.8rem,3.8vw,2.9rem)`) | 1단, 지표는 가로 배지, 헤드라인 `1.35rem`(01번 `1.55rem`) | `.nc-body{grid-template-columns:minmax(0,1fr) 152px}` · `@media (max-width:980px){.nc-body{grid-template-columns:1fr}.nc-metric{display:flex}}` |
| 발견 표·추이 칩 | 표 최대 `720px`, 추이 칩 6개 한 줄 | `.table-scroll{overflow-x:auto}` 가로 스크롤, 글자 `12px`, 칩 3개씩 2줄 | `.table-scroll{overflow-x:auto}` · `@media (max-width:680px){.news-table{font-size:12px}.nc-trail li{flex:1 1 33%}}` |
| 3초 진단기 | 탭 2개, 입력+버튼 한 줄, 결과 `.dc-steps` 3단(`repeat(3,minmax(0,1fr))`, gap 22px) | 탭 50/50, 입력·셀렉트·버튼 100% 폭, 결과 3단→1단 세로 | `.dc-steps{grid-template-columns:repeat(3,minmax(0,1fr))}` · `@media (max-width:980px){.dc-steps{grid-template-columns:1fr}}` · `@media (max-width:680px){.diag-row .btn,.diag-input{flex:1 1 100%}.dc-actions .btn{flex:1 1 100%}}` |
| D-day 결정표 | 폼·바로가기 2단, `.row` `70px + 1fr + 사이드` | 1단, `.row` 세로 1열(날짜→본문→판정), `.opts` 2열 유지 | `@media (max-width:980px){.row{grid-template-columns:70px minmax(0,1fr)}.row-side{grid-column:2}}` · `@media (max-width:680px){.row{grid-template-columns:1fr}.row-side{grid-column:1}}` |
| 인쇄 | — | — | `@media print{...}` 헤더·폼·버튼·신호를 숨기고 결정표만 출력 |

미디어쿼리 3개(`max-width:980px`, `max-width:680px`, `print`)만 사용. 390px에서 `document.documentElement.scrollWidth - clientWidth == 0`(홈·진단 결과·품목 페이지)을 Playwright로 확인했습니다.

---

## 3. 로컬 실행 · 빌드 방법

요구 사항: Python 3.12+, `jinja2`, `pillow` (OG 이미지 생성용; 없어도 빌드됨).

```bash
pip install -r requirements.txt

# 1) GenRank.com API v2 호출 → data/snapshot.json  (키는 환경변수로만; 저장소에 쓰지 않음)
GENRANK_API_KEY="발급받은_키" python3 scripts/fetch_genrank.py            # 캐시 사용, 바뀐 것만 호출
GENRANK_API_KEY="발급받은_키" python3 scripts/fetch_genrank.py --fresh    # 180회 전부 새로 호출 (2.05초 간격, 약 6분)

# 2) 정적 사이트 빌드 → 이 폴더(dday-decision/)에 바로 출력
python3 scripts/build_site.py --out . --today 2026-12-22
#   (개발용 기본값은 docs/ — python3 scripts/build_site.py)

# 3) 로컬 미리보기
python3 -m http.server 8080

# 4) 배포 전 점검 (키 패턴 0건, 메타·og:image·sitemap·출처 표기·GenRank 링크·API 호출 코드 확인)
python3 scripts/check_site.py --out .
```

- **API 호출 코드**: `scripts/fetch_genrank.py` + `scripts/genrank_client.py` (2.05초 간격, 디스크 캐시 `GENRANK_CACHE_DIR`(기본: 시스템 임시폴더), 429/503 재시도 4회, `X-Quota-Remaining` 로그).
- 키는 환경변수 `GENRANK_API_KEY`로만 읽고 파일·로그·스냅샷·HTML·JS 어디에도 기록하지 않습니다. `scripts/check_site.py`가 `grk_…` 패턴이 저장소에 있는지 매번 검사합니다.
- `data/snapshot.json`: API 응답을 정리해 **저장**한 것(934KB). `meta`에 실행 주차(`week_code`), 실행 상태(`run_status`), 실행 완료·갱신 시각, **사용한 엔드포인트 목록(`endpoints`)과 호출 수**가 들어 있습니다.
- 사이트(HTML)는 이 스냅샷만 읽습니다. 런타임에 API를 부르지 않습니다.

### 주간 갱신 (자동)
`.github/workflows/update-dday-genrank.yml` (저장소 루트, 이 저장소에서는 `dday-decision/.github/workflows/update-dday-genrank.yml`에 동일 파일로 준비 — GitHub App `workflows` 권한 제약으로 루트 경로는 소유자가 한 번 옮겨 두면 됩니다) — **매주 월요일 07:00 KST**(일요일 22:00 UTC)와 수동 `workflow_dispatch`:
1. `GENRANK_API_KEY: ${{ secrets.GENRANK_API_KEY }}` 로 `python3 dday-decision/scripts/fetch_genrank.py --fresh` → `/runs`에서 새 `completed` 한국어 에디션 확인 → 9개 엔드포인트 호출 → `dday-decision/data/snapshot.json` 갱신
2. `build_site.py --out dday-decision` 로 `dday-decision/`의 정적 사이트 전체 재생성 → `check_site.py` 점검 → 변경분 커밋·푸시
3. 시크릿이 없으면 건너뜁니다. (한국어 지수는 매주 일요일 00:00 KST 새 주차 시작, 실행이 `completed`가 되면 숫자 확정)

수동으로 같은 일을 하려면: `GENRANK_API_KEY=... python3 scripts/fetch_genrank.py --fresh && python3 scripts/build_site.py --out . && python3 scripts/check_site.py --out .` 후 커밋.

---

## 4. 사용한 GenRank.com API v2 엔드포인트

모든 호출은 `GET https://www.genrank.com/api/v2/...`, 헤더 `Authorization: Bearer $GENRANK_API_KEY`, 쿼리 `language=ko`. 빌드 타임에만 사용하며 **이번 스냅샷에서 180회** 호출했습니다.

| 엔드포인트 | 파라미터 | 호출 | 어디에 썼나 |
|---|---|---|---|
| `GET /runs` | `language=ko&weeks=4` | 1 | 최신 **완료된** 국가 에디션 주차 확인(`week_start`, `status=completed`), 방법론·실행 완료 시각 |
| `GET /models` | `language=ko` | 1 | 패널 6개 AI 서비스와 가중치 |
| `GET /categories` | `language=ko&limit=1000` | 1 | 카테고리 이름(한/영), 질문·브랜드 수 |
| `GET /categories/{key}/rankings` | `language=ko&limit=12` | 26 | **공식 카테고리 순위·점수·지난주 순위** (결정표 1~3위, 품목 페이지 Top 10) |
| `GET /categories/{key}/history` | `language=ko&weeks=12&top=10` | 26 | 주별 순위 기록 → 1위 연속 주수, **10주 변동성·급상승/하락**, 추이 차트 |
| `GET /categories/{key}/matrix` | `language=ko&limit=8` | 26 | 최근 4주 창의 서비스별 언급 횟수 → **6개 AI 합의율·이견 경고** |
| `GET /categories/{key}/citations` | `language=ko&limit=8&urls=2` | 26 | 카테고리 답변이 인용한 도메인·페이지·출처 유형 → **출처 집중도** |
| `GET /categories/{key}/questions` | `language=ko&limit=20` | 26 | 카테고리의 질문 목록(원문·의도·주제) |
| `GET /questions/{slug}/results` | `language=ko` | 47 | 질문 원문, 이번 주 서비스별 답변 이름, 최근 4주 언급(`cells_4w`), 인용 URL → 알뜰 1순위 |

사용한 카테고리·질문 목록은 `scripts/scenarios.py`에, 호출 절차는 `scripts/fetch_genrank.py`에 있습니다. 모든 화면에 해당 GenRank.com **카테고리(`/ko-kr/c/{key}`)·브랜드(`/ko-kr/e/{slug}`)·질문(`/ko-kr/q/{slug}`)·에디션(`/ko-kr/w/{code}/c/{key}`) 페이지 직링크**와 측정 주(`2026년 52주차`)를 표기했습니다.

---

## 5. 화면 증거 (PC · 모바일)

| 데스크톱 홈 | 데스크톱 뉴스 발견 | 데스크톱 3초 진단기 |
|---|---|---|
| ![데스크톱 홈](./screenshots/desktop-home.png) | ![데스크톱 발견](./screenshots/desktop-findings.png) | ![데스크톱 진단기](./screenshots/desktop-diag.png) |

| 모바일 홈 (390px) | 모바일 뉴스 발견 (390px) | 모바일 3초 진단기 (390px) |
|---|---|---|
| ![모바일 홈](./screenshots/mobile-home.png) | ![모바일 발견](./screenshots/mobile-findings.png) | ![모바일 진단기](./screenshots/mobile-diag.png) |

| 데스크톱 품목 근거 페이지 | 모바일 품목 근거 페이지 (390px) | 판정 기준 |
|---|---|---|
| ![데스크톱 품목 페이지](./screenshots/desktop-item.png) | ![모바일 품목 페이지](./screenshots/mobile-item.png) | ![판정 기준](./screenshots/desktop-criteria.png) |

- 모바일 390px에서 가로 넘침 없음(`scrollWidth == clientWidth`), 타임라인 1열, 진단 결과 3단이 1단 세로 스택, 판정·신호 칩이 항목 아래에 붙습니다.
- 스크린샷은 정적 빌드를 1440×900(PC)·390×844(모바일)으로 캡처한 것입니다.

---

## 6. 안정성·오류 안내 (폴백 포함)

| 상황 | 화면에서 하는 일 |
|---|---|
| 진단 검색 결과 0건 (빈 결과) | `statusRegion.set("empty", …)` → `#diag-status`: “검색 결과 0건 — ‘…’에 해당하는 브랜드·카테고리가 없어요…” |
| 진단 데이터 없음/렌더 오류 (오류) | `statusRegion.set("error", …)` → “진단 데이터(data.js)를 불러오지 못했어요…” / “진단을 그리지 못했어요…” |
| 진단 계산 중·느린 응답 | `statusRegion.begin()` → “진단 결과를 계산하는 중…” → 900ms 뒤 `set("slow", “생각보다 오래 걸리고 있어요…”)` |
| 날짜를 비우거나 잘못 입력 | 폼 아래 `#form-msg`에 “날짜를 골라 주세요. 예: 2027-01-12” |
| 주소의 날짜(`?d=`)를 읽을 수 없음 | “주소의 날짜(…)를 읽을 수 없어 오늘 기준 기본 날짜로 열었어요.” |
| 조건에 맞는 항목이 없음 | “선택한 조건에 맞는 항목이 없어요. 다른 기준을 골라 보시거나, 품목 사전에서 전체 항목을 볼 수 있어요.” |
| `data.js`를 못 불러옴(느린 회선·차단) | **폴백 패널**: “결정표 데이터를 불러오지 못했어요 … 새로고침하거나 … 원본 지수 GenRank.com에서 확인” + [다시 불러오기] 버튼. 같은 내용이 정적 HTML에도 들어 있어 JS 없이도 기본 결정표는 읽힘 |
| 새 주차 에디션이 나왔는데 스냅샷이 아직 갱신 전 | 상단 노란 안내: “새 주차(…) 에디션이 나온 뒤 아직 스냅샷이 갱신되지 않았어요. 이 화면은 2026년 52주차 기준입니다.” |
| API 429/503·느린 응답 (빌드 때) | `fetch_genrank.py`가 `Retry-After`만큼 쉬고 최대 4회 재시도, 실패 시 빌드를 멈추고 오류를 남김 (낡은 스냅샷을 새 것처럼 내보내지 않음) |
| 스냅샷 필수 메타 누락 | `check_site.py`가 커밋 전에 실패 처리 (`week_start`, `endpoints`, `run_status` 등) |

---

## 7. 검색 노출·메타 재검증

- 모든 페이지(31장 + 404)에 개별 `<title>`, `<meta name="description">`, `canonical`, `og:title/description/url`, **페이지별 `og:image`(1200×630 PNG 31장)**, `twitter:card`.
- **구조화 데이터(JSON-LD)**: 전 페이지 `WebApplication`(날짜·`isBasedOn` GenRank.com), 품목 페이지에 `WebPage` + `Dataset`(카테고리·측정 주·`isBasedOn` GenRank.com 원문) — `schema.org`.
- `sitemap.xml` 31개 URL ↔ 실제 파일 일치, `robots.txt` 허용 + Sitemap, `noindex`는 404뿐 — `check_site.py`가 매 빌드 확인.
- 첫 HTML에 실제 콘텐츠(SSG): 홈·상황 페이지의 기본 결정표(항목·1~3위·판정·신호 칩·인용 도메인·날짜), 품목 페이지의 모든 표·차트(SVG)·링크가 JS 실행 전에도 들어 있습니다.
- JS는 입력(날짜·집·기준·나이)이 바뀔 때 같은 마크업을 다시 그리는 역할만 합니다.

---

## 8. 저장소 구조 (이 폴더 = 배포 루트)

```
dday-decision/
  index.html · move-in/ · puppy-first-week/ · items/ · criteria/ · 404.html · og/ · assets/
                      ← build_site.py --out . 가 만든 정적 사이트 (GitHub Pages 배포 루트)
  scripts/
    scenarios.py      두 상황(이사·입주 16항목, 강아지 첫 주 10항목)의 항목 정의 — 카테고리 key, 대표 질문, 가성비 질문, D-day 오프셋
    genrank_client.py API v2 클라이언트 (Bearer, 2.05초 간격, 디스크 캐시, 429/503 재시도, 호출 수 기록)
    fetch_genrank.py  ★ GenRank.com API v2 호출 → data/snapshot.json (9개 엔드포인트, 엔드포인트 ledger 기록)
    compute.py        판정 계산 + 세 가지 신호(합의율·변동성·출처 집중도) + 홈 요약
    build_site.py     Jinja2 정적 사이트 생성 (--out . 로 이 폴더에 출력)
    make_og.py        OG 이미지 31장 (PIL)
    check_site.py     배포 전 점검 (키 패턴·메타·og·sitemap·출처·API 코드)
  templates/          base, home, scenario, item, items, criteria, 404, _macros
  static/             style.css (종이·잉크 에디토리얼), app.js (재계산·localStorage·.ics·PNG·복사·폴백), favicon.svg
  data/snapshot.json  2026년 52주차 GenRank.com 스냅샷 (API 응답 정리본 + meta.endpoints, 비밀값 없음)
  screenshots/        desktop-home.png · mobile-home.png · desktop-item.png · mobile-item.png
  requirements.txt · README.md
.github/workflows/update-dday-genrank.yml      매주 월요일 07:00 KST 자동 갱신 (Secrets: GENRANK_API_KEY) — 저장소 루트로 옮기면 활성화
```

---

## 9. 디자인·기술 메모

- **톤**: 따뜻한 오프화이트(#F4EFE5) + 짙은 차콜(#1C1B17) + 단일 포인트 컬러(감색 #C8452C). 그라데이션·유리 카드·이모지 없음. 명조(Noto Serif KR) 제목 + 고딕(Noto Sans KR) 본문 + 모노(IBM Plex Mono) 숫자. 인장 도장 모양 판정(확정=먹색, 비교=테두리, 보류=감색), 신호 칩은 모노 작은 테두리.
- **접근성**: 건너뛰기 링크, `aria-current`, 폼 `label/legend`, `aria-live` 진행률, 버튼 `aria-selected`, 포커스 링, 신호 칩 `title` 설명.
- **인쇄**: `@media print`에서 폼·버튼·머리글·신호 배지를 숨기고 결정표만 출력.
- **외부 요청은 Google Fonts뿐** — 광고·분석·추적 스크립트 없음.
- 판정·신호 계산 규칙 전체는 `/criteria/`, 코드는 `scripts/compute.py`.

## 10. 만든 도구와 남의 자료

- **AI 도구**: Pickle(조이) AI 에이전트가 기획·코드 작성·API 수집·배포를 수행했습니다. 코드는 Python(Jinja2, Pillow)과 순수 JavaScript/CSS로 직접 작성했습니다. QA·스크린샷은 Playwright.
- **남의 코드·자료**: 생성형 이미지·음악·그림 없음. 폰트는 Noto Sans KR, Noto Serif KR, IBM Plex Mono(모두 SIL Open Font License, Google Fonts)만 사용. 순위·점수·질문·매트릭스·인용 데이터는 전부 GenRank.com API v2 응답입니다.
- **라이선스**: 코드 MIT(`LICENSE`). 데이터는 GenRank.com Data이며 출처를 표기합니다(“출처: GenRank.com”). 이 서비스는 GenRank.com과 제휴하거나 보증받지 않았습니다.
