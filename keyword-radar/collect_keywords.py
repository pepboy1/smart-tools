#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""키워드 심마니 — 네이버 무료 API 데이터 수집 스크립트.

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

선발 방식(꿀키워드 탐지)
  - 검색량 상위만 자르지 않고, 월 검색량 구간(기본 1,000~10,000,000회)을 로그 5구간으로 나눠
    카테고리별 라운드로빈으로 균형 있게 선발한다.
    · 하위 2구간(약 4만 회 미만): 긴 롱테일 우선(공백 제외 4자 이하의 넓은 1단어는 뒤로 미룸).
    · 상위 3구간(약 4만 회 이상): 검색량 큰 순(브랜드·포털·모델명 — 실측상 경쟁률이 낮은 쪽).
  - 구간 밖 키워드는 자리가 남을 때만 보충한다.
  - 블로그 문서수로 경쟁률(문서수 ÷ 월 검색량)을 계산한 뒤 경쟁률 오름차순(꿀키워드가 위로)으로 저장한다.
  - 키워드마다 목적을 자동 태깅한다: homepan(홈판·핫이슈) / shopping(쇼핑커넥트) / info(정보·검색).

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

# 경쟁률(문서수 ÷ 월 검색량) 등급 — 실제 네이버 데이터 분포에 맞춰 보정(2026-12-27)
THRESHOLDS = [("S+", 0.05), ("S", 0.15), ("A", 0.40), ("B", 1.00)]

# 후보 선발 기본값 — 검색량을 로그 5구간으로 나눠 카테고리별로 균형 있게 훑는다.
DEFAULT_MAX_KEYWORDS = 140
DEFAULT_BAND = (1000, 10000000)                    # 월 검색량 구간(하한, 상한)
DEFAULT_TIER_SHARES = (0.15, 0.15, 0.25, 0.25, 0.20)  # 구간(로그 5등분)별 선발 비중
VOLUME_FIRST_TIERS = 3                           # 상위 3구간(약 4만 회 이상)은 검색량 큰 순
MIN_SPECIFIC_CHARS = 5                           # 하위 구간에서 공백 제외 4자 이하의 넓은 1단어는 뒤로 미룸

# 목적 분류(홈판·핫이슈 / 쇼핑커넥트 / 정보·검색) — 카테고리 + 키워드 패턴 기반 자동 태깅
PURPOSE_KEYS = ("homepan", "shopping", "info")
HOMEPAN_PATTERNS = (
    "크리스마스", "연말", "연초", "새해", "설날", "설연휴", "추석", "명절", "연휴", "휴가", "방학", "개학",
    "수능", "개봉", "출시", "신작", "컴백", "시즌", "티저", "예고편", "예매", "축제", "페스티벌", "콘서트",
    "전시", "공연", "드라마", "영화", "예능", "아이돌", "배우", "가수", "월드컵", "올림픽", "환율", "금리",
    "날씨", "한파", "폭염", "태풍", "장마", "미세먼지", "선거", "논란", "화제", "트렌드", "인기", "유행",
    "블랙프라이데이", "송년", "신년", "카운트다운", "해맞이", "해돋이", "벚꽃", "단풍", "연말정산", "정미년", "병오년",
)
SHOPPING_PATTERNS = (
    "추천", "가격", "비교", "후기", "리뷰", "할인", "세일", "쿠폰", "단가", "최저가", "가성비", "구매", "판매",
    "배송", "반품", "교환", "견적", "보험료", "다이렉트", "요금제", "신차", "중고", "시세", "렌탈", "구독", "특가",
    "공동구매", "체험단", "선물세트", "세트", "선물", "싸게", "가격대", "출고", "할부", "리스",
)
CAR_SHOPPING_PATTERNS = (
    "보험", "다이렉트", "견적", "신차", "중고", "시세", "할부", "리스", "렌트", "출고",
    "EV", "아이오닉", "폴스타", "테슬라", "BYD", "GV", "쏘렌토", "싼타페", "스포티지", "투싼",
    "셀토스", "그랜저", "카니발", "팰리세이드", "아르카나", "콜레오스",
)


