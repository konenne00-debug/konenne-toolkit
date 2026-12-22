> 🏆 **GenRank 개발 트랙 출품작 — [D-day 결정표](./dday-decision/README.md)**: 이사·입주·강아지 첫 주 날짜를 넣으면 GenRank.com 한국어 지수(AI 추천 1~3위)와 “지금 정해도 되는지” 판정을 D-day 일정표로 채워 주는 서비스입니다.
> 배포: https://konenne00-debug.github.io/konenne-toolkit/dday-decision/ · GenRank.com API v2 호출 코드 `dday-decision/scripts/fetch_genrank.py` · 주간 자동 갱신 `.github/workflows/update-dday-genrank.yml`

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
