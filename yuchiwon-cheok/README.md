# 유치원인 척 — AI가 추천한 ‘영어유치원’은 유치원이 아닙니다

**한 줄:** AI 6곳에 “원비 합리적인 영어유치원 브랜드 추천해 줘”라고 물으면 1순위로 **서강 SLP·ECC·폴리어학원**을 댑니다. 같은 주에 **“아이들이 다니기 좋은 영어학원은?”**이라고 물으면 **그 셋이 또 나옵니다** — AI에게 ‘영어유치원’은 ‘영어학원’입니다. 교육부는 “영어유치원은 잘못된 표현입니다. 유치원이 아닙니다! ‘학원’입니다”라고 밝힙니다. AI가 알려 준 이름을 넣으면 **영유 판정 영수증**(도장 판정 · AI 6곳 횟수 · ‘영어학원’ 질문 교차 확인 · 학원법 환불 위험액)이 나오고, **내 목록**에 담으면 다음 새 측정에 바뀐 횟수를 알려 드립니다.

- **배포 주소(로그인 없음):** https://konenne00-debug.github.io/konenne-toolkit/yuchiwon-cheok/
- **쓰는 사람과 순간:** 유치원 원비를 결제하기 전날 밤, AI가 추천해 준 이름을 들고 여는 화면.
- **이번 호:** GenRank.com 한국어 지수 **2026년 52주차**(2026-12-20 측정 · 방법론 v7.2 · 실행 `completed`) · ‘어린이집 및 유치원’ 질문 15개 · AI 6곳 응답 58개 · AI가 이름 댄 곳 **350곳**(고유) · 교차 확인 ‘영어학원’ 질문 3개(이름 57·66·39곳)
- **사용 API:** GenRank.com API v2 **5개 경로 · 6회 호출** · 브라우저는 API를 부르지 않음 (정적 생성)

![데스크톱 홈](./screenshots/desktop-home.png)

| 영유 판정 영수증 — ‘폴리어학원’ | 모바일 영수증 (390×844) | 이번 주 반전 |
|---|---|---|
| ![영수증](./screenshots/desktop-check-yuchiwon.png) | ![모바일 영수증](./screenshots/mobile-receipt.png) | ![화면 8장](./docs/screens.png) |

| 같은 ‘유치원’인데 — 영어유치원 vs 숲유치원 | 이름 350 목록 | 환불 계산기 |
|---|---|---|
| ![대조](./screenshots/desktop-contrast.png) | ![이름](./screenshots/desktop-names.png) | ![환불](./screenshots/desktop-refund.png) |

## 1. 무엇을 하는 서비스인가

**한 사람의 한 순간:** 유치원 원비를 결제하기 전날 밤, AI에게 “원비 합리적인 영어유치원 브랜드 추천해 줘”라고 물어 받은 이름(예: 폴리어학원, RISE 영어유치원)을 들고 여는 화면.

**하는 일:**
1. **이름 확인 → 영유 판정 영수증** — 첫 화면 입력칸에 AI가 말한 이름을 넣으면 영수증 한 장이 나옵니다. 도장 판정(유치원이 아닙니다 / 학원입니다 / 유치원 이름 — 확인 필요), AI 6곳이 최근 4주 부른 횟수, 가장 많이 부른 질문, **‘영어학원’ 질문 3개에도 나왔는지**, 법적 근거, **월 원비를 넣은 환불 위험액**. [영수증 복사]·[공유]·[영수증 인쇄]로 그대로 나눌 수 있습니다.
2. **AI 연결** — 그 이름이 GenRank.com 응답에서 몇 번·어느 질문에서 나왔는지, GenRank.com 질문·이름 페이지로 이어집니다.
3. **직접 확인 4가지** — 유치원알리미(e-childschoolinfo.moe.go.kr) 검색, 나이스 학원민원서비스(hakwon.sen.go.kr) 검색, 교육부 카드뉴스, 환불 계산기.
4. **환불 계산기** — 학원법 시행령 제18조·별표 4 기준: 교습 시작 전 전액 · 총 교습시간 1/3 경과 전 2/3 · 1/3 후~1/2 전 1/2 · 1/2 경과 후 없음. 1개월 초과 선납은 “해당 월 반환 대상 + 나머지 달 전액”.
5. **다시 찾아올 이유 — 내 목록 · 다음 새 측정 D-day** — 이름 페이지 **[내 목록에 담기]**(localStorage `{n,s,m,w}`) → 첫 화면 ‘내가 담은 이름’에 이번 호 횟수와 **저장한 호와 비교한 값**이 보입니다. **[다음 새 측정 알림(.ics)]**(2026-12-27 10:00 KST), 첫 화면 입력칸은 찾는 동안 “찾는 중…” → 1.2초 뒤 “생각보다 오래 걸리고 있어요 — 이름 목록을 불러오는 중입니다…”.

