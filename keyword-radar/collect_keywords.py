#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""빈집 키워드 레이더 — 네이버 무료 API 데이터 수집 스크립트.

흐름
  1) 네이버 검색광고 '키워드도구'(keywordstool)  → 월 검색량(PC + 모바일)과 연관 키워드
  2) 블로그 검색 API                              → 발행 문서수(total)
     - 기본값: NAVER API HUB(네이버 클라우드 플랫폼) https://naverapihub.apigw.ntruss.com/search/v1/blog
       (헤더 X-NCP-APIGW-API-KEY-ID / X-NCP-APIGW-API-KEY)
     - NAVER_SEARCH_API_MODE=developers: 기존 네이버 개발자센터 openapi.naver.com
       (헤더 X-Naver-Client-Id / X-Naver-Client-Secret, 2027-06-30 지원 종료 예정)
  3) 경쟁률 = 발행 문서수 ÷ 월 검색량 → S+ / S / A / B / C 등급
  4) keyword-radar/keywords.json 으로 저장 (index.html이 자동으로 실측 데이터로 전환)

필요한 환경변수(둘 다 무료)
  - 네이버 검색광고: NAVER_AD_API_KEY(엑세스라이선스) · NAVER_AD_SECRET_KEY(비밀키) · NAVER_AD_CUSTOMER_ID
    (짧은 이름 API_KEY · SECRET_KEY · CUSTOMER_ID 도 인식)
  - NAVER API HUB(기본): NAVER_CLIENT_ID · NAVER_CLIENT_SECRET
    — ncloud NAVER API HUB의 Client ID / Client Secret
    (짧은 이름 CLIENT_ID · CLIENT_SECRET 도 인식)
  - 선택: NAVER_SEARCH_API_MODE = hub(기본값) | developers(기존 개발자센터 키 호환)

키가 없으면 아무것도 하지 않고 정상 종료(exit 0)한다 — 자동 실행에서 실패 메일이 가지 않도록.
표준 라이브러리만 사용한다.

사용 예:
  python3 keyword-radar/collect_keywords.py
  python3 keyword-radar/collect_keywords.py --max-keywords 40 --min-volume 500
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_SEEDS = HERE / "seed_keywords.json"
DEFAULT_OUT = HERE / "keywords.json"

AD_BASE = "https://api.searchad.naver.com"
AD_PATH = "/keywordstool"
# NAVER API HUB(네이버 클라우드 플랫폼) — 2026-07-31 이후 신규 발급 키의 기본 경로
BLOG_API_HUB = "https://naverapihub.apigw.ntruss.com/search/v1/blog"
# 기존 네이버 개발자센터 — NAVER_SEARCH_API_MODE=developers 일 때만 사용
BLOG_API_DEVELOPERS = "https://openapi.naver.com/v1/search/blog.json"
KST = timezone(timedelta(hours=9))

THRESHOLDS = [("S+", 0.02), ("S", 0.10), ("A", 0.25), ("B", 0.60)]


def env_first(*names: str) -> str:
    for n in names:
        v = os.environ.get(n)
        if v and v.strip():
            return v.strip()
    return ""


def search_api_mode() -> str:
    """NAVER_SEARCH_API_MODE: 'hub'(기본값, NAVER API HUB) | 'developers'(기존 개발자센터)."""
    mode = env_first("NAVER_SEARCH_API_MODE").lower()
    if mode in ("developers", "developer", "dev", "legacy", "openapi"):
        return "developers"
    return "hub"


def grade_of(ratio: float) -> str:
    for g, limit in THRESHOLDS:
        if ratio < limit:
            return g
    return "C"


def norm_kw(s: str) -> str:
    """검색광고 API는 공백을 지우고 영문을 대문자로 집계한다."""
    return "".join(str(s).split()).upper()


def parse_count(v) -> int:
    """monthlyPcQcCnt 등은 숫자 또는 '< 10' 같은 문자열이 올 수 있다."""
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v or "").strip()
    if not s:
        return 0
    if s.startswith("<"):
        digits = "".join(ch for ch in s if ch.isdigit())
        # '10 미만'이면 확정값이 아니므로 보수적으로 절반(5)으로 둔다
        return max(1, int(digits) // 2) if digits else 5
    digits = "".join(ch for ch in s if ch.isdigit())
    return int(digits) if digits else 0


def sign_ad(timestamp: str, method: str, path: str, secret: str) -> str:
    message = f"{timestamp}.{method}.{path}"
    digest = hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).digest()
    return base64.b64encode(digest).decode("utf-8")


