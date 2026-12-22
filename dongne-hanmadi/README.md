# 동네 한 마디 — AI는 동네를 말해야 가게를 말한다

**한 줄:** AI 6곳에 “미용실 추천해 줘”라고만 물으면 동네가 필요한 11개 업종 128개 질문에서 **76번** “어느 지역?”이라고 되묻습니다. **동네 이름 한 마디**를 붙이면 6곳 모두 그 동네 미용실을 부릅니다 — 그 한 줄과 6곳이 실제로 이름을 댄 가게 목록을 동네별로 보여 줍니다.

- **배포 주소(로그인 없음):** https://konenne00-debug.github.io/konenne-toolkit/dongne-hanmadi/
- **이번 호:** GenRank.com 한국어 지수 **2026년 52주차** (2026-12-20 측정 · 방법론 v7.2 · 실행 `completed`) · **미용실 25개 동네**(서울 23개 구 · 부산 해운대 · 성남 분당) + **전국 질문 266개**(24개 업종)
- **사용 API:** GenRank.com API v2 6개 경로 · 43회 호출 · 브라우저에서는 API를 부르지 않음 (정적 생성)
- **쓰는 사람과 순간:** 토요일 오전 10시, **청량리(동대문구)에 사는 직장인**이 미용실에 전화를 걸기 전 30초 — “AI에게 뭐라고 물어야 우리 동네 가게를 알려 주지?”

![데스크톱 홈](./screenshots/desktop-home.png)

| 동네를 말하기 전 → 후 | 동네 페이지 — “청량리 미용실 추천해 줘” | 모바일 홈 (390px) |
|---|---|---|
| ![전/후](./screenshots/desktop-beforeafter.png) | ![동네](./screenshots/desktop-region.png) | ![모바일 홈](./screenshots/mobile-home.png) |

| 모바일 — 동네 페이지 (390px) | 공유 카드 PNG (1080×1350, 내려받기) | 업종 페이지 — 미용실 |
|---|---|---|
| ![모바일 동네](./screenshots/mobile-region.png) | ![카드](./screenshots/card-sample.png) | ![업종](./screenshots/desktop-category.png) |

## 1. 무엇을 하는 서비스인가

**한 사람의 한 순간:** 토요일 오전 10시, 청량리에 사는 직장인이 미용실에 전화하기 전 30초 — “어디 가지?”를 묻는 사람. ChatGPT나 네이버 AI에 “미용실 추천해 줘”라고만 치면 **“어느 지역에서 찾으세요?”**라는 대답을 받습니다. GenRank.com API v2 응답을 직접 세어 보니, 동네가 필요한 11개 업종·128개 질문에서 AI 6곳 중 **GPT-6 Luna와 네이버 AI탭**이 **76번** 가게 이름 대신 “어느 지역?”이라고 되물었습니다.

**하는 일:** 사는 동네 이름을 붙인 **정확한 질문 한 줄**(예: “청량리 미용실 추천해 줘”)과, 그 질문에 AI 6곳이 실제로 이름을 댄 미용실 목록을 보여 줍니다. 목록에서 네이버 지도·카카오맵으로 이어지고, 한 줄 복사·공유 카드 PNG·캘린더(.ics)·‘내 동네로 저장’으로 다시 쓰게 합니다.

- **왜 하필 ‘청량리’인가:** 서울 23개 구 중 10개 구는 질문 원문에 구 이름이 아니라 옆 동네 이름이 쓰입니다 — 동대문구→**청량리**, 동작구→**사당**, 강북구→**수유**, 금천구→**가산**, 관악구→**신림**, 광진구→**건대**, 중구→**을지로**, 서대문구→**신촌**, 성동구→**성수**, 양천구→**목동**. ‘동네 이름 사전’ 표로 25개 동네를 모두 볼 수 있습니다.

### 동네 페이지 ‘전화하기 전 30초’ (데이터에 근거한 다음 행동)
1. **[한 줄 복사]** → AI 3곳(ChatGPT·네이버 AI·Gemini)에 그대로 붙여 넣기 → `GenRank.com 질문 원문` 링크.
2. **1위 이름 복사** → 네이버 지도 · 카카오맵 · GenRank 브랜드 페이지로 확인.
3. **전화로 세 가지 묻기** — 이번 호 25개 동네 AI 답변 **150개**에서 ‘영업시간’이 나온 답 **27개**, ‘전화’ **13개**, ‘환불’·‘취소’ **0개**였습니다(`KW_TERMS`: 영업시간 27 · 전화 13 · 주차 38 · 가격 85 · 예약 119 · 할인 49 · 후기 74 · 리뷰 68 · 환불 0 · 취소 0). AI 답만 믿지 않고 **“오늘 예약 되나요 · 가격과 시간 · 주차·위치”**를 전화로 묻는 [전화할 말 복사] 버튼.