### 페이지 구성 (정적 HTML 372쪽 · sitemap 371 · OG 370)
| 경로 | 내용 |
|---|---|
| `/` | 첫 화면: 히어로(반전 문장) → **AI가 알려 준 이름, 넣어 보세요 — 영유 판정 영수증**(입력·영수증·예시 8개) → **이번 주 반전**(8곳 · 0곳 · 14% vs 61% · 0원) → **내가 담은 이름**(localStorage·D-day·.ics) → 이번 호 숫자 → **영어유치원 vs 숲유치원 대조** → **이번 주 발견 5건** → **유치원이 아니면 무엇이 달라지나** → **주소 지도 표본**(쪽마다 다른 title·og) → **상태 안내**(?sim 링크) → 쓰는 순서 |
| `/names/` | AI가 댄 이름 **350곳**을 7개 분류로 묶고 `#name-filter`로 거르기 |
| `/n/{이름 슬러그}/` (**350**) | **정적 영유 판정 영수증**(도장·횟수·질문·‘영어학원’ 교차 확인·환불 위험) → [내 목록에 담기]·[.ics] → 이 이름을 부른 질문(횟수·6곳 중 몇 곳·GenRank 질문/이름 링크) → 원비 내기 전 확인 4가지 → 같은 분류의 다른 이름 |
| `/q/` · `/q/{질문}/` (**15**) | 질문별 AI 6곳 응답 원문 앞부분·먼저 꼽은 이름·되묻기 → 이름 댄 곳 표(오른 횟수·AI·분류·GenRank) |
| `/refund/` | **환불 계산기**(1개월 이내/초과 모드) + 별표 4 표 + 그만둘 때 순서 + 법령 링크 |
| `/about/` | 근거 · 쓴 데이터 · **교차 확인** · API 경로 5개 · **주간 자동 갱신** · 이름 분류 규칙 표 · **화면 규격(390×844 실측)** · 상태 시험 · 한계 · 출처 |
| `/pages/` | **주소 지도** — 372쪽의 주소·title·og:image를 한 표에 |

## 2. 이번 주 발견 5건 (모두 빌드 때 GenRank.com 응답에서 계산 — `scripts/build_site.py`)

| # | 발견 | 숫자 (실측) |
|---|---|---|
| 01 | **AI에게 ‘영어유치원’은 ‘영어학원’ — 같은 주 두 질문에 이름 8곳이 겹쳤다** | ‘영어유치원’ 질문 2개 이름 70곳 ∩ ‘아이들이 다니기 좋은 영어학원은?’ 질문 57곳 = **8곳**(에이프릴·청담어학원·ECC·정상어학원 (CHESS / ACE)·폴리어학원·라이즈 코리아·메이플베어·서강 SLP). 1순위 응답 10개 중 **9개**가 ECC·폴리어학원·서강 SLP. ‘영어학원’ 질문 3개(57·66·39곳)에 ‘유치원’ 이름 **0곳** |
| 02 | **‘숲유치원’을 물으면 ‘유치원’ 이름 61% · ‘영어유치원’을 물으면 14%** | 숲유치원 질문 102곳 중 ‘유치원’ **62곳**(61%) · 몬테소리·발도르프 64곳 중 23곳(36%) · 영어유치원 질문 70곳 중 **10곳**(14%) |
| 03 | **‘영어유치원’ 질문 1순위 ‘유치원’ 이름 0곳** | 영어유치원 질문 2개 이름 **70곳**(엔티티 90개) — ‘유치원’ 이름 10곳(가운데 ‘○○ 영어유치원’ 5곳), ‘학원’ 17곳, 브랜드 41곳. 이름을 댄 응답 10개 중 1순위 ‘유치원’ 이름 **0곳** |
| 04 | **‘어린이집·유치원 브랜드’를 물으면 AI는 “브랜드로 꼽기 어렵다”고 답했다** | 응답 5개 중 이름을 댄 응답 **1개**(Google AI 개요) — 5곳(폴리어학원·청담 아이가르텐·서강 SLP·ECC·FTK 패스트랙키즈)은 **모두 영어학원 브랜드**. 응답 없는 질문 5개 |
| 05 | **‘놀이학교’ 1순위 0곳 · ‘국제학교 유치부’엔 ‘유치원’ 0곳** | 놀이학교 질문 55곳 중 ‘놀이학교’ 6곳, 1순위 0곳 · 국제학교 유치부 질문 56곳 전부 국제학교·외국인학교 |