def http_json(req: urllib.request.Request, timeout: int = 20):
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_keywordstool(hints: list[str], ad_key: str, ad_secret: str, customer_id: str) -> list[dict]:
    """hintKeywords는 한 번에 최대 5개, 공백이 있으면 400이 나므로 지워서 보낸다."""
    ts = str(int(time.time() * 1000))
    q = urllib.parse.urlencode({
        "hintKeywords": ",".join(norm_kw(h) for h in hints),
        "includeHintKeywords": "1",
        "showDetail": "1",
    })
    req = urllib.request.Request(
        f"{AD_BASE}{AD_PATH}?{q}",
        headers={
            "X-Timestamp": ts,
            "X-API-KEY": ad_key,
            "X-Customer": customer_id,
            "X-Signature": sign_ad(ts, "GET", AD_PATH, ad_secret),
        },
        method="GET",
    )
    try:
        data = http_json(req)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"검색광고 API 오류 HTTP {e.code}: {body}") from e
    return data.get("keywordList") or []


def fetch_blog_total(keyword: str, client_id: str, client_secret: str, mode: str = "hub") -> int:
    if mode == "developers":
        q = urllib.parse.urlencode({"query": keyword, "display": 1, "start": 1, "sort": "sim"})
        url = f"{BLOG_API_DEVELOPERS}?{q}"
        headers = {
            "X-Naver-Client-Id": client_id,
            "X-Naver-Client-Secret": client_secret,
        }
        label = "네이버 개발자센터 검색 OpenAPI"
    else:
        q = urllib.parse.urlencode({"query": keyword, "display": 1, "start": 1, "sort": "sim", "format": "json"})
        url = f"{BLOG_API_HUB}?{q}"
        headers = {
            "X-NCP-APIGW-API-KEY-ID": client_id,
            "X-NCP-APIGW-API-KEY": client_secret,
        }
        label = "NAVER API HUB 블로그 검색"
    req = urllib.request.Request(url, headers=headers, method="GET")
    for attempt in range(2):
        try:
            data = http_json(req)
            return int(data.get("total") or 0)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503) and attempt == 0:
                time.sleep(1.5)
                continue
            body = e.read().decode("utf-8", "replace")[:500]
            raise RuntimeError(f"{label} 오류 HTTP {e.code}: {body}") from e
    return 0


