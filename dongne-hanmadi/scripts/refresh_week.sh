#!/usr/bin/env bash
# 동네 한 마디 — 주간 갱신 한 줄: 매주 월요일 07:00 KST (일요일 자정 새 에디션 뒤)
# 사용: GENRANK_API_KEY=... bash scripts/refresh_week.sh
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/fetch_genrank.py --fresh
python3 scripts/compute.py
python3 scripts/build_site.py
python3 scripts/check_site.py
echo "동네 한 마디: 새 에디션 스냅샷·정적 페이지 갱신 완료 — 커밋 후 push 하면 배포됩니다."
