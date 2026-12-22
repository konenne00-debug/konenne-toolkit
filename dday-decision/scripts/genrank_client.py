"""GenRank.com API v2 client used only at build time.

The API key is read from the GENRANK_API_KEY environment variable and is never
written to disk, logged, or embedded in the built site.

Features
- polite rate limit (default 2.05 s between live requests; the hackathon key allows 30/min)
- response cache on disk (work/raw/cache) so a rebuild does not spend quota again
- retry with Retry-After on 429/503
- quota headers printed to stderr so the operator can see what is left
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://www.genrank.com/api/v2"
# Response cache lives outside the repository (override with GENRANK_CACHE_DIR).
DEFAULT_CACHE_DIR = os.environ.get("GENRANK_CACHE_DIR") or os.path.join(tempfile.gettempdir(), "genrank-dday-cache")


class GenRankError(RuntimeError):
    pass


class GenRankClient:
    def __init__(self, cache_dir: str | None = None, min_interval: float = 2.05, fresh: bool = False):
        self.key = os.environ.get("GENRANK_API_KEY", "")
        if not self.key:
            raise GenRankError(
                "GENRANK_API_KEY is not set. Add it to the build environment, for example: "
                "GENRANK_API_KEY=\"$GENRANK_API_KEY\" python3 scripts/fetch_genrank.py"
            )
        self.cache_dir = os.path.abspath(cache_dir or os.environ.get("GENRANK_CACHE_DIR") or DEFAULT_CACHE_DIR)
        os.makedirs(self.cache_dir, exist_ok=True)
        self.min_interval = min_interval
        self.fresh = fresh
        self._last_call = 0.0
        self.live_calls = 0
        self.cache_hits = 0
        self.calls: dict[str, int] = {}
        self.quota_headers: dict[str, str] = {}

    # ------------------------------------------------------------------ utils
    def _cache_path(self, path: str, params: dict[str, str]) -> str:
        q = urllib.parse.urlencode(sorted(params.items()))
        digest = hashlib.sha1(f"{path}?{q}".encode("utf-8")).hexdigest()[:16]
        safe = path.strip("/").replace("/", "__")
        return os.path.join(self.cache_dir, f"{safe}__{digest}.json")

    def _wait_for_slot(self) -> None:
        elapsed = time.time() - self._last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)

    # ------------------------------------------------------------------- get
    def get(self, path: str, params: dict[str, str], allow_cache: bool = True) -> dict:
        params = {k: str(v) for k, v in params.items() if v is not None}
        self.calls[path] = self.calls.get(path, 0) + 1
        cache_path = self._cache_path(path, params)
        if allow_cache and not self.fresh and os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as fh:
                self.cache_hits += 1
                return json.load(fh)

        url = f"{API_BASE}{path}?{urllib.parse.urlencode(params)}"
        last_err: Exception | None = None
        for attempt in range(4):
            self._wait_for_slot()
            req = urllib.request.Request(
                url,
                headers={
                    "Authorization": f"Bearer {self.key}",
                    "Accept": "application/json",
                    "User-Agent": "ddday-decision-build/1.0 (+https://github.com/konenne00-debug)",
                },
            )
            try:
                self._last_call = time.time()
                with urllib.request.urlopen(req, timeout=40) as resp:
                    body = resp.read().decode("utf-8")
                    for h in ("X-RateLimit-Remaining", "X-Quota-Remaining", "X-Quota-Month-Remaining"):
                        if resp.headers.get(h):
                            self.quota_headers[h] = resp.headers.get(h)
                    data = json.loads(body)
                    self.live_calls += 1
                    with open(cache_path, "w", encoding="utf-8") as fh:
                        json.dump(data, fh, ensure_ascii=False)
                    rem = self.quota_headers.get("X-Quota-Remaining", "?")
                    print(f"[api] 200 {path} {params} (day left: {rem})", file=sys.stderr)
                    return data
            except urllib.error.HTTPError as err:
                code = err.code
                retry_after = err.headers.get("Retry-After") if err.headers else None
                detail = ""
                try:
                    detail = err.read().decode("utf-8", "replace")[:300]
                except Exception:
                    pass
                last_err = GenRankError(f"HTTP {code} for {url}: {detail}")
                if code in (429, 503) or code >= 500:
                    wait = float(retry_after) if retry_after and retry_after.replace(".", "", 1).isdigit() else 5.0
                    wait = min(max(wait, 1.0), 70.0)
                    print(f"[api] {code} {path} — waiting {wait:.0f}s (attempt {attempt + 1})", file=sys.stderr)
                    time.sleep(wait + 0.5)
                    continue
                raise last_err from err
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
                last_err = GenRankError(f"Network error for {url}: {err}")
                print(f"[api] network error {path}: {err} — retrying", file=sys.stderr)
                time.sleep(3 * (attempt + 1))
        raise last_err if last_err else GenRankError(f"Failed to fetch {url}")

    def stats(self) -> str:
        return f"live calls: {self.live_calls}, cache hits: {self.cache_hits}"