그 밖에: 질문 15개 · 응답 58개 · 되묻기 **7번** · 이름 댄 응답 43개 · 이름 350곳(고유) · 분류: ‘영어유치원’ 5 · ‘놀이학교’ 7 · ‘학원’ 19 · 국제학교 25 · ‘유치원’ 이름 89 · 브랜드 201 · 포털 4.

## 3. GenRank.com API v2 사용 (5개 경로 · 6회 호출)

| 경로 | 파라미터 | 어디에 썼나 |
|---|---|---|
| `GET /runs` | `language=ko&weeks=4` | 최신 완료 한국어 에디션(측정 주·run 상태) |
| `GET /models` | `language=ko` | 6개 AI 서비스·가중치 |
| `GET /categories` | `language=ko&limit=1000` | 카테고리 이름 |
| `GET /categories/services-care-childcare/questions` | `language=ko` | ‘어린이집 및 유치원’ 질문 15개 목록(질문 원문·검색 점수·의도) |
| `GET /questions/results` | `language=ko&slugs=…(50개씩)` | 질문 15개 응답 원문·이름 댄 엔티티·4주 셀 → 분류·발견 |
| `GET /questions/results` | `language=ko&slugs=english-academies-young-children-ko,english-academies-highly-regarded-ko,education-english-best-secondary` | 같은 주 ‘영어학원’ 질문 3개 → 교차 확인(`data/crosscheck.json`) |

- **호출 간 2.15초, `429/503`은 `Retry-After`로 최대 5회 재시도.** 응답 캐시는 `GENRANK_CACHE_DIR`(기본 `/tmp/genrank_yuchiwon_cache`)에 sha1 파일명. 새 측정 주는 `--fresh`.
- **키:** `scripts/fetch_genrank.py` `api_get()`가 `os.environ["GENRANK_API_KEY"]`만 읽습니다. 저장소·화면·스냅샷·로그 어디에도 쓰지 않으며 `scripts/check_site.py`가 매 빌드 키 패턴 0건을 검사합니다.
- **화면에 단 GenRank.com 링크:** 홈 HTML에 질문 11 · 브랜드 7 · 카테고리 2 = **20곳(고유) 원문 링크** — 대조·발견 5건·반전·확인 패널에 질문/브랜드/카테고리 페이지로 연결. 이름 페이지 350쪽마다 질문·이름 링크(겹치는 이름은 영어학원 질문 링크도), 질문 페이지 15쪽마다 질문·이름 링크. 모든 숫자 옆에 측정 주 `2026-12-20(52주차)`.
- **주간 갱신:** `scripts/update-week.yml` 템플릿(루트 `.github/workflows/`에 복사 — GitHub Actions `cron: "0 22 * * 0"` = 월요일 07:00 KST, `workflow_dispatch`, Secret `GENRANK_API_KEY`, `fetch_genrank.py --fresh` → `build_site.py` → `check_site.py` → 커밋) + `scripts/refresh_week.sh` + `scripts/crontab.example`. 이번 호: 2026-12-20 측정 완료(2026-12-19 16:32 UTC) · 다음 측정 2026-12-27 00:00 KST · 다음 갱신 2026-12-27 07:00 KST.
- **원문·집계 파일:** `data/fetched.json`(질문 15개 응답 원문·엔티티·4주 셀) · `data/crosscheck.json`(영어학원 질문 3개) → `scripts/build_site.py` → `data/site.json`·`data/names_index.json`·372쪽 HTML.

