# 🏆 GenRank 개발 트랙 출품작 — D-day 결정표 (먼저 읽어 주세요)

**D-day 결정표**는 이사·입주 날짜(또는 강아지를 데려오는 날)를 넣으면, 그날까지 정해야 할 살림 항목마다 **GenRank.com 한국어 지수(AI 6곳 추천 1~3위)**와 **“지금 정해도 되는지” 판정(확정·비교·보류)**, 그리고 이 서비스만 계산하는 **세 가지 신호(6개 AI 합의율 · 10주 변동성 · 출처 집중도)**를 D-day 일정표로 채워 주는 **결정 시점 판정기**입니다.
여는 순간: **이사 3주 전 일요일 밤**, 입주 청소·인터넷 설치처럼 예약이 먼저 마감되는 항목 앞에서 “지금 1위를 골라도 되는지” 확인할 때 / 강아지를 데려오기로 한 **금요일 저녁**, 첫 사료·배변패드부터 살 때.

- **배포 주소(로그인 없음):** https://konenne00-debug.github.io/konenne-toolkit/dday-decision/
- **작품 폴더:** [`dday-decision/`](./dday-decision/) — 상세 문서 [dday-decision/README.md](./dday-decision/README.md) · 시연 영상 https://youtu.be/7c0PvTaczeo
- **데이터:** 출처: GenRank.com 한국어 지수 **2026년 52주차** (2026-12-20 측정 · 방법론 v7.2) · 실행 상태 `completed`(2026-12-20 01:32 KST) · 스냅샷 갱신 2026-12-22 13:51 KST · 사용 API 9개 엔드포인트 · 180회 호출

![데스크톱 홈](./dday-decision/screenshots/desktop-home.png)

| 모바일 홈 (390px) | 데스크톱 품목 근거 페이지 | 모바일 품목 페이지 (390px) |
|---|---|---|
| ![모바일 홈](./dday-decision/screenshots/mobile-home.png) | ![데스크톱 품목 페이지](./dday-decision/screenshots/desktop-item.png) | ![모바일 품목 페이지](./dday-decision/screenshots/mobile-item.png) |

- 위 스크린샷은 배포본을 **1440×900(PC)·390×844(모바일)** 으로 캡처한 저장소 내 파일입니다: `dday-decision/screenshots/desktop-home.png` · `mobile-home.png` · `desktop-item.png` · `mobile-item.png` (사이트 푸터에서도 “화면 증거” 링크로 연결). 모바일 390px에서 가로 넘침 0(`scrollWidth == clientWidth`), 타임라인 1열, 판정·신호 칩이 항목 아래에 붙습니다.

## 실행 방법

```bash
# 1) 정적으로 바로 열기 (빌드·서버·API 키 불필요)
cd dday-decision && python3 -m http.server 8080      # → http://localhost:8080/
#    배포본: https://konenne00-debug.github.io/konenne-toolkit/dday-decision/

# 2) 데이터 새로 받기 — 실제 GenRank.com API v2 호출 코드 (키는 환경변수로만, 저장소·화면에 0건)
pip install -r dday-decision/requirements.txt
GENRANK_API_KEY="발급받은_키" python3 dday-decision/scripts/fetch_genrank.py --fresh   # → dday-decision/data/snapshot.json
python3 dday-decision/scripts/build_site.py --out dday-decision                        # 정적 31쪽 다시 생성
python3 dday-decision/scripts/check_site.py --out dday-decision                        # 키 패턴 0건·메타·og·sitemap 점검

# 3) 주간 자동 갱신: dday-decision/.github/workflows/update-dday-genrank.yml — 매주 월요일 07:00 KST
#    (저장소 루트 .github/workflows/ 로 두면 활성화 · Secrets: GENRANK_API_KEY)
```

## 사용한 GenRank.com API v2 경로 (빌드 타임 GET · language=ko · Bearer $GENRANK_API_KEY)

