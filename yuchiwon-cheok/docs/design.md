# 유치원인 척 — 화면 규격과 실측 (`docs/design.md`)

## 색 (대비는 WCAG 2.x 상대휘도로 계산)
| 이름 | 값 | 쓰는 곳 | 배경 `#f3eee0` 위 대비 |
|---|---|---|---|
| 종이 | `#f3eee0` | 본문 바탕 | — |
| 먹 | `#1b1a16` | 제목·본문 | **15.02 : 1** |
| 잉크 회색 | `#4a463b` | 보조 문단·표 본문 | **8.12 : 1** |
| 흐린 회색 | `#6e6859` | 캡션·측정 주 | **4.78 : 1** |
| 도장 붉은색 | `#b33a26` | 판정 도장·강조·버튼 hover | **5.10 : 1** |
| 괘선 | `#cfc6af` | 1px 구분선 | 장식 |

그라데이션 0 · 그림자 0 · 둥근 카드 0 · 색 띠 카드 0 · 이모지 0 · 유리 효과 0. 구획은 `border-top/bottom: 1px solid var(--rule)` 와 여백으로만 나눕니다. 토큰은 `static/style.css:3–17`과 첫 HTML의 `<style id="tokens">`에 함께 있습니다.

## 글꼴과 크기
- 제목: Noto Serif KR 600/700/900 · 본문: Noto Sans KR 400/500/700 · 숫자: IBM Plex Mono 400/500 (Google Fonts, SIL OFL 1.1)
- 본문 16px / line-height 1.68 / `word-break: keep-all`
- 히어로 h1 `clamp(42px, 8vw, 86px)` (900, -0.04em) · 서브 `clamp(24px, 4.4vw, 46px)` · 페이지 h1 `clamp(30px, 5.2vw, 56px)`
- 섹션 h2 `clamp(23px, 3vw, 33px)` · 환불 금액 `clamp(34px, 6vw, 54px)` · 표 14px · 캡션 12.5px
- 판정 도장 `.stamp`: Serif 900, 2.5px 테두리, -2deg 회전 — 화면의 중심 표식

## 여백과 폭
- `.wrap`: 최대 1080px, 좌우 20px · 섹션 간 54px · 히어로 위 52px
- 판정 패널: 왼쪽 4px 도장 색 띠 + 1px 괘선(`.verdict-panel`) · 표 셀: 위아래 8px·오른쪽 12px
- 표는 `.table-scroll` 안에서만 가로 스크롤 (문서 가로 넘침 없음)

## 반응형 (모바일 우선)
| 조건 | 바뀌는 것 |
|---|---|
| 기본 | 1열. `.name-grid` 1열, `.field-row` 1열 |
| `min-width: 720px` | 이름 그리드 2열 · 발견 번호 56px 열 · 질문 meta 가로 배치 |
| `min-width: 760px` | 수치 띠 4열 (`repeat(4, 1fr)`) |
| `min-width: 820px` | 목록 4열 |
| `min-width: 860px` | 푸터 3열 |
| `min-width: 880px` | 대조 2열 (`1fr 1fr`, 간격 44px) |
| `max-width: 560px` | 브랜드 부제 숨김 · 상점 행 2열 · 수치 26px |
| `@media print` | 머리·꼬리·버튼 숨김, 흰 바탕 |
| `prefers-reduced-motion` | 부드러운 스크롤 끔 |

## 상태 (화면 문구)
- 빈 입력: “이름을 넣어 주세요.”
- 검색 중: “찾는 중…” → **1.2초** 지나면 “생각보다 오래 걸리고 있어요 — 이름 목록을 불러오는 중입니다…”
- 0건: 규칙 판정 + “AI가 댄 이름 350개에는 없지만, 이름 규칙으로 판정했습니다.”
- 목록 실패: “이름 목록을 불러오지 못했어요. 새로고침하거나 이름을 직접 넣어 확인해 주세요.”
- 환불 입력 오류: “월 교습비·전체 개월·지난 개월·이번 달 비율을 다시 넣어 주세요(지난 개월은 전체보다 작아야 합니다).”
- 시험용 주소: `?sim=empty` · `?sim=datafail` · `?sim=error` · `?sim=slow`

## 실측 (Playwright `scripts/qa_playwright.py`)
- 뷰포트 1280×900 · 390×844 · 360×780에서 문서 가로 넘침 `scrollWidth − clientWidth = 0px` (홈·이름·목록·질문·환불·근거)
- 콘솔 오류 0 · 페이지 오류 0
- 상호작용: `폴리어학원`→“학원입니다” · `RISE 영어유치원`→“유치원이 아닙니다” · `없는이름xyz`→“확인 필요” · `폴리어학원`(slow 3.2초)→느린 응답 문구 뒤 판정 · 내 목록 담기→첫 화면에 표시 · .ics 내려받기 · 이름 거르기 350→5 · 환불 6,000,000·25%→4,000,000원 · 60%→0원 · 월 900,000·6개월·2개월 지남·40%→3,150,000원
- 스크린샷: `screenshots/desktop-home.png`, `desktop-check-yuchiwon.png`, `desktop-name.png`, `desktop-contrast.png`, `desktop-refund.png`, `desktop-names.png`, `desktop-mylist.png`, `mobile-home.png`, `mobile-check.png`, `mobile-name.png`, `mobile-refund.png`, `mobile-names.png`, `mobile-question.png`, `mobile-about.png`