### 써 보는 순서 (30초)
1. 첫 화면 **‘내 동네 한 마디’**에 동네 이름(예: `강남`, `청량리`, `마포`)을 넣고 **[그 동네 보기]**, 또는 **[내 위치로 찾기]**(브라우저 안에서 가장 가까운 측정 동네를 찾음), 또는 빠른 칩.
2. 동네 페이지 맨 위의 **“청량리 미용실 추천해 줘”** — **[한 줄 복사]**를 눌러 ChatGPT·네이버 AI·Gemini에 그대로 붙여 넣습니다.
3. 바로 아래 **‘6곳이 꼽은 ○○ 미용실’** — 최근 4주 6개 AI 답변에서 가게 이름이 오른 횟수 순, 6곳 중 몇 곳이 불렀는지, 평균 순위와 함께. 가게마다 **네이버 지도 · 카카오맵 · GenRank 브랜드** 링크.
4. **‘전화하기 전 30초’** — 한 줄 복사 → 1위 이름 복사·지도 → AI 답변 150개에서 나온 영업시간 27·전화 13·환불 0을 보고 전화로 물을 세 가지. 이어서 **‘AI 6곳은 이렇게 답했습니다’**에서 각 AI가 먼저 꼽은 곳과 응답 원문 앞부분을 확인합니다.
5. **[공유 카드]**로 1080×1350 PNG, **[공유]**, **[내 동네로 저장]**, **[캘린더에 알림 넣기(.ics)]**(다음 에디션 2026-12-27)로 남깁니다. 카드의 **찜**은 이 브라우저에 저장됩니다.

### 페이지 구성 (320쪽 · sitemap 320 · OG 이미지 320)
| 경로 | 내용 |
|---|---|
| `/` | 첫 화면: 히어로 → **내 동네 한 마디**(25개 동네 검색·위치·저장) → **동네를 말하기 전 → 후**(실제 응답 6개) → **이번 주 발견 5건** → **동네 이름 사전**(25개 동네) → **업종별 되묻기 대장**(11개 업종) → 쓰는 순서 |
| `/d/` | 25개 동네 목록(서울특별시 23 · 부산광역시 1 · 경기도 1) |
| `/d/{동네}/` (25) | 질문 한 줄·복사·저장·공유·카드 → 6곳이 꼽은 미용실 12곳 → AI 6곳 응답 → 동네 바꾸기 24곳 → 다음 호 알림(.ics) |
| `/c/` | 업종 24곳 — 동네가 필요한 11개 업종 / 상관없는 13개 업종 |
| `/c/{업종}/` (24) | 업종별 질문 수·되묻기·대표 질문의 6곳 응답·질문 목록. 미용실은 25개 동네 표 |
| `/q/` · `/q/{질문}/` (266) | 전국 질문 대장. 질문마다 AI 6곳 응답 원문 앞부분·되묻기 여부·이름이 오른 곳 12곳 |
| `/about/` | 계산법(되묻기 판정 규칙·집계 규칙)·API 경로 표·실행 방법·빈 결과/오류 처리·한계·개인정보·출처 |

## 2. 이번 주 발견 5건 (모두 빌드 때 API 원본 응답에서 계산)

| # | 발견 | 숫자 (실측) | 근거 |
|---|---|---|---|
| 01 | **되묻는 AI는 두 곳이다** | 동네가 필요한 11개 업종·질문 128개, API가 돌려준 응답 **649개 중 76번** 되묻기 — **GPT-6 Luna 39번 · 네이버 AI탭 37번**. 동네와 상관없는 13개 업종 138개 질문에서는 **2번** | `national[].responses[].ask` + `_is_askback()` |
| 02 | **동네를 말하면 6곳이 답한다** | 25개 동네 미용실 질문 × 6곳 = **150개 응답 모두**가 가게 이름을 댐(100%). 동네마다 이름이 오른 가게 평균 **57.7곳**(24~87곳) | `regional[].n_answered`, `n_entities` |
| 03 | **25개 동네 ‘가장 많이 불린 미용실’이 25곳 모두 다르다** | 25/25 서로 다름. 준오헤어가 **8개 동네**에서 1위지만 모두 다른 지점, 나머지 17개 동네는 다른 가게 | `regional[].top[0]` |
| 04 | **서울 23개 구 중 10개 구는 행정구 이름을 쓰지 않는다** | 동대문구→청량리 · 동작구→사당 · 강북구→수유 · 금천구→가산 · 관악구→신림 · 광진구→건대 · 중구→을지로 · 서대문구→신촌 · 성동구→성수 · 양천구→목동 | `regional[].text` 첫 토큰 vs `name` |
| 05 | **동네 없는 미용실 질문의 1위는 ‘준오헤어’** | 전국 미용실 질문 10개에서 이름이 오른 횟수 합 **43번**. 동네를 붙이면 브랜드가 아니라 지점 단위로 갈림 | `national[].top` 합 |