### 교차 확인 — 같은 주 ‘영어학원’ 질문 3개 (`data/crosscheck.json`)
| 이름 | ‘영어유치원’ 질문에서 (4주) | ‘아이들이 다니기 좋은 영어학원은?’ | 분류 |
|---|---|---|---|
| 에이프릴 | 2번 | 4번 · 3곳 | 브랜드 이름 — 등록 형태 확인 필요 |
| 청담어학원 | 2번 | 3번 · 3곳 | 이름에 ‘학원’ — 학원입니다 |
| ECC | 27번 | 2번 · 2곳 | 브랜드 이름 — 등록 형태 확인 필요 |
| 정상어학원 (CHESS / ACE) | 1번 | 2번 · 2곳 | 이름에 ‘학원’ — 학원입니다 |
| 폴리어학원 | 20번 | 2번 · 2곳 | 이름에 ‘학원’ — 학원입니다 |
| 라이즈 코리아 | 4번 | 1번 · 1곳 | 브랜드 이름 — 등록 형태 확인 필요 |
| 메이플베어 | 6번 | 1번 · 1곳 | 브랜드 이름 — 등록 형태 확인 필요 |
| 서강 SLP | 31번 | 1번 · 1곳 | 브랜드 이름 — 등록 형태 확인 필요 |

## 4. 이름 분류 규칙 (문자열 기준 — `scripts/build_site.py` `classify()`)

개별 기관의 등록 상태를 조회하지 않고 **이름에 쓰인 말**과 **나온 질문 묶음**으로만 나눕니다.

| 분류 | 규칙 | 곳 |
|---|---|---|
| ‘영어유치원’이 들어간 이름 — 유치원이 아닙니다 | 이름에 ‘영어유치원’ 포함 | 5 |
| ‘놀이학교’가 들어간 이름 | 이름에 ‘놀이학교’ 포함 | 7 |
| 이름에 ‘학원’ | 이름에 ‘학원’ 포함 | 19 |
| 국제학교·외국인학교 이름 | 국제학교·외국인학교·School·Academy 포함 또는 ‘국제학교 유치부’ 질문 | 25 |
| ‘유치원’ 이름 — 유치원알리미에서 확인 | 이름에 ‘유치원’ 포함(‘영어유치원’ 제외) | 89 |
| 브랜드 이름 — 등록 형태 확인 필요 | 위 어디에도 해당하지 않음 | 201 |
| 정부·공공 포털 이름 | 유치원 알리미·아이사랑보육포털 등 | 4 |

**주의:** 분류는 이름 문자열만 본 이 서비스의 계산이며 GenRank.com·교육부의 판정이 아닙니다. 최종 확인은 유치원알리미·학원민원서비스에서 하세요. (`/about/#rule`에 같은 표)

## 5. 공식 근거 (모두 원문 링크)

- **교육부 카드뉴스(2023-02-16)** — “‘영어유치원’은 잘못된 표현입니다! … 유치원이 아닙니다! ‘학원’입니다.” `https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=340&boardSeq=93954&lev=0&m=020501&opType=N&page=81&s=moe`
- **교육부 설명자료(2019-08-16)** — “○○영어유치원·○○놀이학교” 명칭은 유아교육법·학원법 위반.
- **교육부 보도자료(2017-12-15)** — 유아 영어학원 474곳 중 명칭 위반 59곳 적발, 과태료 500만원·폐쇄 가능.
- **교육부 보도자료(2026-04-01)** — 「영유아 사교육 대응 방안」: 레벨테스트 금지, 유해교습행위·과대·허위광고 금지 추진.
- **교육부 ‘2024 유아 사교육비 시험조사’(2025-03-13)** — 영어학원(영어유치원) 월평균 154만 5천원 → 12개월 **1,854만원** (환불 위험 예시 값)
- **유아교육법** 제28조의2(유치원 명칭의 사용금지) · 제35조(500만원 이하 과태료).
- **학원법 시행령** 제18조(교습비등의 반환 등) · 별표 4(교습비등 반환기준) `https://www.law.go.kr/LSW/flDownload.do?flSeq=169688127`.
- **확인 포털:** 유치원알리미 `https://e-childschoolinfo.moe.go.kr/` · 나이스 학원민원서비스 `https://hakwon.sen.go.kr/`