def title_for(keyword: str, category: str, year: int) -> str:
    if category == "건강·의학":
        return f"{keyword} — 언제·어떻게가 중요한 이유와 주의할 점"
    if category == "맛집·카페":
        return f"{keyword} — 실패 없이 만드는 황금 비율과 보관 팁"
    if category == "쇼핑·할인":
        return f"{keyword} — 지금 사기 전에 꼭 비교해야 할 기준"
    if category == "자동차":
        return f"{keyword} — 놓치면 손해인 기준과 확인 순서"
    if category == "교육·취업":
        return f"{keyword} — 일정·자격·서류까지 한 번에 정리"
    return f"{keyword} 총정리 — {year} 최신 정보와 꼭 알아야 할 포인트"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="빈집 키워드 레이더 데이터 수집(네이버 무료 API)")
    ap.add_argument("--seeds", default=str(DEFAULT_SEEDS))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--max-keywords", type=int, default=None, help="블로그 문서수를 조회할 최대 키워드 수")
    ap.add_argument("--min-volume", type=int, default=None, help="최소 월 검색량")
    ap.add_argument("--sleep", type=float, default=0.12, help="블로그 검색 호출 간격(초)")
    args = ap.parse_args(argv)

    ad_key = env_first("NAVER_AD_API_KEY", "API_KEY", "NAVER_AD_ACCESS_LICENSE")
    ad_secret = env_first("NAVER_AD_SECRET_KEY", "SECRET_KEY")
    customer_id = env_first("NAVER_AD_CUSTOMER_ID", "CUSTOMER_ID")
    client_id = env_first("NAVER_CLIENT_ID", "CLIENT_ID")
    client_secret = env_first("NAVER_CLIENT_SECRET", "CLIENT_SECRET")
    api_mode = search_api_mode()

    missing = [name for name, val in [
        ("NAVER_AD_API_KEY", ad_key), ("NAVER_AD_SECRET_KEY", ad_secret),
        ("NAVER_AD_CUSTOMER_ID", customer_id), ("NAVER_CLIENT_ID", client_id),
        ("NAVER_CLIENT_SECRET", client_secret),
    ] if not val]
    if missing:
        print("[건너뜀] 무료 API 키가 아직 등록되지 않았습니다: " + ", ".join(missing))
        print("         keyword-radar/README_API_SETUP.md 를 참고해 GitHub Secrets에 넣어 주세요.")
        return 0

    print("블로그 검색 API 모드: " + ("developers (네이버 개발자센터, openapi.naver.com)" if api_mode == "developers" else "hub (NAVER API HUB, naverapihub.apigw.ntruss.com)"))

    seeds_doc = json.loads(Path(args.seeds).read_text(encoding="utf-8"))
    min_volume = args.min_volume if args.min_volume is not None else int(seeds_doc.get("min_monthly_volume", 300))
    max_keywords = args.max_keywords if args.max_keywords is not None else int(seeds_doc.get("max_keywords", 80))

    # ---- 1) 검색광고 키워드도구: 씨앗 키워드 + 연관 키워드 ----
    display_by_norm: dict[str, str] = {}
    cat_by_norm: dict[str, str] = {}
    volume_by_norm: dict[str, int] = {}
    ad_calls = 0

    for cat in seeds_doc.get("categories", []):
        cname = cat.get("name") or "기타"
        seeds = [s for s in cat.get("seeds", []) if str(s).strip()]
        for s in seeds:
            display_by_norm.setdefault(norm_kw(s), str(s).strip())
            cat_by_norm.setdefault(norm_kw(s), cname)
        for i in range(0, len(seeds), 5):
            batch = seeds[i:i + 5]
            rows = fetch_keywordstool(batch, ad_key, ad_secret, customer_id)
            ad_calls += 1
            for row in rows:
                rk = str(row.get("relKeyword") or "").strip()
                if not rk:
                    continue
                n = norm_kw(rk)
                monthly = parse_count(row.get("monthlyPcQcCnt")) + parse_count(row.get("monthlyMobileQcCnt"))
                if n not in display_by_norm:
                    display_by_norm[n] = rk
                cat_by_norm.setdefault(n, cname)
                # 같은 키워드가 다른 씨앗에서 더 큰 검색량으로 나오면 큰 값 사용
                if monthly > volume_by_norm.get(n, -1):
                    volume_by_norm[n] = monthly
            time.sleep(0.15)

    candidates = [(n, volume_by_norm.get(n, 0)) for n in display_by_norm]
    candidates = [c for c in candidates if c[1] >= min_volume]
    candidates.sort(key=lambda c: (-c[1], display_by_norm[c[0]]))
    candidates = candidates[:max_keywords]

    print(f"검색광고 키워드도구: {ad_calls}회 호출 · 후보 {len(candidates)}개 (월 검색량 {min_volume:,} 이상, 상위 {max_keywords}개)")

    # ---- 2) 블로그 검색 total (기본: NAVER API HUB) ----
    now = datetime.now(KST)
    today = now.strftime("%Y-%m-%d")
    year = now.year
    items = []
    blog_calls = 0
    errors = 0
    for n, monthly in candidates:
        kw = display_by_norm[n]
        try:
            docs = fetch_blog_total(kw, client_id, client_secret, api_mode)
            blog_calls += 1
        except Exception as e:  # 한 건 실패가 전체를 막지 않게
            errors += 1
            print(f"  ! '{kw}' 문서수 조회 실패: {e}", file=sys.stderr)
            continue
        ratio = docs / monthly
        items.append({
            "keyword": kw,
            "category": cat_by_norm.get(n, "기타"),
            "monthlySearches": monthly,
            "docCount": docs,
            "ratio": round(ratio, 4),
            "grade": grade_of(ratio),
            "title": title_for(kw, cat_by_norm.get(n, "기타"), year),
            "checkedAt": today,
        })
        if blog_calls % 10 == 0:
            print(f"  … {blog_calls}/{len(candidates)} 문서수 조회 완료")
        time.sleep(max(0.0, args.sleep))

    if not items:
        print("수집된 키워드가 없어 keywords.json을 바꾸지 않습니다.", file=sys.stderr)
        return 1

    by_grade = {g: 0 for g in ["S+", "S", "A", "B", "C"]}
    for it in items:
        by_grade[it["grade"]] += 1

    out = {
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "source": "naver_api",
        "method": "월 검색량 = 네이버 검색광고 키워드도구(PC+모바일, 반올림·'< 10'은 보수적 추정) · 발행 문서수 = " + ("네이버 개발자센터 검색 OpenAPI 블로그 검색" if api_mode == "developers" else "NAVER API HUB 블로그 검색") + " total · 경쟁률 = 문서수 ÷ 월 검색량",
        "thresholds": {"S+": 0.02, "S": 0.10, "A": 0.25, "B": 0.60},
        "seed_count": sum(len(c.get("seeds", [])) for c in seeds_doc.get("categories", [])),
        "min_monthly_volume": min_volume,
        "counts": {"total": len(items), "by_grade": by_grade},
        "items": items,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"저장 완료: {out_path} · {len(items)}개 · 등급 {by_grade}" + (f" · 실패 {errors}건" if errors else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
