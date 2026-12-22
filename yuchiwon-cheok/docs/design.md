# 유치원인 척 — 화면 규격과 실측 (`docs/design.md`, v8.2)

화면 규격 전체는 `static/style.css`(427행)에 있고, 빌드할 때 `templates/base.html`의 `<style id="screen-css">`로 **첫 HTML 안에 그대로** 들어갑니다.
휴대폰에서 잰 값은 [`docs/phone.md`](phone.md), 화면 여덟 장은 [`docs/screens.png`](screens.png), 재는 코드는 `scripts/measure_mobile.py`.

## 색 (대비는 WCAG 2.x 상대휘도로 계산, 종이 `#f3eee0` 위)
| 이름 | 값 | 쓰는 곳 | 대비 |
|---|---|---|---|
| 종이 | `#f3eee0` | 본문 바탕 | — |
| 먹 | `#1b1a16` | 제목·본문·영수증 테두리 | **15.02 : 1** |
| 잉크 회색 | `#4a463b` | 보조 문단·표 본문 | **8.12 : 1** |
| 흐린 회색 | `#6e6859` | 캡션·측정 주 | **4.78 : 1** |
| 도장 붉은색 | `#b33a26` | 판정 도장·강조·버튼 hover | **5.10 : 1** |
| 확인 초록 | `#3d5a3a` | 유치원 이름 도장 | **6.66 : 1** |
| 괘선 | `#cfc6af` | 1px 구분선 | 장식 |
| 영수증 종이 | `#fbf8ef` | `.receipt` 바탕 | — |

그라데이션 0 · 그림자 0 · 둥근 카드 0 · 색 띠 카드 0 · 이모지 0 · 유리 효과 0. 구획은 `border-top/bottom: 1px solid var(--rule)` 와 여백으로만 나눕니다.

## 글꼴과 크기
- 제목: Noto Serif KR 900 · 본문: Noto Sans KR 400/500/700 · 숫자·영수증: IBM Plex Mono 400/500 (Google Fonts, SIL OFL 1.1)
- 본문 16px / line-height 1.68 / `word-break: keep-all`
- 히어로 h1 `clamp(42px, 8vw, 86px)` → 휴대폰(≤640px) `clamp(40px, 14vw, 56px)` (390px에서 **54.6px**) · 서브 `clamp(21px, 7vw, 30px)`
- 섹션 h2 `clamp(23px, 3vw, 33px)` · 반전 지표 숫자 `clamp(26px, 4.4vw, 40px)` · 환불 금액 `clamp(34px, 6vw, 54px)` · 영수증 `.receipt` 13.5px · 캡션 12.5px

## 영유 판정 영수증 `.receipt` — 이 서비스의 인쇄물 표식
- 위 **6px 먹 테두리**(`border-top: 6px solid var(--ink)`) · 1px 괘선 테두리 · 영수증 종이 `#fbf8ef`
- 머리 `.rc-head` — 제목 `영유 판정 영수증`(Serif 900 21px) + `제52호 · 2026-12-20 측정 · 출처 GenRank.com`(Mono 12px, 아래 2px 먹 괘선)
- 이름 `.rc-name`(Serif 700 `clamp(22px, 4vw, 28px)`) → 도장 `.stamp`(-2deg, 2.5px 테두리) → 이유
- 항목 `.rc-rows` — 점선 괘선(`1px dotted`) 행: AI 6곳이 부른 횟수(최근 4주) / 나온 질문·최대 AI / 가장 많이 부른 질문 / ‘영어학원’ 질문 3개에도 나왔나 / 법적 근거
- 환불 위험 `.rc-money` — 대시 테두리 상자, 월 원비 입력(`min-height: 44px`) → 1년 원비 · 1/3 경과 전 · 1/3~1/2 · 1/2 뒤 0원
- 바코드 띠 `.rc-bar` — `repeating-linear-gradient(90deg, …)` 24px
- 아래 [영수증 복사][공유][영수증 인쇄][이 이름 자세히][환불 계산기] · `@media print`에서 머리·꼬리·단추 숨김