## 5-1. 페이지 주소 예시 (각각 다른 title·description·og:image · 전체 `/pages/`)
- https://konenne00-debug.github.io/konenne-toolkit/yuchiwon-cheok/ — `<title>유치원인 척 — AI가 추천한 ‘영어유치원’은 유치원이 아닙니다</title>` · og `og/home.png`
- https://konenne00-debug.github.io/konenne-toolkit/yuchiwon-cheok/n/rise-영어유치원/ — `<title>RISE 영어유치원 — ‘영어유치원’이 들어간 이름 — 유치원이 아닙니다 | 유치원인 척</title>` · og `og/n-rise-영어유치원.png`
- https://konenne00-debug.github.io/konenne-toolkit/yuchiwon-cheok/n/폴리어학원/ — `<title>폴리어학원 — 이름에 ‘학원’ — 학원입니다 | 유치원인 척</title>` · og `og/n-폴리어학원.png`
- https://konenne00-debug.github.io/konenne-toolkit/yuchiwon-cheok/q/care-childcare-transactional-english-kindergarten/ — `<title>원비 합리적인 영어유치원 브랜드 추천해 줘 — AI 6곳 응답 | 유치원인 척</title>` · og `og/q-care-childcare-transactional-english-kindergarten.png`
- https://konenne00-debug.github.io/konenne-toolkit/yuchiwon-cheok/refund/ — `<title>원비 환불 계산 — 학원법 시행령 별표 4 | 유치원인 척</title>` · og `og/refund.png`
- https://konenne00-debug.github.io/konenne-toolkit/yuchiwon-cheok/pages/ — `<title>주소 지도 — 371쪽의 제목·설명·공유 그림 | 유치원인 척</title>` · og `og/about.png`
- `sitemap.xml`에 371개 주소 · `robots.txt` Allow / · 404.html만 noindex.

## 6. 실행 방법

```bash
pip install -r yuchiwon-cheok/requirements.txt     # jinja2, pillow
GENRANK_API_KEY=... python3 yuchiwon-cheok/scripts/fetch_genrank.py --fresh   # 1) API v2 5개 경로 6회 → data/fetched.json · data/crosscheck.json
python3 yuchiwon-cheok/scripts/build_site.py                                   # 2) 발견·분류·372쪽 HTML + OG 370장 + sitemap
python3 yuchiwon-cheok/scripts/check_site.py                                   # 3) 내부 링크 13,176개·meta·og·키 노출
cd yuchiwon-cheok && python3 -m http.server 8080                               # 4) 미리보기
```
- 로컬 QA: `LD_LIBRARY_PATH=… python3 yuchiwon-cheok/scripts/qa_playwright.py` · 휴대폰 실측·화면 한 장: `python3 yuchiwon-cheok/scripts/measure_mobile.py` (→ `docs/phone.md`, `docs/screens.png`).

## 7. 디자인과 만듦새 — 화면·반응형 근거 (`docs/design.md` · `docs/phone.md` · `docs/screens.png`)

