# 유치원인 척 v8.2 — 휴대폰 실측 (`docs/phone.md`)

`scripts/measure_mobile.py` 가 Playwright(Chromium)로 빌드한 정적 사이트를 열어 직접 잰 값입니다.
화면 여덟 장은 [`docs/screens.png`](screens.png) 한 장에 모았습니다.

## 가로 넘침 — `scrollWidth − clientWidth` (px, 0이면 옆으로 넘치지 않음)

| 쪽 | 390×844 (iPhone 12~15) | 360×780 (갤럭시) | 320×640 (최소) | 1280×900 (PC) |
|---|---|---|---|---|
| 홈 (`/`) | 0px | 0px | 0px | 0px |
| 이름 페이지 (`/n/rise-영어유치원/`) | 0px | 0px | 0px | 0px |
| 이름 350 (`/names/`) | 0px | 0px | 0px | 0px |
| 질문 (`/q/care-childcare-transactional-english-kindergarten/`) | 0px | 0px | 0px | 0px |
| 환불 계산기 (`/refund/`) | 0px | 0px | 0px | 0px |
| 근거 (`/about/`) | 0px | 0px | 0px | 0px |
| 주소 지도 (`/pages/`) | 0px | 0px | 0px | 0px |

## 누를 자리 높이 (버튼 · 입력 · 메뉴 · 칩) — 390×844

| 쪽 | 잰 자리 수 | 가장 작은 높이 | 44px 미만 |
|---|---|---|---|
| 홈 | 15 | 44px | 0개 |
| 이름 페이지 | 10 | 44px | 0개 |
| 이름 350 | 5 | 44px | 0개 |
| 질문 | 7 | 44px | 0개 |
| 환불 계산기 | 12 | 44px | 0개 |
| 근거 | 4 | 44px | 0개 |
| 주소 지도 | 4 | 44px | 0개 |
| 홈 · 영수증 결과 | 21 | 44px | 0개 |

- 주요 단추(`.btn`)·입력칸·메뉴(`.nav a`)·예시 칩(`.chips li a`)은 `min-height: 44px` 이상으로 정했습니다(`static/style.css` `:root{--tap:44px}`). 작은 것은 글 안의 인라인 링크·`copy-inline` 뿐입니다.

## 글자 크기 (390×844, computed style)

- 본문 `body` 16px · 히어로 `h1` 54.6px · 리드 `.lead` 16px · 영수증 `.receipt` 13.5px (영수증 결과를 띄운 뒤 잼)
- 반전 지표 `.whip-stats` 열: `172px 172px` (2열)

## 색 대비 (WCAG 2.x 상대휘도, 종이 `#f3eee0` 위)

| 글자 | 값 | 대비 |
|---|---|---|
| 먹 | `#1b1a16` | **15.02 : 1** |
| 잉크 회색 | `#4a463b` | **8.12 : 1** |
| 흐린 회색 | `#6e6859` | **4.78 : 1** |
| 도장 붉은색 | `#b33a26` | **5.10 : 1** |
| 확인 초록 | `#3d5a3a` | **6.66 : 1** |

## 반응형 규칙 (모바일 우선)

- 기본 1열 → `@media (min-width: 720px)` 이름 그리드 2열 · `760px` 수치 4열 · `860px` 푸터 3열 · `880px` 대조 2열
- `@media (max-width: 640px)`: 좌우 여백 16px · 입력칸과 [판정 영수증 받기] 세로 1열(단추 가로 꽉 · 52px) · 영수증 머리 줄바꿈 · 안쪽 여백 14px · 표만 `.table-scroll` 안에서 가로 스크롤 · `.whip-stats` 2열
- `prefers-reduced-motion`: 도장·인장 회전과 부드러운 스크롤 끔 · `@media print`: 머리·꼬리·단추 숨김