## 여백과 폭
- `.wrap` 최대 1080px, 좌우 20px(휴대폰 16px) · 섹션 간 54px · 히어로 위 52px(휴대폰 30px)
- 반전 지표 `.whip-stats` — 휴대폰 2열(`1fr 1fr`) → 820px 이상 4열
- 표는 `.table-scroll` 안에서만 가로 스크롤 (문서 가로 넘침 0)

## 반응형 (모바일 우선)
| 조건 | 바뀌는 것 |
|---|---|
| 기본 | 1열. `.name-grid` 1열, `.field-row` 1열, `.check-row` 세로 1열 |
| `max-width: 640px` | 좌우 16px · h1 54.6px · `.check-row` 세로(단추 가로 꽉·52px) · `.rc-head` 줄바꿈 · `.rc-rows > div` 세로 · `.whip-stats` 2열 · `.table-scroll` 좌우 –16px |
| `min-width: 720px` | 이름 그리드 2열 · 발견 번호 56px 열 |
| `min-width: 760px` | 수치 띠 4열 |
| `min-width: 820px` | 반전 지표 4열 |
| `min-width: 860px` | 푸터 3열 |
| `min-width: 880px` | 대조 2열 (`1fr 1fr`, 간격 44px) |
| `min-width: 700px` | 환불 입력 2열 |
| `prefers-reduced-motion` | 도장·인장 회전과 부드러운 스크롤 끔 |
| `@media print` | 머리·꼬리·단추 숨김, 흰 바탕 |

## 누를 자리
- `:root{--tap:44px}` — `.btn`·`.nav a`·`.chips li a`·`.filter-row input`·`.field-row input`·`.rc-money input` 모두 44px 이상
- `.check-row input` 52px(휴대폰 54px) · `.check-row .btn` 휴대폰 52px · `touch-action: manipulation` · `-webkit-tap-highlight-color: transparent`

## 휴대폰 실측 (390×844 · `docs/phone.md`)
- 320×640 · 360×780 · 390×844 · 1280×900에서 가로 넘침 **0px** — 홈·이름·이름 350·질문·환불·근거·주소 지도 + 영수증 결과
- 390×844에서 누를 자리 44px 미만 **0개** (홈 15곳·이름 10곳·환불 14곳 등)
- computed style: `body` 16px · `h1` 54.6px · `.lead` 16px · `.receipt` 13.5px

## 상태 (화면 문구)
- 빈 입력: “이름을 넣어 주세요.”
- 검색 중: “찾는 중…” → **1.2초** 지나면 “생각보다 오래 걸리고 있어요 — 이름 목록을 불러오는 중입니다…”
- 0건: 규칙 판정 + “AI가 댄 이름 350개에서는 찾지 못했어요. 이름 규칙으로 판정했습니다.”
- 목록 실패: `#load-error` 배너 “이름 목록을 불러오지 못했어요. 새로고침하거나 이름을 직접 넣어 확인해 주세요.” + **[다시 불러오기]**
- 환불 입력 오류: “월 교습비·전체 개월·지난 개월·이번 달 비율을 다시 넣어 주세요(지난 개월은 전체보다 작아야 합니다).”
- 영수증 원비 0: “월 원비를 숫자로 넣어 주세요.”
- 시험용 주소: `?sim=empty` · `?sim=datafail` · `?sim=error` · `?sim=slow`

## 스크린샷
- `docs/screens.png` — 390×844 4장(홈·영수증·이름·환불) + 1280×900 4장(홈·영수증·이름·발견) 한 장
- `screenshots/`: `desktop-home`, `desktop-check`, `desktop-check-hagwon`, `desktop-check-yuchiwon`, `desktop-contrast`, `desktop-findings`, `desktop-name`, `desktop-names`, `desktop-question`, `desktop-questions`, `desktop-refund`, `desktop-about`, `desktop-mylist`, `mobile-home`, `mobile-check`, `mobile-receipt`, `mobile-name`, `mobile-refund`, `mobile-names`, `mobile-question`, `mobile-about`