| 엔드포인트 | 호출 | 어디에 썼나 |
|---|---|---|
| `GET /runs` | 1 | 최신 **완료된** 한국어 에디션 주차·실행 상태(`completed`)·완료 시각 확인 |
| `GET /models` | 1 | 패널 6개 AI 서비스·가중치 |
| `GET /categories` | 1 | 카테고리 이름·질문/브랜드 수 |
| `GET /categories/{key}/rankings` | 26 | 공식 카테고리 순위·점수·지난주 순위 (결정표 1~3위, 근거 페이지 Top 10) |
| `GET /categories/{key}/history` | 26 | 주별 순위 기록 → 1위 연속 주수, **10주 변동성·급상승/하락** |
| `GET /categories/{key}/matrix` | 26 | 6개 AI 서비스 4주 언급 횟수 → **6개 AI 합의율·이견 경고** |
| `GET /categories/{key}/citations` | 26 | 인용 도메인·출처 유형 → **출처 집중도** |
| `GET /categories/{key}/questions` | 26 | 카테고리 질문 목록 |
| `GET /questions/{slug}/results` | 47 | 이번 주 AI별 실제 답변·최근 4주 언급·인용 URL |

- **호출 코드:** `dday-decision/scripts/fetch_genrank.py` + `genrank_client.py` (2.05초 간격, 429/503 `Retry-After` 재시도 4회, 디스크 캐시, 호출 수 기록). API 키는 환경변수로만 읽고 코드·화면·스냅샷 어디에도 없습니다.
- **스냅샷:** `dday-decision/data/snapshot.json`(934KB) — `meta`에 실행 주차(`week_code` 2026-52)·`run_status`·완료/갱신 시각·**엔드포인트 ledger(9개, 호출 수)** 기록. 화면 상단 배지에 표시되고 펼치면 표가 나옵니다.
- **화면 연결:** 모든 항목 행과 근거 26쪽에 측정 주(2026년 52주차)와 그 데이터가 나온 GenRank.com 카테고리(`/ko-kr/c/{key}`)·브랜드(`/ko-kr/e/{slug}`)·질문(`/ko-kr/q/{slug}`)·에디션(`/ko-kr/w/{code}/c/{key}`) 직링크.

## 이 서비스만 아는 세 가지 신호 (API 원본 응답에서 직접 계산)

1. **6개 AI 합의율·이견 경고** — `matrix`에서 6개 AI가 각각 가장 많이 언급한 브랜드가 공식 1위와 같은지 세어 합의율 계산. 3곳 이하면 ‘이견 경고’. (52주차: 평균 47% · 1개 만장일치 · 18개 경고 · 가장 갈린 곳 ‘조명’ 0/6)
2. **최근 10주 변동성·급상승/하락** — `history`의 1위 교체 횟수·3위권 새 진입·4주 순위 변화로 안정/보통/흔들림 판정. (52주차: 1위 교체 0회 3/26 · 이번 주 1위 교체 3개 · 최대 급상승 ‘닥터바이 아이즈 5.0’ 11위→2위)
3. **출처 집중도** — `citations`의 1위·상위 3개 도메인 인용 비중. (52주차: 상위 3개 평균 39% · 최다 ‘인터넷 및 IPTV’ 61%)

## 안정성·검색·폴백

- **오류 안내(화면):** 날짜 오류·빈 결과 문구, 데이터 파일 실패 시 폴백 패널([다시 불러오기]), 새 주차 미반영 시 상단 안내 띠, 갱신 스크립트의 429/503 재시도·실패 시 빌드 중단. 홈 하단 “데이터가 비었거나 늦게 올 때” 안내 블록에 전부 적어 두었습니다.
- **검색 노출:** 31쪽 개별 `title`·`meta description`·`canonical`·페이지별 `og:image`(1200×630)·JSON-LD(`WebApplication`/`WebPage`/`Dataset`)·`sitemap.xml`·`robots.txt`. 첫 HTML에 결정표·표·차트 포함(SSG).
- **판정 기준·신호 계산법·API 표:** https://konenne00-debug.github.io/konenne-toolkit/dday-decision/criteria/

---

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