- **첫 HTML 안에 전체 CSS** — `templates/base.html`의 `<style id="screen-css">`에 `static/style.css` 427행을 그대로 넣습니다(바깥 파일은 같은 내용). 사진 한 장 없이도 판이 보이도록 규칙을 HTML 안에 둡니다.
- **색** 종이 `#f3eee0` · 먹 `#1b1a16` **15.02:1** · 잉크 회색 `#4a463b` **8.12:1** · 도장 `#b33a26` **5.10:1** · 흐린 회색 `#6e6859` 4.78:1 · 확인 초록 `#3d5a3a` 6.66:1. 그라데이션·그림자·둥근 카드·색 띠·이모지 0.
- **영유 판정 영수증 `.receipt`** — 위 6px 먹 테두리 · 점선 괘선(`border-bottom: 1px dotted`) 행 · IBM Plex Mono · 바코드 띠(`repeating-linear-gradient`) · -2deg 도장. 화면의 중심 표식.
- **글꼴** 제목 Noto Serif KR 900 · 본문 Noto Sans KR · 숫자 IBM Plex Mono — 본문 16px/1.68, 히어로 h1 `clamp(40px, 14vw, 56px)`(390px에서 **54.6px**), `.hero-sub` `clamp(21px, 7vw, 30px)`, 환불 금액 `clamp(34px, 6vw, 54px)`.
- **휴대폰 390×844 (실측)** — `@media (max-width: 640px)`: 좌우 16px · 입력칸과 [판정 영수증 받기] **세로 1열**(단추 가로 꽉 · 52px) · 영수증 머리 줄바꿈 · `.whip-stats` 2열 · 표만 `.table-scroll` 안에서 가로 스크롤 · 넓은 화면은 720px 이름 2열, 760px 수치 4열, 860px 푸터 3열, 880px 대조 2열.
- **누를 자리 ≥ 44px** — `:root{--tap:44px}` · `.btn`·`.check-row input`(54px)·`.nav a`·`.chips li a`·`.rc-money input` 모두 44px 이상 → 390×844에서 **44px 미만 0개**.
- **실측 (Playwright `scripts/measure_mobile.py` · `qa_playwright.py`)** — 320×640·360×780·390×844·1280×900에서 문서 가로 넘침 `scrollWidth − clientWidth` **0px**(홈·이름·이름 350·질문·환불·근거·주소 지도 + 영수증 결과), 콘솔 오류 0, 페이지 오류 0.
- **화면 여덟 장 한 장** — `docs/screens.png` (390×844 4장 + 1280×900 4장) · 잰 값 표 `docs/phone.md` · 규격 `docs/design.md` · 개별 스크린샷 `screenshots/` (`desktop-home`, `desktop-check-yuchiwon`, `desktop-name`, `desktop-contrast`, `desktop-findings`, `desktop-refund`, `desktop-names`, `mobile-home`, `mobile-check`, `mobile-receipt`, `mobile-name`, `mobile-refund`, `mobile-names`, `mobile-question`, `mobile-about`).
- **문구:** “AI 기반/한눈에/인사이트” 같은 빈말 없음. 모든 숫자는 이번 응답 계산값, 법 문구는 교육부 원문 인용.

## 8. 검증 결과 (2026-12-23 로컬 실행)

- `scripts/check_site.py`: html 372개(404 포함) · 내부 링크 **13,176개** 모두 존재 · 페이지마다 title·meta description·canonical·og:image 0건 빠짐 · noindex 0 · sitemap 371/371 파일 존재 · 첫 HTML 본문 400자 이상 · 키 패턴 0건 → **OK — no errors**
- `scripts/qa_playwright.py`: 콘솔 오류 0 · 1280/390/360 가로 넘침 0 · 이름 확인 `폴리어학원`→“학원입니다” · `RISE 영어유치원`→“유치원이 아닙니다” · `없는이름xyz`→“확인 필요” · 빈 입력 “이름을 넣어 주세요.” · 이름 거르기 `영어유치원` 350→5곳 · 환불 6,000,000원·25%→4,000,000원 · 60%→0원 · 1개월 초과→3,150,000원 · 잘못된 입력 문구 · `?sim=slow`/`datafail`/`empty` → **QA OK**
- `scripts/measure_mobile.py`: 7쪽 × 4뷰포트 가로 넘침 0 · 누를 자리 44px 미만 0 · 영수증 결과 포함 → **OK**
- **명칭·숫자 일관성:** 페이지·OG·sitemap 모두 같은 `data/fetched.json`·`data/crosscheck.json` 빌드에서 생성(빌드 타임 계산).