def purpose_of(keyword: str, category: str) -> str:
    """목적 자동 분류: homepan(홈판·핫이슈) / shopping(쇼핑커넥트) / info(정보·검색)."""
    kc = "".join(str(keyword or "").split())
    ku = kc.upper()
    if any(p in kc for p in HOMEPAN_PATTERNS):
        return "homepan"
    if category == "쇼핑·할인" or any(p in kc for p in SHOPPING_PATTERNS):
        return "shopping"
    if category == "자동차" and any(p in ku for p in CAR_SHOPPING_PATTERNS):
        return "shopping"
    return "info"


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


# 맛집·카페 카테고리에서 '레시피'류(~만드는 법·양념·보관)와 '장소'류(~맛집)를 구분하는 단서
RECIPE_HINTS = ("레시피", "만들기", "만드는", "조리", "양념", "김치", "절임", "보관", "손질",
                "끓이", "굽기", "반죽", "비율", "재료", "담그는")


def title_for(keyword: str, category: str, year: int) -> str:
    if category == "건강·의학":
        return f"{keyword} — 언제·어떻게가 중요한 이유와 주의할 점"
    if category == "맛집·카페":
        if any(h in keyword for h in RECIPE_HINTS):
            return f"{keyword} — 실패 없이 만드는 황금 비율과 보관 팁"
        return f"{keyword} — 고르는 기준과 놓치기 쉬운 포인트"
    if category == "쇼핑·할인":
        return f"{keyword} — 지금 사기 전에 꼭 비교해야 할 기준"
    if category == "자동차":
        return f"{keyword} — 놓치면 손해인 기준과 확인 순서"
    if category == "교육·취업":
        return f"{keyword} — 일정·자격·서류까지 한 번에 정리"
    return f"{keyword} 총정리 — {year} 최신 정보와 꼭 알아야 할 포인트"


def char_len(kw: str) -> int:
    """공백을 뺀 글자 수 — 길수록 구체적인 롱테일로 본다."""
    return len("".join(str(kw).split()))


def build_volume_tiers(band_lo: int, band_hi: int, n: int = 4) -> list[tuple[int, int]]:
    """band_lo~band_hi를 로그 스케일로 n개 구간으로 나눈다(기본 5구간 1,000→6,310 / 39,811 / 251,189 / 1,584,893 / 10,000,000)."""
    if band_hi <= band_lo:
        return [(band_lo, band_lo + 1)]
    step = (band_hi / band_lo) ** (1.0 / n)
    edges = [int(round(band_lo * (step ** i))) for i in range(n + 1)]
    edges[0] = band_lo
    edges[-1] = band_hi
    return [(edges[i], edges[i + 1]) for i in range(n)]