## 3. GenRank.com API v2 사용

| 경로 | 파라미터 | 어디에 썼나 |
|---|---|---|
| `GET /runs` | `language=ko&weeks=4` | 최신 완료 한국어 에디션(측정 주·run 상태) |
| `GET /models` | `language=ko` | 6개 AI 서비스·가중치 |
| `GET /regions` | `language=ko` | 지역 이름·지역별 공개 업종 |
| `GET /categories` | `language=ko&limit=1000` | 카테고리 이름 |
| `GET /categories/{key}/questions` | `language=ko` | 32개 업종의 전국 질문 목록(질문 원문·검색 점수) |
| `GET /questions/results` | `language=ko&slugs=…(50개씩)` | 전국 질문 266개 + 동네 미용실 질문 25개 응답 원문·엔티티·4주 셀 |

- **호출 43회:** 에디션 1 + 모델 1 + 지역 1 + 카테고리 1 + 업종 질문 32 + 질문 결과 7(전국 6덩이·동네 1덩이). 호출 간 2.15초(분당 30건 한도), `429/503`은 `Retry-After`로 최대 5회 재시도.
- **키:** `scripts/fetch_genrank.py`의 `api_get()`가 `os.environ["GENRANK_API_KEY"]`만 읽습니다(파일 88–90행). 저장소·화면·스냅샷·로그 어디에도 키를 쓰지 않으며, `scripts/check_site.py`가 매 빌드 `grk_…`/`GENRANK_API_KEY=…` 패턴 0건을 검사합니다.
- **저장·갱신:** 응답은 `GENRANK_CACHE_DIR`(기본 `/tmp/genrank_dongne_cache`)에 sha1 파일명으로 캐시하고, 새 측정 주가 나오면 `--fresh`로 다시 읽습니다. 주간 갱신은 `scripts/update-dongne.yml` 템플릿(루트 `.github/workflows/`에 복사해 쓰는 GitHub Actions 정의 — 월요일 07:00 KST, Secret `GENRANK_API_KEY`) + `scripts/refresh_week.sh`(cron 등록용) + `crontab.example`.
- **화면에 단 GenRank.com 링크:** 홈 HTML에 질문·업종·브랜드 원문 링크 **40개**(질문 26 · 업종 11 · 브랜드 3) — 전/후 질문 원문·대표 3곳 브랜드·발견 5건 근거·동네 이름 사전 25행 ‘질문’·되묻기 대장 11행 ‘업종’. 동네 페이지마다 질문 1 + 가게 12 + 업종 1, 질문 페이지마다 질문 1 + 가게 12 + 업종 1.
- **원문·집계 파일:** `data/fetched.json`(다듬은 응답 원문·질문·지역 84) → `scripts/compute.py` → `data/snapshot.json`(발견·업종·지역)·`data/regional.json`(동네×미용실)·`data/regions_index.json`(브라우저 색인).

## 4. 계산법

### 되묻기 판정 — `scripts/fetch_genrank.py` `_is_askback()` (151행)
다음 **셋을 모두** 만족하면 이 서비스가 ‘되묻기’로 셉니다. ① 이름을 댄 가게 0곳(`entities` 비어 있음) ② 응답 원문 260자 미만 ③ “어느 지역/동네/도시·어디서·알려주시면·예산·차종·날짜 알려” 같은 조건 요청 표현. **GenRank.com이 붙인 값이 아니라 이 서비스의 계산**입니다.

### ‘가장 많이 불린 곳’ — `scripts/compute.py`
`GET /questions/{slug}/results`의 `cells_4w.cells`에서 현재 6개 AI 모델의 `mentions`(최근 4주 2026-11-29~12-20)를 가게별로 더해 많은 순, 같으면 `mean_rank` 평균이 낮은 순, 그다음 이름순. ‘6곳 중 n곳’은 `mentions > 0`인 현재 6개 모델 수입니다. **GenRank.com 공식 점수·순위가 아니며**, 공식 점수·AI별 답변·인용 출처는 각 질문·가게에서 링크한 GenRank.com 페이지에 있습니다. 품질·가격의 순위가 아닙니다.