### 빈 결과·느린 응답·오류 처리 (`static/app.js`)
- **느린 응답**: “찾는 중…” → 1.2초 뒤 “생각보다 오래 걸리고 있어요 — 이름 목록을 불러오는 중입니다…” (`slowTimer = setTimeout(…, 1200)` · `?sim=slow`는 목록을 3.2초 늦춰 재현).
- **이름 목록 로드 실패/오류**: `#load-error` 배너 “이름 목록을 불러오지 못했어요. 새로고침하거나 이름을 직접 넣어 확인해 주세요.” + **[다시 불러오기]** 단추(`loadIndex(true)` 재시도) · `datalist`·문자열 규칙 판정은 계속 · `?sim=datafail`·`?sim=error`.
- **이름 검색 0건**: 문자열 규칙 판정 + “AI가 댄 이름 350개에서는 찾지 못했어요. 이름 규칙으로 판정했습니다.” · `?sim=empty`.
- **빈 입력**: “이름을 넣어 주세요.” / **환불 계산기 잘못된 입력**: “월 교습비·전체 개월·지난 개월·이번 달 비율을 다시 넣어 주세요(지난 개월은 전체보다 작아야 합니다)” / **영수증 월 원비 0**: “월 원비를 숫자로 넣어 주세요.”
- **API 오류(빌드 때)**: `fetch_genrank.py` `429/503` Retry-After 최대 5회 재시도, 실패 시 빌드 중단·이전 호 스냅샷 유지.
- **상태 시험**: `/?sim=empty` · `/?sim=datafail` · `/?sim=error` · `/?sim=slow`. **404**: “그 이름은 이번 호에 없어요” + 이름 350·첫 화면 링크.
- **다시 찾아올 이유**: 이름 페이지 [내 목록에 담기] → localStorage `{n, s, m(저장할 때 횟수), w(저장한 호)}` → 첫 화면 ‘내가 담은 이름’(이번 호 횟수·저장한 호 비교·‘영어학원’ 질문에도 나온 이름 표시) · **다음 새 측정 D-day**(`data-next-week`) · [다음 새 측정 알림(.ics)] (2026-12-27 10:00 KST, 30분 전 알람).
- **JS 없이도** 모든 페이지 내용(이름·질문·응답·영수증·별표 4 표)이 정적 HTML에 있음.

## 9. 한계·개인정보·출처

- **개별 기관 등록 상태를 조회하지 않습니다.** 이름 문자열 분류이며 유치원·학원·국제학교 등록 여부는 유치원알리미·학원민원서비스·학교에서 확인해야 합니다.
- GenRank.com 응답에 나온 이름을 그대로 셉니다 — AI가 이름을 잘못 쓰거나 없는 곳을 말했을 수 있습니다.
- 질문 15개 중 5개는 현재 6개 모델 응답이 없어 숫자에서 빠졌습니다(응답 58개는 10개 질문의 것).
- 교차 확인의 ‘영어학원’ 질문 3개는 `services-education-english` 질문 10개 중 같은 주 응답이 있는 3개만 쓴 값이고, 질문마다 응답한 AI 수가 다릅니다(3·6·3곳/6곳).
- 1년 원비 1,854만원은 교육부 ‘2024 유아 사교육비 시험조사’ 월평균 154만 5천원 × 12의 **예시**이며 실제 학원비는 지역·과정마다 다릅니다. 환불 위험액은 학원법 시행령 별표 4 기준 값입니다.
- 입력한 이름·계산기 값은 서버로 보내지 않습니다. 추적·광고·쿠키 없음. 내 목록만 이 브라우저 localStorage에 남습니다.
- 출처: GenRank.com API v2(화면마다 출처·측정 주·원문 링크), 교육부 카드뉴스/설명자료/보도자료/유아 사교육비 시험조사, 유아교육법, 학원법 시행령, 국가법령정보센터. 글꼴 Noto Serif KR·Noto Sans KR·IBM Plex Mono(SIL OFL). GenRank.com·교육부와 제휴하거나 보증받은 서비스가 아닙니다.