def select_balanced(cands: list[dict], max_keywords: int, min_volume: int,
                    category_order: list[str], band: tuple[int, int] = DEFAULT_BAND,
                    shares: tuple[float, ...] = DEFAULT_TIER_SHARES) -> tuple[list[dict], dict]:
    """검색량 구간·카테고리별로 균형 있게 후보를 선발한다.

    cands: [{"n": 정규화 키워드, "kw": 표시 키워드, "volume": 월 검색량, "category": 카테고리}, ...]
    1) 구간별 비중(shares)만큼, 구간 안에서 카테고리를 한 개씩 돌아가며(라운드로빈) 선발
       · 하위 구간: 긴 롱테일(공백 제외 글자 수 큰 것) 우선 · 같은 길이면 검색량 작은 순
       · 상위 구간(VOLUME_FIRST_TIERS): 검색량 큰 순(브랜드·포털·모델명 — 실측상 경쟁률이 낮은 쪽)
    2) 자리가 남으면 다른 구간의 남은 후보로 보충
    3) 그래도 남으면 하위 구간의 짧은(광범위) 키워드 → 저검색량 구간 → 상한 초과 구간 순으로 보충
    """
    band_lo = max(int(min_volume), int(band[0]))
    band_hi = max(int(band[1]), band_lo + 1)
    tiers = build_volume_tiers(band_lo, band_hi, len(shares))
    volume_first_from = max(0, len(tiers) - VOLUME_FIRST_TIERS)

    cats = list(category_order)
    for c in cands:
        if c["category"] not in cats:
            cats.append(c["category"])

    tier_queues: list[dict[str, list[dict]]] = [dict() for _ in tiers]
    in_band_short: list[dict] = []
    below_band: list[dict] = []
    above_band: list[dict] = []

    for c in cands:
        v = int(c["volume"])
        if v < min_volume:
            continue
        if band_lo <= v < band_hi:
            ti = next(i for i, (lo, hi) in enumerate(tiers) if lo <= v < hi)
            if ti >= volume_first_from or char_len(c["kw"]) >= MIN_SPECIFIC_CHARS:
                tier_queues[ti].setdefault(c["category"], []).append(c)
            else:
                in_band_short.append(c)   # 홍대·한우·김치 같은 넓은 1단어는 뒤로 미룸
        elif v < band_lo:
            below_band.append(c)
        else:
            above_band.append(c)          # 상한(기본 1,000만) 초과 키워드

    def longtail_key(c: dict):
        return (-char_len(c["kw"]), int(c["volume"]), c["kw"])

    for ti, qd in enumerate(tier_queues):
        for q in qd.values():
            if ti >= volume_first_from:
                q.sort(key=lambda c: (-int(c["volume"]), -char_len(c["kw"]), c["kw"]))
            else:
                q.sort(key=longtail_key)
    in_band_short.sort(key=lambda c: (char_len(c["kw"]), int(c["volume"]), c["kw"]))
    below_band.sort(key=lambda c: (-char_len(c["kw"]), -int(c["volume"]), c["kw"]))
    above_band.sort(key=longtail_key)

    picked: set[str] = set()
    selected: list[dict] = []

    def drain_queue(qd: dict[str, list[dict]], limit: int) -> int:
        """카테고리를 한 개씩 돌아가며 limit개까지 채운다. 남은 큐는 제자리에서 갱신."""
        pos = {cat: 0 for cat in cats}
        added = 0
        while added < limit:
            moved = False
            for cat in cats:
                if added >= limit:
                    break
                q = qd.get(cat) or []
                i = pos[cat]
                if i >= len(q):
                    continue
                pos[cat] = i + 1
                c = q[i]
                if c["n"] in picked:
                    continue
                picked.add(c["n"])
                selected.append(c)
                added += 1
                moved = True
            if not moved:
                break
        for cat in list(qd.keys()):
            qd[cat] = qd[cat][pos.get(cat, 0):]
        return added

    # 1) 구간별 목표량
    targets = [int(round(max_keywords * s)) for s in shares]
    while sum(targets) < max_keywords:
        for i in sorted(range(len(targets)), key=lambda i: -shares[i]):
            if sum(targets) >= max_keywords:
                break
            targets[i] += 1
    while sum(targets) > max_keywords:
        for i in sorted(range(len(targets)), key=lambda i: -targets[i]):
            if sum(targets) <= max_keywords:
                break
            if targets[i] > 0:
                targets[i] -= 1
    for ti, target in enumerate(targets):
        if target > 0:
            drain_queue(tier_queues[ti], target)

    # 2) 남은 자리: 구간 순서대로 남은 롱테일 후보로 마저 채움
    for ti in range(len(tiers)):
        if len(selected) >= max_keywords:
            break
        drain_queue(tier_queues[ti], max_keywords - len(selected))

    # 3) 그래도 남으면: 구간 내 짧은(광범위) 키워드 → 저검색량 → 고검색량
    for extra in (in_band_short, below_band, above_band):
        for c in extra:
            if len(selected) >= max_keywords:
                break
            if c["n"] in picked:
                continue
            picked.add(c["n"])
            selected.append(c)

    in_band_selected = sum(1 for c in selected if band_lo <= int(c["volume"]) < band_hi)
    summary = {
        "strategy": "volume_tier_balanced",
        "band": [band_lo, band_hi],
        "tier_edges": [t[0] for t in tiers] + [tiers[-1][1]],
        "tier_order": ["volume_desc" if i >= volume_first_from else "longtail_first" for i in range(len(tiers))],
        "candidate_pool": len(cands),
        "in_band_selected": in_band_selected,
        "fallback_selected": len(selected) - in_band_selected,
        "by_tier": [sum(1 for c in selected if lo <= int(c["volume"]) < hi) for lo, hi in tiers],
    }
    return selected, summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="키워드 심마니 데이터 수집(네이버 무료 API)")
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
    min_volume = args.min_volume if args.min_volume is not None else int(seeds_doc.get("min_monthly_volume", 500))
    max_keywords = args.max_keywords if args.max_keywords is not None else int(seeds_doc.get("max_keywords", DEFAULT_MAX_KEYWORDS))

    # ---- 1) 검색광고 키워드도구: 씨앗 키워드 + 연관 키워드 ----
    display_by_norm: dict[str, str] = {}
    seed_cat_by_norm: dict[str, str] = {}
    volume_by_norm: dict[str, int] = {}
    cat_votes: dict[str, dict[str, int]] = {}
    category_order: list[str] = []
    ad_calls = 0
    ad_errors = 0

    for cat in seeds_doc.get("categories", []):
        cname = cat.get("name") or "기타"
        if cname not in category_order:
            category_order.append(cname)
        seeds = [s for s in cat.get("seeds", []) if str(s).strip()]
        for s in seeds:
            n = norm_kw(s)
            display_by_norm.setdefault(n, str(s).strip())
            seed_cat_by_norm.setdefault(n, cname)
        for i in range(0, len(seeds), 5):
            batch = seeds[i:i + 5]
            try:
                rows = fetch_keywordstool(batch, ad_key, ad_secret, customer_id)
            except Exception as e:  # 씨앗 한 묶음 실패가 전체를 막지 않게
                ad_errors += 1
                print(f"  ! '{cname}' 씨앗 묶음 조회 실패({', '.join(batch)}): {e}", file=sys.stderr)
                continue
            ad_calls += 1
            for row in rows:
                rk = str(row.get("relKeyword") or "").strip()
                if not rk:
                    continue
                n = norm_kw(rk)
                monthly = parse_count(row.get("monthlyPcQcCnt")) + parse_count(row.get("monthlyMobileQcCnt"))
                if n not in display_by_norm:
                    display_by_norm[n] = rk
                votes = cat_votes.setdefault(n, {})
                votes[cname] = votes.get(cname, 0) + 1
                # 같은 키워드가 다른 씨앗에서 더 큰 검색량으로 나오면 큰 값 사용
                if monthly > volume_by_norm.get(n, -1):
                    volume_by_norm[n] = monthly
            time.sleep(0.15)

    cat_rank = {c: i for i, c in enumerate(category_order)}

    def category_of(n: str) -> str:
        # 씨앗 그 자체면 선언한 카테고리, 연관 키워드는 가장 많이 연결된 카테고리(동점이면 먼저 선언된 쪽)
        if n in seed_cat_by_norm:
            return seed_cat_by_norm[n]
        votes = cat_votes.get(n) or {}
        if not votes:
            return "기타"
        return sorted(votes.items(), key=lambda kv: (-kv[1], cat_rank.get(kv[0], 999), kv[0]))[0][0]

    pool = [{
        "n": n,
        "kw": display_by_norm[n],
        "volume": volume_by_norm.get(n, 0),
        "category": category_of(n),
    } for n in display_by_norm]
    pool = [c for c in pool if c["volume"] >= min_volume]

    if not pool:
        print("[중단] 검색광고 API에서 후보 키워드를 하나도 받지 못했습니다. 키·권한·호출 한도를 확인해 주세요.", file=sys.stderr)
        return 1

    band_cfg = seeds_doc.get("volume_band") or list(DEFAULT_BAND)
    band = (int(band_cfg[0]), int(band_cfg[1]))
    candidates, sel_summary = select_balanced(pool, max_keywords, min_volume, category_order, band)

    print(f"검색광고 키워드도구: {ad_calls}회 호출 · 전체 후보 {len(pool)}개(월 검색량 {min_volume:,} 이상)"
          + (f" · 실패 {ad_errors}묶음" if ad_errors else ""))
    print(f"균형 선발 {len(candidates)}개 — 검색량 구간 {sel_summary['band'][0]:,}~{sel_summary['band'][1]:,} "
          f"구간별 {sel_summary['by_tier']} · 구간 밖 보충 {sel_summary['fallback_selected']}개")

    # ---- 2) 블로그 검색 total (기본: NAVER API HUB) ----
    now = datetime.now(KST)
    today = now.strftime("%Y-%m-%d")
    year = now.year
    items = []
    blog_calls = 0
    errors = 0
    for cand in candidates:
        kw = cand["kw"]
        monthly = int(cand["volume"])
        try:
            docs = fetch_blog_total(kw, client_id, client_secret, api_mode)
            blog_calls += 1
        except Exception as e:  # 한 건 실패가 전체를 막지 않게
            errors += 1
            print(f"  ! '{kw}' 문서수 조회 실패: {e}", file=sys.stderr)
            continue
        ratio = docs / monthly
        purpose = purpose_of(kw, cand["category"])
        items.append({
            "keyword": kw,
            "category": cand["category"],
            "purpose": purpose,
            "monthlySearches": monthly,
            "docCount": docs,
            "ratio": round(ratio, 4),
            "grade": grade_of(ratio),
            "title": title_for(kw, cand["category"], year),
            "checkedAt": today,
        })
        if blog_calls % 10 == 0:
            print(f"  … {blog_calls}/{len(candidates)} 문서수 조회 완료")
        time.sleep(max(0.0, args.sleep))

    if not items:
        print("수집된 키워드가 없어 keywords.json을 바꾸지 않습니다.", file=sys.stderr)
        return 1

    # 꿀키워드(경쟁률 낮은) 순으로 정렬 — 동률이면 월 검색량 큰 순
    items.sort(key=lambda it: (it["ratio"], -it["monthlySearches"], it["docCount"], it["keyword"]))

    by_grade = {g: 0 for g in ["S+", "S", "A", "B", "C"]}
    by_purpose = {p: 0 for p in PURPOSE_KEYS}
    for it in items:
        by_grade[it["grade"]] += 1
        by_purpose[it["purpose"]] += 1

    out = {
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "source": "naver_api",
        "method": "월 검색량 = 네이버 검색광고 키워드도구(PC+모바일, 반올림·'< 10'은 보수적 추정) · 발행 문서수 = " + ("네이버 개발자센터 검색 OpenAPI 블로그 검색" if api_mode == "developers" else "NAVER API HUB 블로그 검색") + " total · 경쟁률 = 문서수 ÷ 월 검색량 · 목적 = 카테고리+키워드 패턴 자동 분류(homepan 홈판·핫이슈 / shopping 쇼핑커넥트 / info 정보·검색)",
        "thresholds": {g: t for g, t in THRESHOLDS},
        "seed_count": sum(len(c.get("seeds", [])) for c in seeds_doc.get("categories", [])),
        "min_monthly_volume": min_volume,
        "max_keywords": max_keywords,
        "selection": sel_summary,
        "counts": {"total": len(items), "by_grade": by_grade, "by_purpose": by_purpose},
        "items": items,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"저장 완료: {out_path} · {len(items)}개 · 등급 {by_grade} · 목적 {by_purpose}" + (f" · 실패 {errors}건" if errors else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