## 5. 실행 방법

```bash
pip install -r dongne-hanmadi/requirements.txt     # jinja2, pillow
# 1) 수집 — 환경변수 키만 사용 (API 응답 → data/fetched.json)
GENRANK_API_KEY=... python3 dongne-hanmadi/scripts/fetch_genrank.py --fresh
# 2) 집계 — 발견·스냅샷·지역 색인
python3 dongne-hanmadi/scripts/compute.py
# 3) 정적 320쪽 + OG 320장 + sitemap
python3 dongne-hanmadi/scripts/build_site.py
# 4) 점검 — 링크 7,919개·meta·og·키 노출
python3 dongne-hanmadi/scripts/check_site.py
# 5) 미리보기
cd dongne-hanmadi && python3 -m http.server 8080
```
- 로컬 QA(Playwright, Chromium 라이브러리 필요): `python3 dongne-hanmadi/scripts/qa_playwright.py` — 결과는 아래 7절.
- 변경 없이 바로 볼 때는 `data/*.json`과 생성된 HTML이 저장소에 들어 있어 위 1) 없이 5)만으로 열립니다. (`data/fetched.json` 1.2MB — GenRank.com API v2 응답을 다듬어 저장한 것)

## 6. 디자인과 만듦새 — 화면·반응형 근거

- **첫 HTML 안에 핵심 토큰 CSS**: `templates/base.html`의 `<style id="tokens">`에 색·글꼴 토큰(`:root`), 히어로 `clamp(42px,8vw,86px)`, `.ba-grid` 880px 2열, `.findings li` 720px, `.stat-row` 760px, `.btn`을 인라인으로 넣어 첫 HTML만 봐도 스타일 규칙이 보입니다. 전체 규칙은 `static/style.css`.
- **색·글꼴 토큰** (`static/style.css:3–17`): 종이 `#f3eee0`, 먹 `#1b1a16`, 괘선 `#cfc6af`, 도장 붉은색 `#b33a26`, 잉크 회색 `#4a463b`. 제목 Noto Serif KR(600/700/900) · 본문 Noto Sans KR(400/500/700) · 숫자 IBM Plex Mono. **그라데이션·그림자·둥근 카드·색 띠·이모지 0개** — 모든 구획은 1px 괘선(`border-top/bottom: 1px solid var(--rule)`)과 여백으로만 나눕니다.
- **크기 규칙**: 히어로 `clamp(42px, 8vw, 86px)`(68행), 본문 16px/1.68, 섹션 제목 `clamp(23px, 3vw, 33px)`, 질문 인용 `clamp(21px, 2.5vw, 27px)`(104행), 상점 이름 19px, 표 14px. 여백: `.wrap` 최대 1080px·좌우 20px, 섹션 간 54px.
- **반응형**: 모바일 우선 단일 열 → `@media (min-width: 720px)` 동네 그리드 2열·발견 번호 56px 열(125·204행), `min-width: 760px` 수치 띠 4열(165행), `min-width: 820px` 동네 바꾸기 4열(196행), `min-width: 880px` 전/후 2열(99행), `min-width: 860px` 푸터 3열(239행), `max-width: 560px` 상점 행 2열·브랜드 부제 숨김(247행), `@media print`(256행), `prefers-reduced-motion`(22행). 넓은 표는 14행 `.table-scroll{overflow-x:auto}` 안에서만 가로 스크롤.
- **실측(Playwright, `scripts/qa_playwright.py`)**: 1280×900·390×844·360×780에서 문서 가로 넘침 `scrollWidth − clientWidth` **0px** (홈·동네·업종·질문·동네 목록·질문 대장·계산법), 콘솔 오류 0, 페이지 오류 0. 스크린샷은 저장소 `screenshots/`에 그대로: `desktop-home`, `desktop-beforeafter`, `desktop-findings`, `desktop-dict`, `desktop-tally`, `desktop-region`, `desktop-category`, `desktop-question`, `desktop-about`, `mobile-home`, `mobile-beforeafter`, `mobile-region`, `mobile-category`, `mobile-question`, `mobile-about`, `card-sample`(1080×1350 PNG). 같은 파일은 사이트 푸터 ‘화면 증거’에서도 열립니다.
- **문구**: 화면의 모든 숫자·문장은 이번 응답 계산값과 동네·가게 이름입니다. “AI 기반/한눈에/인사이트” 같은 빈말 없음.

## 7. 검증 결과 (2026-12-23 로컬 실행)

- `scripts/check_site.py`: html 321개(404 포함) · 내부 링크 **7,925개** 모두 존재 · 페이지마다 title·meta description·canonical·og:image 0건 빠짐 · noindex 0 · sitemap 320/320 파일 존재 · 첫 HTML 본문 400자 이상 · 키 패턴 0건 → **OK — no errors**
- `scripts/qa_playwright.py`: 콘솔 오류 0 · 1280/390/360 가로 넘침 0 · 동네 검색 `청량리`→`/d/seoul-dongdaemun/`(h1 “청량리 미용실 추천해 줘”) · 0건 검색 “이번 호에 없어요” 안내 · 위치(해운대 좌표)로 찾기→`/d/busan-haeundae/` · 복사 상태 문구 · 찜 토글 `aria-pressed=true` · 내 동네 저장(localStorage `seoul-dongdaemun`)·첫 화면 저장 줄 표시 · 공유 카드 PNG 156KB 내려받기 · `.ics` 내려받기 · **전화하기 전 30초** 3단계·이름 복사 2개 · `?sim=datafail`/`empty`/`slow` 문구 · 카운트다운 “다음 새 측정 2026-12-27 · D-4” → **QA OK**

### 빈 결과·느린 응답·오류 처리 (`static/app.js`)
- **동네 검색 0건**: `matchRegion()` → `setStatus("pick-status", "‘…’ 동네는 이번 호에 없어요. 이번 호 측정 동네 25곳: …")` (108행).
- **위치 확인이 늦을 때**: 클릭 즉시 “위치를 확인하는 중…”, **4초**가 지나면 “위치 확인이 늦어요. 직접 동네를 고르세요.”(131행). 권한 거부(코드 1)·확인 불가·시간 초과(코드 3) 각각 다른 문구(148–152행).
- **복사 실패**: “복사가 안 되면 길게 눌러 선택하세요.” + `#page-status` 안내(205행), `execCommand` 폴백.
- **공유 불가**: `navigator.share` 없으면 링크 복사를 시도하고, 실패하면 “주소창의 링크를 복사해 주세요.”
- **동네 목록 로드 실패**: `loadIndex()` — “동네 목록을 불러오지 못했어요. 새로고침하거나 아래 칩으로 골라 주세요.” (`datalist` 폴백, 그것도 없으면 이 문구)
- **API 오류(빌드 때)**: `fetch_genrank.py`가 `429/503`이면 `Retry-After`로 최대 5회 재시도, 실패하면 빌드를 멈추고 이전 호 스냅샷·페이지를 그대로 둠.
- **상태 시험**: `/?sim=datafail` · `/?sim=slow` · `/?sim=empty` — `/about/` 상태 절과 README에 같은 안내.
- **이번 호에 없는 주소**: `404.html` — “그 동네는 이번 호에 없어요” + 25개 동네 링크.
- **새 에디션**: `data-week-start`가 바뀌면 “새 에디션(… 측정)이 나왔어요.” 토스트.
- **JS 없이도** 모든 페이지의 동네·가게·질문·응답 내용은 정적 HTML에 들어 있음(첫 HTML 본문 검사 통과).

## 8. 한계·개인정보·출처

- 동네별 페이지는 **미용실 25개 동네**(서울 23개 구·해운대·분당)입니다. 다른 23개 업종은 전국 질문의 되묻기 기록과 질문별 6곳 응답만 있습니다. “○○ 미용실 추천해 줘”는 GenRank.com이 지역 질문으로 등록한 문장이며 이 서비스가 AI에게 새로 묻지 않습니다.
- 4주 창에는 측정 모델이 바뀐 흔적이 섞일 수 있어 집계는 현재 6개 모델만 셉니다. 응답이 없는 질문은 응답 수에서 빠집니다(질문 128개·응답 649개).
- 위치는 브라우저 안에서 가장 가까운 측정 동네를 고르는 데만 쓰고 서버로 보내지 않습니다. ‘내 동네로 저장’·‘찜’은 localStorage에만 남습니다. 추적·광고·쿠키 없음.
- 출처: **GenRank.com** API v2 (화면 곳곳에 출처·측정 주 표시, 데이터마다 GenRank 질문·카테고리·브랜드 링크). 지역 중심 좌표 © OpenStreetMap 기여자(ODbL, Nominatim). 글꼴 Noto Serif KR·Noto Sans KR·IBM Plex Mono(SIL OFL, Google Fonts). 지도 링크는 네이버 지도·카카오맵 검색으로 이동.
- GenRank.com과 제휴하거나 보증받은 서비스가 아니며, 품질·가격의 순위가 아닙니다.
