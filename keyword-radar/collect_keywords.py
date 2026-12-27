#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""키워드 심마니 — 네이버 무료 API 데이터 수집 스크립트.

흐름
  1) 네이버 검색광고 '키워드도구'(keywordstool)  → 월 검색량(PC + 모바일)과 연관 키워드
     + 중형·대형 머리 키워드에 '후기·비교·방법·가격·추천'을 붙인 복합검색어 조합을 실측 조회(확장)
  2) 블로그 검색 API(display=10, sort=sim)          → 발행 문서수(total) + 상위 10개 글 제목 일치·신선도
     - 기본값: NAVER API HUB(네이버 클라우드 플랫폼) https://naverapihub.apigw.ntruss.com/search/v1/blog
       (헤더 X-NCP-APIGW-API-KEY-ID / X-NCP-APIGW-API-KEY)
     - NAVER_SEARCH_API_MODE=developers: 기존 네이버 개발자센터 openapi.naver.com
       (헤더 X-Naver-Client-Id / X-Naver-Client-Secret, 2027-06-30 지원 종료 예정)
  3) 경쟁률 = 발행 문서수 ÷ 월 검색량 → 오늘 실측 분포 백분위 등급
     상위 10% S+ 천종산삼 · 상위 25% S 산삼 · 상위 50% A 영지 · 상위 75% B 더덕 · 나머지 C 도라지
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

선발 방식(복합·소형 롱테일 중심 — 2026-12-27)
  - 월 검색량 300 ~ 50,000회만 선발한다. 동행복권·홈택스·알바몬·무신사 같은 초대형 단일 브랜드·포털어는
    검색량 상한(기본 50,000회)에서 자동으로 빠진다.
  - 복합검색어를 우선 선발한다: 2어절 이상(공백 포함) · 기능성 접미어(방법·후기·비교·추천·가격·단점·
    주의사항·효능·부작용·정상수치…) 포함 · 7자 이상의 구체 롱테일.
    구간별 목표의 약 85%(compound_share)는 복합검색어로 채우고, 나머지는 단일어로 채운다.
  - 검색량 구간 비중: 소형 300~5,000(50%) · 중형 5,000~15,000(30%) · 중대형 15,000~30,000(15%) · 상한 30,000~50,000(5%).
    구간 안에서는 카테고리를 한 개씩 돌아가며(라운드로빈) 선발한다.
  - 복합어가 모자라 채우는 단일어는 한글 포함 3자 이상 구체어만 — 2자 이하 넓은 단어(복지·과일·외과 등),
    영문·모델·부품 코드(BMW530IXDRIVE·LOTTO6/45 등)는 제외.
  - 중형·대형 머리 키워드(예: 콜레스테롤·무신사)에 '후기·비교·방법·가격·추천'을 붙인 조합을 검색광고
    API로 실측 조회해 후보에 더하고, 실측 결과는 keywords.json의 expansions에 담아 카드의
    '복합 키워드 확장 칩'에 보여 준다.
  - 등급은 고정 임계값이 아니라 오늘 실측한 키워드들의 경쟁률 분포 백분위로 매긴다
    (상위 10% S+ · 상위 25% S · 상위 50% A · 상위 75% B · 나머지 C) — 초대형어가 빠진 소형 분포에 맞춤.
  - 지난 시즌 자동 제외: KST 오늘 날짜 기준으로 시즌이 지난 키워드는 후보에서 뺀다(EXPIRED_SEASON_RULES —
    크리스마스·성탄절·산타·루돌프·크리스마스트리 12/26~10/31, 할로윈 11/2~9/15, 블랙프라이데이 12/5~10/15 등).
  - 뉴스·검색어트렌드 신호(선별 호출 · 실패해도 계속): homepan 키워드는 NAVER API HUB 뉴스 검색으로
    최근 7일 기사 여부(newsRecent7d·newsSampleTitle), 상위 키워드+homepan은 데이터랩 검색어트렌드로
    최근 7일 vs 직전 7일 기울기(trendDelta)를 기록한다 → 카드의 📰 최신이슈 / 📈 급상승 배지.
  - 키워드마다 목적을 자동 태깅한다: homepan(홈판·핫이슈) / shopping(쇼핑커넥트) / info(정보·검색).

v3 (2026-12-27) — 상위 10개 제목 일치율 · 280개 스캔 후 알짜 선발
  - 블로그 검색을 display=10으로 한 번에 받아(추가 호출 0회) 상위 10개 글 제목에서 HTML 태그·공백을 지우고
    키워드가 제목에 그대로 들어간 글 수(titleMatchCount, 0~10)와 비율(titleMatchRate)을 잰다 —
    이 값이 낮을수록 '제목 빈틈'(상위 노출 글들이 제목으로 그 키워드를 노리는 글이 거의 없음).
    최근 90일 안에 올라온 상위 10개 글 수(top10FreshCount)도 함께 기록한다(postdate 기준).
  - 후보 스캔을 280개로 넓혀 실제 측정한 뒤(기본 scan_keywords), ratio 오름차순 → titleMatchCount 오름차순
    (제목 빈틈 우선)으로 알짜만 최종 150개(기본 max_keywords)를 keywords.json에 싣는다. ratio <= 5.0이
    150개 이상이면 그 안에서만, 부족하면 titleMatchCount <= 3이면서 ratio <= 15.0인 제목 빈틈을 더하고
    나머지는 경쟁률 순으로 채운다.
  - 복합 확장 조합을 28개 베이스 × 11개 접미어(후기·비교·가격·방법·단점·기준·보조금·설치·추천·차이·정리)
    ≈ 300조합으로 넓혀 실측하고, 월 검색량 300~50,000회인 조합만 후보에 더한다.

사용 예:
  python3 keyword-radar/collect_keywords.py
  python3 keyword-radar/collect_keywords.py --max-keywords 280 --final-keywords 150 --min-volume 300
"""
from __future__ import annotations

import argparse
import base64
import email.utils
import hashlib
import hmac
import html
import json
import math
import os
import re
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
# NAVER API HUB 뉴스 검색·검색어트렌드(데이터랩) — 같은 NAVER_CLIENT_ID/SECRET 키로 호출
NEWS_API_HUB = "https://naverapihub.apigw.ntruss.com/search/v1/news"
# 검색어트렌드(데이터랩) — NAVER API HUB 경로는 /search-trend/v1/search (구 개발자센터 /v1/datalab/search 아님)
DATALAB_API_HUB = "https://naverapihub.apigw.ntruss.com/search-trend/v1/search"
NEWS_WINDOW_DAYS = 7          # 최근 7일 내 뉴스가 있으면 '📰 최신이슈'
NEWS_CHECK_MAX = 30           # 뉴스 조회는 homepan(홈판·핫이슈) 키워드에만, 최대 30개
TREND_RISE_PCT = 15.0         # 최근 7일 평균이 직전 7일 평균보다 +15%↑ 면 '📈 급상승'
TREND_CHECK_TOP = 20          # 트렌드 조회에 더할 상위(경쟁률순) 키워드 수
TREND_MAX_GROUPS = 5          # 검색어트렌드 1회 최대 그룹 수
KST = timezone(timedelta(hours=9))

# 예시 데이터·직접 계산기·내 CSV용 고정 임계값(경쟁률 문서수÷검색량) — index.html의 FIXED_THRESHOLDS와 같음
FIXED_THRESHOLDS = [("S+", 0.05), ("S", 0.15), ("A", 0.40), ("B", 1.00)]
# 실측 데이터용 분포 백분위 컷 — 경쟁률 오름차순 상위 10% S+ · 상위 25% S · 상위 50% A · 상위 75% B · 나머지 C
PERCENTILE_CUTS = [("S+", 0.10), ("S", 0.25), ("A", 0.50), ("B", 0.75)]

# 후보 선발 기본값 — 복합·소형(롱테일) 중심
DEFAULT_MAX_KEYWORDS = 150          # 스캔 측정 후 keywords.json에 최종 수록할 알짜 키워드 수
DEFAULT_SCAN_KEYWORDS = 280         # 블로그 API(display=10)로 실제 측정(스캔)할 후보 키워드 수
DEFAULT_MIN_VOLUME = 300
DEFAULT_MAX_VOLUME = 50000
DEFAULT_BANDS = [
    {"name": "소형", "min": 300, "max": 5000, "share": 0.50},
    {"name": "중형", "min": 5000, "max": 15000, "share": 0.30},
    {"name": "중대형", "min": 15000, "max": 30000, "share": 0.15},
    {"name": "상한", "min": 30000, "max": 50000, "share": 0.05},
]
DEFAULT_COMPOUND_SHARE = 0.85          # 구간 목표 중 복합검색어 몫(나머지는 단일어로 채움)
MIN_PLAIN_CHARS = 3                     # 단일어 보충은 3자 이상만('복지·과잉·외과' 같은 2자 넓은 단어 제외)
# 2~3어절 조합 확장(v3) — 베이스 28개 × 접미어 11개 ≈ 300조합을 검색광고 API로 실측
DEFAULT_EXPANSION_SUFFIXES = ["후기", "비교", "가격", "방법", "단점", "기준", "보조금", "설치", "추천", "차이", "정리"]
DEFAULT_EXPANSION_BASES = 28
# 알짜 선발(v3) — ratio 컷·제목 빈틈 기준·최근 글 기준
ALZA_RATIO_CUT = 5.0                    # 이 비율 이하가 충분하면 그 안쪽에서만 최종 선발
TITLE_GAP_MAX = 3                       # 제목 일치 <= 3/10 이면 '제목 빈틈' (부족할 때 우선 채움)
ALZA_GAP_RATIO_CAP = ALZA_RATIO_CUT * 3.0  # 제목 빈틈 우선 추가의 상한 비율(15.0) — 너무 고경쟁인 '빈틈'은 건너뜀
TITLE_TOP_N = 10                        # blog API display — 상위 10개 제목 일치 조사
FRESH_WINDOW_DAYS = 90                  # top10FreshCount: 최근 90일 안에 올라온 글

# 복합검색어 판별 — 기능성 접미어(포함되면 복합검색어). 지시받은 핵심 목록 + 실전 블로그 롱테일에서 자주 붙는 꼬리
COMPOUND_SUFFIXES = (
    # 핵심 기능성 접미어
    "방법", "후기", "리뷰", "비교", "추천", "가격", "단점", "장점", "차이", "순서", "시간",
    "조건", "기간", "신청", "발급", "준비물", "주의사항", "보관", "세척", "수리", "교체",
    "설치", "할인", "쿠폰", "최저가", "정리", "뜻", "효능", "부작용", "예약", "주차", "메뉴",
    # 실전 보강 — 조회·확인·증상·수치·노하우 등
    "조회", "확인", "계산기", "계산", "사용법", "만드는법", "담그는법", "끓이는법", "만들기", "레시피",
    "증상", "원인", "치료", "정상수치", "수치", "비용", "요금", "서류", "자격", "일정",
    "맛집", "판매처", "성분", "복용법", "복용시간", "효과", "견적", "고객센터", "전화번호",
    "사용처", "가맹점", "유효기간", "기출문제", "합격률", "난이도", "순위", "배송비", "반품",
    "환불", "출시일", "가격표", "선물세트", "선물", "추천템", "가성비", "특가", "세일",
    "이유", "총정리", "절차", "신청서", "양식", "차단", "제거", "청소", "관리", "섭취",
    "먹는법", "고르는법", "낮추는법", "높이는법", "갈만한곳", "가볼만한곳", "당첨번호",
    "당첨확인", "예상번호", "실수령액", "판매사이트", "학점은행제", "환급금", "지원금",
    "사이즈", "택배", "양념", "음식", "처리기", "통증",
)

# 목적 분류(홈판·핫이슈 / 쇼핑커넥트 / 정보·검색) — 카테고리 + 키워드 패턴 기반 자동 태깅
PURPOSE_KEYS = ("homepan", "shopping", "info")
HOMEPAN_PATTERNS = (
    "크리스마스", "연말", "연초", "새해", "설날", "설연휴", "추석", "명절", "연휴", "휴가", "방학", "개학",
    "수능", "개봉", "출시", "신작", "컴백", "시즌", "티저", "예고편", "예매", "축제", "페스티벌", "콘서트",
    "전시", "공연", "드라마", "영화", "예능", "아이돌", "배우", "가수", "월드컵", "올림픽", "환율", "금리",
    "날씨", "한파", "폭염", "태풍", "장마", "미세먼지", "선거", "논란", "화제", "트렌드", "인기", "유행",
    "블랙프라이데이", "송년", "신년", "카운트다운", "해맞이", "해돋이", "일출", "떡국", "벚꽃", "단풍",
    "연말정산", "정미년", "병오년",
)

# 시즌 만료 자동 제외 — (시즌 단어들, 제외 시작(월,일), 제외 끝(월,일)).
# 제외 기간은 연말을 넘어가는 형태(시작 > 끝) — today가 시작 이후 또는 끝 이전이면 '지난 시즌'으로 보고 제외한다.
# 예: 크리스마스 → 12월 26일 ~ 다음 해 10월 31일 제외, 11월 1일~12월 25일만 통과.
# 수능은 연중 정보성 검색이 꾸준히 유지돼 자동 제외하지 않는다(시험 직후 이벤트성만 줄임).
EXPIRED_SEASON_RULES = (
    (("크리스마스", "성탄절", "산타", "루돌프", "크리스마스트리"), (12, 26), (10, 31)),
    (("블랙프라이데이", "블프"), (12, 5), (10, 15)),
    (("할로윈",), (11, 2), (9, 15)),
    (("빼빼로데이",), (11, 13), (10, 15)),
    (("발렌타인", "발렌타인데이"), (2, 16), (1, 15)),
    (("화이트데이",), (3, 16), (2, 15)),
    (("어버이날", "스승의날"), (5, 17), (4, 10)),
    # 음력 명절 — 유효 기간을 넓게 잡음: 추석은 8/15~10/19 유효, 설날은 12/15~2/20 유효
    (("추석",), (10, 20), (8, 14)),
    (("설날", "설연휴"), (2, 21), (12, 14)),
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

# 목적별 제목 템플릿(부이 제안) 보조 단서 — index.html의 titleForPurpose()와 같은 규칙
TITLE_METHOD_HINTS = ("방법", "사용법", "순서", "절차", "준비물", "신청")
TITLE_CARE_HINTS = ("수치", "효능", "부작용", "증상", "원인", "시간", "복용")


def is_expired_season(keyword: str, today) -> str:
    """지난 시즌 키워드면 그 시즌 단어를, 아니면 ''을 돌려준다 (today는 KST datetime — 월·일만 사용).

    제외 기간 (시작, 끝): 시작 > 끝이면 연말을 넘어가는 구간(예: 12/26~10/31 → md>=12/26 또는 md<=10/31),
    시작 <= 끝이면 그 안(예: 설날 2/21~12/14).
    """
    kc = "".join(str(keyword or "").split())
    md = (today.month, today.day)
    for terms, start, end in EXPIRED_SEASON_RULES:
        if any(t in kc for t in terms):
            if start <= end:
                expired = start <= md <= end
            else:
                expired = md >= start or md <= end
            if expired:
                return terms[0]
    return ""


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


def grade_of(ratio: float, thresholds: list[tuple[str, float]] | None = None) -> str:
    """고정 임계값 등급(예시·직접 계산기용). 실측 데이터는 apply_percentile_grades()를 쓴다."""
    for g, limit in (thresholds or FIXED_THRESHOLDS):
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


def char_len(kw: str) -> int:
    """공백을 뺀 글자 수 — 길수록 구체적인 롱테일로 본다."""
    return len("".join(str(kw).split()))


def compound_info(keyword: str) -> dict:
    """복합검색어 판별.

    - 어절: 공백으로 2어절 이상(공백 제외 5자 이상) — 예: '건강보험 자격득실 확인서 발급'
    - 접미어: 기능성 접미어(방법·후기·비교·추천·가격·주의사항…) 포함 — 예: '콜레스테롤낮추는방법'
    - 롱테일: 접미어는 없지만 한글 7자 이상의 구체 검색어 — 예: 'HDL콜레스테롤높으면'
    score: 2 = 어절/접미어(강한 복합어) · 1 = 구체 롱테일 · 0 = 단일어
    """
    kw = str(keyword or "").strip()
    nk = norm_kw(kw)
    nchar = len(nk)
    words = kw.split()
    suffix = next((s for s in COMPOUND_SUFFIXES if s in nk), "")
    has_hangul = any("가" <= ch <= "힣" for ch in kw)
    spaced = len(words) >= 2 and nchar >= 5
    long_tail = (not spaced) and (not suffix) and has_hangul and nchar >= 7
    if spaced:
        kind = "어절"
    elif suffix:
        kind = "접미어·" + suffix
    elif long_tail:
        kind = "롱테일"
    else:
        kind = ""
    return {
        "compound": bool(kind),
        "kind": kind,
        "suffix": suffix,
        "chars": nchar,
        "hangul": has_hangul,
        "score": 2 if (spaced or suffix) else (1 if long_tail else 0),
    }


def title_for(keyword: str, category: str, purpose: str, year: int) -> str:
    """목적별 제목 템플릿(부이 제안) — homepan / shopping / info. index.html의 titleForPurpose()와 같은 규칙."""
    kw = keyword
    nk = norm_kw(kw)
    if purpose == "homepan":
        if "총정리" in nk:
            return f"{kw} 지금 알아야 할 3가지"
        return f"{kw} 왜 난리일까? 지금 알아야 할 3가지"
    if purpose == "shopping":
        if "추천" in nk:   # 이미 '추천'이 붙은 복합어는 같은 말이 겹치지 않게
            return f"{kw}, 살까 말까 후기 정리"
        return f"{kw} 추천 비교, 살까 말까 후기 정리"
    if any(h in nk for h in TITLE_METHOD_HINTS):
        return f"{kw} — 준비물부터 순서까지 한 번에 정리"
    if any(h in nk for h in TITLE_CARE_HINTS):
        return f"{kw} — 꼭 알아야 할 주의사항 한 번에 정리"
    return f"{kw} 방법·주의사항, 한 번에 정리"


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


def fetch_blog_stats(keyword: str, client_id: str, client_secret: str, mode: str = "hub",
                     now: datetime | None = None) -> dict:
    """블로그 검색 API(display=10, sort=sim) → 문서수(total) + 상위 10개 글의 제목 일치·신선도.

    기존 total 조회와 같은 요청에서 items를 함께 받으므로 추가 API 호출은 0회다.
      - titleMatchCount: 상위 10개 글 제목에서 HTML 태그·공백을 지우고 비교했을 때 키워드가 그대로 포함된 글 수(0~10)
      - titleMatchRate : titleMatchCount ÷ 실제로 받은 글 수(0~1)
      - top10FreshCount: 상위 10개 글 중 최근 90일(now 기준) 안에 올라온 글 수(postdate YYYYMMDD)
    """
    if mode == "developers":
        q = urllib.parse.urlencode({"query": keyword, "display": TITLE_TOP_N, "start": 1, "sort": "sim"})
        url = f"{BLOG_API_DEVELOPERS}?{q}"
        headers = {
            "X-Naver-Client-Id": client_id,
            "X-Naver-Client-Secret": client_secret,
        }
        label = "네이버 개발자센터 검색 OpenAPI"
    else:
        q = urllib.parse.urlencode({"query": keyword, "display": TITLE_TOP_N, "start": 1, "sort": "sim", "format": "json"})
        url = f"{BLOG_API_HUB}?{q}"
        headers = {
            "X-NCP-APIGW-API-KEY-ID": client_id,
            "X-NCP-APIGW-API-KEY": client_secret,
        }
        label = "NAVER API HUB 블로그 검색"
    req = urllib.request.Request(url, headers=headers, method="GET")
    data = None
    for attempt in range(2):
        try:
            data = http_json(req)
            break
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503) and attempt == 0:
                time.sleep(1.5)
                continue
            body = e.read().decode("utf-8", "replace")[:500]
            raise RuntimeError(f"{label} 오류 HTTP {e.code}: {body}") from e
        except (urllib.error.URLError, TimeoutError) as e:  # 타임아웃·연결 끊김도 한 건 실패로
            if attempt == 0:
                time.sleep(1.5)
                continue
            raise RuntimeError(f"{label} 오류: {e}") from e
    data = data or {}
    rows = (data.get("items") or [])[:TITLE_TOP_N]
    nk = norm_kw(keyword).lower()
    now_dt = now or datetime.now(KST)
    cutoff = (now_dt - timedelta(days=FRESH_WINDOW_DAYS)).strftime("%Y%m%d")
    today_key = now_dt.strftime("%Y%m%d")
    match = 0
    fresh = 0
    for row in rows:
        title_plain = clean_text(row.get("title"))      # <b> 태그·&amp; 같은 HTML 엔티티 제거
        tn = "".join(title_plain.split()).lower()          # 공백 제거 비교
        if nk and nk in tn:
            match += 1
        pd = str(row.get("postdate") or "").strip()
        if len(pd) == 8 and pd.isdigit() and cutoff <= pd <= today_key:
            fresh += 1
    n = len(rows)
    return {
        "total": int(data.get("total") or 0),
        "titleMatchCount": match,
        "titleMatchRate": round(match / n, 2) if n else 0.0,
        "top10FreshCount": fresh,
        "top10Checked": n,
    }


def clean_text(s) -> str:
    """뉴스 제목·요약의 <b> 태그와 HTML 엔티티를 평문으로."""
    return html.unescape(re.sub(r"<[^>]+>", "", str(s or ""))).replace("\n", " ").strip()


def parse_pubdate(s):
    """뉴스 pubDate(RFC 822) → KST datetime. 해석 실패 시 None."""
    try:
        dt = email.utils.parsedate_to_datetime(str(s or ""))
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=KST)
        return dt.astimezone(KST)
    except Exception:
        return None


def news_signal(keyword: str, client_id: str, client_secret: str, now: datetime) -> dict:
    """NAVER API HUB 뉴스 검색(최신순 10건) → 최근 7일 기사 여부·표본 제목. 실패 시 예외."""
    q = urllib.parse.urlencode({"query": keyword, "display": 10, "start": 1, "sort": "date", "format": "json"})
    req = urllib.request.Request(NEWS_API_HUB + "?" + q, headers={
        "X-NCP-APIGW-API-KEY-ID": client_id, "X-NCP-APIGW-API-KEY": client_secret}, method="GET")
    data = http_json(req)
    rows = data.get("items") or []
    nk = norm_kw(keyword).lower()
    tokens = [t.lower() for t in str(keyword).split() if t]
    recent = 0
    latest_dt, latest_title = None, ""
    for row in rows:
        title = clean_text(row.get("title"))
        desc = clean_text(row.get("description"))
        hay = (title + " " + desc).replace(" ", "").lower()
        if nk and nk not in hay and not (len(tokens) > 1 and all(t in hay for t in tokens)):
            continue        # 키워드가 제목·요약에 없는 기사는 건너뜀
        pub = parse_pubdate(row.get("pubDate"))
        if pub is None:
            continue
        if latest_dt is None or pub > latest_dt:
            latest_dt, latest_title = pub, title
        if (now - pub).total_seconds() <= NEWS_WINDOW_DAYS * 86400:
            recent += 1
    return {
        "newsRecent7d": recent > 0,
        "newsCount7d": recent,
        "newsLatestDate": latest_dt.strftime("%Y-%m-%d") if latest_dt else "",
        "newsSampleTitle": latest_title[:80],
        "newsTotal": int(data.get("total") or 0),
    }


def trend_signal_batch(keywords: list[str], client_id: str, client_secret: str,
                       start_date: str, end_date: str) -> dict:
    """검색어트렌드(데이터랩) 일간 30일 — 최근 7일 평균 vs 직전 7일 평균 기울기(%). 최대 5그룹. 실패 시 예외."""
    names = [str(k)[:90] for k in keywords[:TREND_MAX_GROUPS]]
    body = json.dumps({
        "startDate": start_date, "endDate": end_date, "timeUnit": "date",
        "keywordGroups": [{"groupName": n, "keywords": [k]} for n, k in zip(names, keywords[:TREND_MAX_GROUPS])],
    }, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(DATALAB_API_HUB, data=body, method="POST", headers={
        "X-NCP-APIGW-API-KEY-ID": client_id, "X-NCP-APIGW-API-KEY": client_secret,
        "Content-Type": "application/json"})
    data = http_json(req)
    out = {}
    for res in data.get("results") or []:
        title = str(res.get("title") or "")
        ratios = [float(p.get("ratio") or 0.0) for p in (res.get("data") or [])]
        if len(ratios) < 14:
            out[title] = {"trendDelta": None, "trendRecent": None, "trendPrev": None}
            continue
        recent = sum(ratios[-7:]) / 7.0
        prev = sum(ratios[-14:-7]) / 7.0
        delta = round((recent - prev) / prev * 100.0, 1) if prev > 0 else None
        out[title] = {"trendDelta": delta, "trendRecent": round(recent, 1), "trendPrev": round(prev, 1)}
    return out


def pick_expansion_bases(pool: list[dict], max_bases: int, category_order: list[str]) -> list[dict]:
    """복합검색어 확장 조합의 베이스(머리 키워드)를 고른다.

    중형 머리(월 5,000~300,000회)와 대형 브랜드·포털(월 300,000회 초과~2,000만 회)을 번갈아,
    카테고리를 돌아가며 최대 max_bases개 — 공백 없음 · 2~6자 · 복합 접미어 없음 · 한글 포함.
    예: 콜레스테롤 · 전기차보험 · 무신사 · 다이소
    """
    mid: dict[str, list[dict]] = {}
    big: dict[str, list[dict]] = {}
    for c in pool:
        kw = str(c["kw"])
        nk = c["n"]
        v = int(c["volume"])
        if " " in kw or not (2 <= len(nk) <= 6):
            continue
        if any(s in nk for s in COMPOUND_SUFFIXES):
            continue
        if not any("가" <= ch <= "힣" for ch in kw):
            continue
        if v < 5000 or v > 20000000:
            continue
        (mid if v <= 300000 else big).setdefault(c["category"], []).append(c)
    for bucket in (mid, big):
        for cat in bucket:
            bucket[cat].sort(key=lambda c: (-int(c["volume"]), c["kw"]))
    cats = [c for c in category_order if c in mid or c in big]
    cats += [c for c in list(mid) + list(big) if c not in cats]
    pos_mid = {c: 0 for c in cats}
    pos_big = {c: 0 for c in cats}
    bases: list[dict] = []
    seen: set[str] = set()
    turn = 0
    while len(bases) < max_bases:
        moved = False
        first_mid = (turn % 2 == 0)
        for cat in cats:
            if len(bases) >= max_bases:
                break
            order = ((mid, pos_mid), (big, pos_big)) if first_mid else ((big, pos_big), (mid, pos_mid))
            for src, pos in order:
                q = src.get(cat) or []
                i = pos[cat]
                while i < len(q) and q[i]["n"] in seen:
                    i += 1
                pos[cat] = i
                if i < len(q):
                    c = q[i]
                    pos[cat] = i + 1
                    seen.add(c["n"])
                    bases.append(c)
                    moved = True
                    break
        turn += 1
        if not moved:
            break
    return bases


def measure_expansions(bases: list[dict], suffixes: list[str],
                       ad_key: str, ad_secret: str, customer_id: str) -> tuple[list[dict], list[dict], int]:
    """베이스 키워드 + 기능성 접미어 조합(예: 콜레스테롤+후기)을 검색광고 API로 실측 조회한다.

    각 호출이 돌려준 연관 키워드 전체가 아니라 '요청한 조합 그 자체'가 돌아온 경우만 취한다.
    반환: (실측된 조합 목록, 후보로 더할 수 있는 항목, 실패 묶음 수)
    실측 조합: {"kw", "n", "suffix", "base": 베이스 dict, "volume": int}
    """
    combos = []
    for b in bases:
        base_kw = str(b["kw"]).strip()
        for sfx in suffixes:
            combo_kw = f"{base_kw} {sfx}"
            combos.append({"kw": combo_kw, "n": norm_kw(combo_kw), "suffix": sfx, "base": b})
    by_norm: dict[str, list[dict]] = {}
    for cb in combos:
        by_norm.setdefault(cb["n"], []).append(cb)
    measured: list[dict] = []
    errors = 0
    for i in range(0, len(combos), 5):
        batch = combos[i:i + 5]
        try:
            rows = fetch_keywordstool([c["kw"] for c in batch], ad_key, ad_secret, customer_id)
        except Exception as e:  # 확장 조회 실패가 전체를 막지 않게
            errors += 1
            print(f"  ! 확장 조합 조회 실패({', '.join(c['kw'] for c in batch)}): {e}", file=sys.stderr)
            continue
        got: dict[str, int] = {}
        for row in rows:
            rk = str(row.get("relKeyword") or "").strip()
            if not rk:
                continue
            v = parse_count(row.get("monthlyPcQcCnt")) + parse_count(row.get("monthlyMobileQcCnt"))
            rn = norm_kw(rk)
            if rn not in got or v > got[rn]:
                got[rn] = v
        for c in batch:
            if c["n"] in got:
                measured.append({**c, "volume": got[c["n"]]})
        time.sleep(0.15)
    return combos, measured, errors


def select_compound_longtail(cands: list[dict], max_keywords: int, min_volume: int, max_volume: int,
                             bands: list[dict], category_order: list[str],
                             compound_share: float = DEFAULT_COMPOUND_SHARE) -> tuple[list[dict], dict]:
    """복합·소형(롱테일) 키워드 중심 선발.

    cands: [{"n": 정규화 키워드, "kw": 표시 키워드, "volume": 월 검색량, "category": 카테고리}, ...]
    1) 월 검색량 min_volume~max_volume(기본 300~50,000회)만 사용 — 초대형 단일 브랜드·포털어 제외
    2) 구간(기본 소형 300~5,000 / 중형 5,000~15,000 / 중대형 15,000~30,000 / 상한 30,000~50,000) 비중만큼 채운다
       · 구간 목표의 compound_share(기본 85%)는 복합검색어로, 나머지는 3자 이상 단일어로 채움(모자라면 서로 보충)
       · 구간 안에서 카테고리를 한 개씩 돌아가며(라운드로빈) 선발
       · 복합검색어 정렬: 강한 복합어(어절·접미어) → 구체 롱테일 → 검색량 큰 순
    3) 자리가 남으면 남은 구간 후보 → 상한 초과 후보(복합어 우선·상한에 가까운 순)로 보충
    """
    for c in cands:
        ci = compound_info(c["kw"])
        c["compound"] = ci["compound"]
        c["compoundKind"] = ci["kind"]
        c["compoundScore"] = ci["score"]
        c["hangul"] = ci["hangul"]

    in_range = [c for c in cands if min_volume <= int(c["volume"]) <= max_volume]
    over_cap = [c for c in cands if int(c["volume"]) > max_volume]

    cats = list(category_order)
    for c in in_range + over_cap:
        if c["category"] not in cats:
            cats.append(c["category"])

    band_comp: list[dict[str, list[dict]]] = [dict() for _ in bands]
    band_plain: list[dict[str, list[dict]]] = [dict() for _ in bands]
    rest_in: list[dict] = []
    plain_too_short = 0
    non_hangul = 0
    for c in in_range:
        v = int(c["volume"])
        if not c.get("hangul"):
            non_hangul += 1   # BMW530IXDRIVE·LOTTO6/45·97133-L1100 같은 영문·부품 코드 제외
            continue
        bi = next((i for i, b in enumerate(bands) if int(b["min"]) <= v < int(b["max"])), None)
        if bi is None:
            rest_in.append(c)
            continue
        if c["compound"]:
            band_comp[bi].setdefault(c["category"], []).append(c)
        elif char_len(c["kw"]) >= MIN_PLAIN_CHARS:
            band_plain[bi].setdefault(c["category"], []).append(c)
        else:
            plain_too_short += 1   # 2자 이하 넓은 단일어(복지·과일·외과·부기 등)는 넣지 않음

    def comp_key(c: dict):
        return (-int(c["compoundScore"]), -int(c["volume"]), c["kw"])

    def plain_key(c: dict):
        # 단일어 보충: 긴(구체적인) 단어 우선 → 검색량 큰 순
        return (-char_len(c["kw"]), -int(c["volume"]), c["kw"])

    for bi in range(len(bands)):
        for q in band_comp[bi].values():
            q.sort(key=comp_key)
        for q in band_plain[bi].values():
            q.sort(key=plain_key)
    rest_in_comp = sorted([c for c in rest_in if c["compound"]], key=comp_key)
    rest_in_plain = sorted([c for c in rest_in if not c["compound"] and char_len(c["kw"]) >= MIN_PLAIN_CHARS], key=plain_key)
    over_comp = sorted([c for c in over_cap if c["compound"]], key=lambda c: (-int(c["compoundScore"]), int(c["volume"]), c["kw"]))
    over_plain = sorted([c for c in over_cap if not c["compound"]], key=lambda c: (int(c["volume"]), c["kw"]))

    picked: set[str] = set()
    selected: list[dict] = []

    def drain(qd: dict[str, list[dict]], limit: int) -> int:
        """카테고리를 한 개씩 돌아가며 qd에서 최대 limit개를 선발한다. qd는 제자리에서 갱신."""
        if limit <= 0:
            return 0
        pos = {cat: 0 for cat in cats}
        added = 0
        while added < limit:
            moved = False
            for cat in cats:
                if added >= limit:
                    break
                q = qd.get(cat) or []
                i = pos[cat]
                while i < len(q) and q[i]["n"] in picked:
                    i += 1
                pos[cat] = i
                if i >= len(q):
                    continue
                pos[cat] = i + 1
                c = q[i]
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
    targets = [int(round(max_keywords * float(b.get("share", 0)))) for b in bands]
    while sum(targets) < max_keywords:
        for i in sorted(range(len(targets)), key=lambda i: -float(bands[i].get("share", 0))):
            if sum(targets) >= max_keywords:
                break
            targets[i] += 1
    while sum(targets) > max_keywords:
        for i in sorted(range(len(targets)), key=lambda i: -targets[i]):
            if sum(targets) <= max_keywords:
                break
            if targets[i] > 0:
                targets[i] -= 1

    for bi, target in enumerate(targets):
        if target <= 0:
            continue
        comp_quota = int(round(target * compound_share))
        got = drain(band_comp[bi], comp_quota)
        got += drain(band_plain[bi], target - got)
        if got < target:
            got += drain(band_comp[bi], target - got)   # 단일어가 모자라면 남은 복합어로 채움

    # 2) 남은 자리: 남은 구간의 복합어 → 단일어 → 구간 밖(상한 초과) 후보
    for bi in range(len(bands)):
        if len(selected) >= max_keywords:
            break
        drain(band_comp[bi], max_keywords - len(selected))
    for bi in range(len(bands)):
        if len(selected) >= max_keywords:
            break
        drain(band_plain[bi], max_keywords - len(selected))

    def take_list(lst: list[dict], limit: int) -> int:
        added = 0
        for c in lst:
            if added >= limit or len(selected) >= max_keywords:
                break
            if c["n"] in picked:
                continue
            picked.add(c["n"])
            selected.append(c)
            added += 1
        return added

    if len(selected) < max_keywords:
        take_list(rest_in_comp + rest_in_plain, max_keywords - len(selected))
    fallback_over_cap = 0
    if len(selected) < max_keywords:
        fallback_over_cap = take_list(over_comp + over_plain, max_keywords - len(selected))

    by_band = []
    for b in bands:
        lo, hi = int(b["min"]), int(b["max"])
        by_band.append({
            "name": b.get("name") or f"{lo:,}~{hi:,}",
            "min": lo, "max": hi, "share": float(b.get("share", 0)),
            "selected": sum(1 for c in selected if lo <= int(c["volume"]) < hi),
        })

    summary = {
        "strategy": "compound_longtail",
        "band": [min_volume, max_volume],
        "bands": by_band,
        "compound_share_target": compound_share,
        "pool_total": len(cands),
        "pool_in_band": len(in_range),
        "pool_compound": sum(1 for c in in_range if c["compound"] and c.get("hangul")),
        "pool_plain": sum(1 for c in in_range if not c["compound"] and c.get("hangul") and char_len(c["kw"]) >= MIN_PLAIN_CHARS),
        "pool_plain_too_short": plain_too_short,
        "pool_non_hangul": non_hangul,
        "pool_over_cap": len(over_cap),
        "compound_selected": sum(1 for c in selected if c["compound"]),
        "derived_selected": sum(1 for c in selected if c.get("derived_from")),
        "fallback_over_cap": fallback_over_cap,
        "tier_edges": [int(b["min"]) for b in bands] + [int(bands[-1]["max"])],
        "by_tier": [bb["selected"] for bb in by_band],
    }
    return selected, summary


def apply_percentile_grades(items: list[dict]) -> tuple[dict, dict]:
    """경쟁률 오름차순 실측 분포에서 백분위 컷을 계산해 등급을 매긴다.

    상위 10% S+ 천종산삼 · 상위 25% S 산삼 · 상위 50% A 영지 · 상위 75% B 더덕 · 나머지 C 도라지.
    cuts[g] = 그 등급의 마지막(가장 높은) 경쟁률 — 경쟁률 <= cuts[g] 이면 그 등급.
    """
    n = len(items)
    if n == 0:
        return {}, {}
    rs = sorted(float(it["ratio"]) for it in items)
    cuts: dict[str, float] = {}
    for g, p in PERCENTILE_CUTS:
        k = min(n, max(1, math.ceil(p * n)))
        cuts[g] = rs[k - 1]
    for it in items:
        r = float(it["ratio"])
        grade = "C"
        for g, _ in PERCENTILE_CUTS:
            if r <= cuts[g]:
                grade = g
                break
        it["grade"] = grade
    counts = {g: 0 for g in ("S+", "S", "A", "B", "C")}
    for it in items:
        counts[it["grade"]] += 1
    return cuts, counts


def alza_counts(items: list[dict]) -> dict:
    """알짜 분포 요약 — ratio 컷별·제목 빈틈별 개수와 최소/중간/최대 비율."""
    rs = [float(it["ratio"]) for it in items]
    tms = [int(it.get("titleMatchCount", 99)) for it in items]
    return {
        "total": len(items),
        "ratio_le_1": sum(1 for r in rs if r <= 1.0),
        "ratio_le_2": sum(1 for r in rs if r <= 2.0),
        "ratio_le_5": sum(1 for r in rs if r <= ALZA_RATIO_CUT),
        "title_match_le_2": sum(1 for t in tms if t <= 2),
        "title_match_le_3": sum(1 for t in tms if t <= TITLE_GAP_MAX),
        "title_match_avg": round(sum(tms) / len(tms), 2) if tms else 0.0,
        "ratio_min": round(min(rs), 4) if rs else 0.0,
        "ratio_median": round(sorted(rs)[len(rs) // 2], 4) if rs else 0.0,
        "ratio_max": round(max(rs), 4) if rs else 0.0,
    }


def select_alza(measured: list[dict], final_n: int, ratio_cut: float = ALZA_RATIO_CUT,
                gap_max: int = TITLE_GAP_MAX, gap_ratio_cap: float = ALZA_GAP_RATIO_CAP) -> tuple[list[dict], dict]:
    """스캔 측정 결과(기본 280개)에서 '알짜'만 골라 최종 수록(기본 150개)한다.

    정렬 우선순위: ratio 오름차순 → titleMatchCount 오름차순(제목 빈틈 우선) → 월 검색량 큰 순.
      1) ratio <= ratio_cut(5.0) 인 키워드가 final_n개 이상이면 → 그 안에서 정렬 상위 final_n개만 수록
      2) 부족하면 → ratio <= ratio_cut 전부 + titleMatchCount <= gap_max(3)이면서 ratio <= gap_ratio_cap(15.0)인
         키워드(제목 빈틈, ratio 순)를 더해 채움 — ratio가 너무 높은 '빈틈'(예: 100배 이상)은 넣지 않는다
      3) 그래도 모자라면 → 정렬 순서대로 마저 채움
    """
    def sort_key(it: dict):
        return (float(it["ratio"]), int(it.get("titleMatchCount", 0)), -int(it["monthlySearches"]),
                int(it["docCount"]), it["keyword"])

    ordered = sorted(measured, key=sort_key)
    le_cut = [it for it in ordered if float(it["ratio"]) <= ratio_cut]
    gap_added = 0
    if len(le_cut) >= final_n:
        picked = le_cut[:final_n]
        rule = "ratio_cut_only"
    else:
        picked = list(le_cut)
        chosen = {it["keyword"] for it in picked}
        for it in ordered:
            if len(picked) >= final_n:
                break
            if it["keyword"] in chosen:
                continue
            if int(it.get("titleMatchCount", 99)) <= gap_max and float(it["ratio"]) <= gap_ratio_cap:
                picked.append(it)
                chosen.add(it["keyword"])
                gap_added += 1
        for it in ordered:
            if len(picked) >= final_n:
                break
            if it["keyword"] in chosen:
                continue
            picked.append(it)
            chosen.add(it["keyword"])
        rule = "ratio_cut_plus_title_gap" if len(le_cut) else "ratio_order_fill"
    picked.sort(key=sort_key)
    summary = {
        "strategy": "alza_ratio_titlegap",
        "rule": rule,
        "measured": len(measured),
        "final": len(picked),
        "ratio_cut": ratio_cut,
        "title_gap_max": gap_max,
        "gap_ratio_cap": gap_ratio_cap,
        "title_gap_added": gap_added,
        "dropped": max(0, len(measured) - len(picked)),
        "measured_counts": alza_counts(measured),
        "final_counts": alza_counts(picked),
    }
    return picked, summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="키워드 심마니 데이터 수집(네이버 무료 API)")
    ap.add_argument("--seeds", default=str(DEFAULT_SEEDS))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--max-keywords", type=int, default=None,
                    help="블로그 API로 실제 측정(스캔)할 후보 키워드 수 (기본 seeds의 scan_keywords · 280)")
    ap.add_argument("--final-keywords", type=int, default=None,
                    help="알짜 선발 후 keywords.json에 수록할 키워드 수 (기본 seeds의 max_keywords · 150)")
    ap.add_argument("--min-volume", type=int, default=None, help="최소 월 검색량(기본 300)")
    ap.add_argument("--max-volume", type=int, default=None, help="최대 월 검색량 상한(기본 50,000 — 초대형 단일어 제외)")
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
    min_volume = args.min_volume if args.min_volume is not None else int(seeds_doc.get("min_monthly_volume", DEFAULT_MIN_VOLUME))
    max_volume = args.max_volume if args.max_volume is not None else int(seeds_doc.get("max_monthly_volume", DEFAULT_MAX_VOLUME))
    max_keywords = args.final_keywords if args.final_keywords is not None else int(seeds_doc.get("max_keywords", DEFAULT_MAX_KEYWORDS))
    scan_keywords = args.max_keywords if args.max_keywords is not None else int(seeds_doc.get("scan_keywords", DEFAULT_SCAN_KEYWORDS))
    scan_keywords = max(scan_keywords, max_keywords)
    compound_share = float(seeds_doc.get("compound_share", DEFAULT_COMPOUND_SHARE))
    bands_cfg = seeds_doc.get("volume_bands")
    if not bands_cfg:
        bands_cfg = [dict(b) for b in DEFAULT_BANDS]
    bands = []
    for b in bands_cfg:
        lo = max(int(b.get("min", min_volume)), int(min_volume))
        hi = min(int(b.get("max", max_volume)), int(max_volume))
        hi = max(hi, lo + 1)
        bands.append({"name": b.get("name") or f"{lo:,}~{hi:,}", "min": lo, "max": hi, "share": float(b.get("share", 0))})
    bands.sort(key=lambda b: b["min"])
    exp_cfg = seeds_doc.get("expansion") or {}
    exp_enabled = bool(exp_cfg.get("enabled", True))
    exp_suffixes = [str(s) for s in (exp_cfg.get("suffixes") or DEFAULT_EXPANSION_SUFFIXES) if str(s).strip()]
    exp_max_bases = int(exp_cfg.get("max_bases", DEFAULT_EXPANSION_BASES))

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

    now = datetime.now(KST)
    today = now.strftime("%Y-%m-%d")
    year = now.year

    # ---- 1a) 지난 시즌 자동 제외 (KST 오늘 날짜 기준) ----
    season_hits: dict[str, int] = {}
    kept = []
    for c in pool:
        hit = is_expired_season(c["kw"], now)
        if hit:
            season_hits[hit] = season_hits.get(hit, 0) + 1
            continue
        kept.append(c)
    season_excluded = len(pool) - len(kept)
    pool = kept
    if season_excluded:
        print(f"지난 시즌 자동 제외: {season_excluded}개 {season_hits} (기준일 {today} · 예: 크리스마스·산타·루돌프 12/26~10/31 제외)")

    pool_by_norm = {c["n"]: c for c in pool}

    # ---- 1b) 복합검색어 확장: 머리 키워드 + 기능성 접미어(후기·비교·방법·가격·추천)를 실측 조회 ----
    expansions_out: dict[str, list[dict]] = {}
    exp_summary = {"enabled": exp_enabled, "suffixes": exp_suffixes, "base_count": 0,
                   "combos_requested": 0, "measured": 0, "candidate_added": 0, "calls": 0, "errors": 0}
    if exp_enabled and exp_suffixes:
        bases = pick_expansion_bases(pool, exp_max_bases, category_order)
        exp_summary["base_count"] = len(bases)
        if bases:
            combos, measured, exp_errors = measure_expansions(bases, exp_suffixes, ad_key, ad_secret, customer_id)
            exp_summary["combos_requested"] = len(combos)
            exp_summary["calls"] = (len(combos) + 4) // 5
            exp_summary["errors"] = exp_errors
            exp_summary["measured"] = len(measured)
            for m in measured:
                vol = int(m["volume"])
                if vol < 10:      # '< 10' 같은 표본 부족 조합은 버린다
                    continue
                base_kw = str(m["base"]["kw"]).strip()
                expansions_out.setdefault(base_kw, []).append({
                    "suffix": m["suffix"], "keyword": m["kw"], "monthlySearches": vol,
                })
                n = m["n"]
                if min_volume <= vol <= max_volume and n not in pool_by_norm and not is_expired_season(m["kw"], now):
                    item = {
                        "n": n,
                        "kw": m["kw"],
                        "volume": vol,
                        "category": m["base"]["category"],
                        "derived_from": base_kw,
                        "derived_suffix": m["suffix"],
                    }
                    pool.append(item)
                    pool_by_norm[n] = item
                    exp_summary["candidate_added"] += 1
            for base_kw in expansions_out:
                order = {s: i for i, s in enumerate(exp_suffixes)}
                expansions_out[base_kw].sort(key=lambda x: (order.get(x["suffix"], 99), -x["monthlySearches"]))

    candidates, sel_summary = select_compound_longtail(
        pool, scan_keywords, min_volume, max_volume, bands, category_order, compound_share)

    print(f"검색광고 키워드도구: 씨앗 {ad_calls}회 호출 · 전체 후보 {len(pool):,}개(월 검색량 {min_volume:,} 이상)"
          + (f" · 실패 {ad_errors}묶음" if ad_errors else ""))
    print(f"복합 확장 실측: 베이스 {exp_summary['base_count']}개 × 접미어 {len(exp_suffixes)}개 = {exp_summary['combos_requested']}조합 · "
          f"실측 {exp_summary['measured']}개 · 후보 추가 {exp_summary['candidate_added']}개 · 호출 {exp_summary['calls']}회"
          + (f" · 실패 {exp_summary['errors']}묶음" if exp_summary["errors"] else ""))
    print(f"1차 스캔 후보 {len(candidates)}개 선발 — 월 검색량 {min_volume:,}~{max_volume:,}회 "
          f"구간별 {sel_summary['by_tier']} · 복합어 {sel_summary['compound_selected']}개 · 파생 {sel_summary['derived_selected']}개"
          f" · 상한 초과 보충 {sel_summary['fallback_over_cap']}개"
          f" (후보 풀: 범위 안 {sel_summary['pool_in_band']:,}개 중 복합어 {sel_summary['pool_compound']:,}개)")

    # ---- 2) 블로그 검색(display=10, sort=sim) → 문서수 + 상위 10개 제목 일치·신선도 (기본: NAVER API HUB) ----
    measured = []
    blog_calls = 0
    errors = 0
    for cand in candidates:
        kw = cand["kw"]
        monthly = int(cand["volume"])
        try:
            stats = fetch_blog_stats(kw, client_id, client_secret, api_mode, now)
            blog_calls += 1
        except Exception as e:  # 한 건 실패가 전체를 막지 않게
            errors += 1
            print(f"  ! '{kw}' 문서수·제목 일치 조회 실패: {e}", file=sys.stderr)
            continue
        docs = int(stats["total"])
        ratio = docs / monthly
        purpose = purpose_of(kw, cand["category"])
        it = {
            "keyword": kw,
            "category": cand["category"],
            "purpose": purpose,
            "compound": bool(cand.get("compound")),
            "compoundKind": cand.get("compoundKind", ""),
            "monthlySearches": monthly,
            "docCount": docs,
            "ratio": round(ratio, 4),
            "grade": grade_of(ratio),
            "titleMatchCount": int(stats["titleMatchCount"]),
            "titleMatchRate": float(stats["titleMatchRate"]),
            "top10FreshCount": int(stats["top10FreshCount"]),
            "title": title_for(kw, cand["category"], purpose, year),
            "checkedAt": today,
        }
        if cand.get("derived_from"):
            it["derivedFrom"] = cand["derived_from"]
            it["derivedSuffix"] = cand.get("derived_suffix", "")
        measured.append(it)
        if blog_calls % 20 == 0:
            print(f"  … {blog_calls}/{len(candidates)} 스캔 측정 완료")
        time.sleep(max(0.0, args.sleep))

    if not measured:
        print("수집된 키워드가 없어 keywords.json을 바꾸지 않습니다.", file=sys.stderr)
        return 1

    # ---- 2a) 알짜 선발: 스캔 측정치에서 ratio 오름차순 → 제목 빈틈(titleMatchCount 오름차순) 우선 ----
    items, alza_summary = select_alza(measured, max_keywords)
    fc = alza_summary["final_counts"]
    mc = alza_summary["measured_counts"]
    print(f"알짜 선발 {len(items)}개 / 스캔 측정 {len(measured)}개 — 규칙 {alza_summary['rule']} · "
          f"ratio≤1.0 {fc['ratio_le_1']} · ≤2.0 {fc['ratio_le_2']} · ≤{ALZA_RATIO_CUT:.1f} {fc['ratio_le_5']} · "
          f"제목 빈틈(≤{TITLE_GAP_MAX}/10) {fc['title_match_le_3']} · 최대 ratio {fc['ratio_max']}")
    print(f"  (제목 빈틈 우선 추가 {alza_summary['title_gap_added']}개 · 빈틈 비율 상한 {ALZA_GAP_RATIO_CAP:.1f} · 스캔 전체 {alza_summary['measured']}개 분포: "
          f"ratio≤1.0 {mc['ratio_le_1']} · ≤2.0 {mc['ratio_le_2']} · ≤{ALZA_RATIO_CUT:.1f} {mc['ratio_le_5']} · 제목 빈틈 {mc['title_match_le_3']} · 제목 일치 평균 {mc['title_match_avg']}/10)")

    # 등급: 오늘 실측(최종 수록분) 분포 백분위(고정 임계값 대신)
    cuts, by_grade = apply_percentile_grades(items)
    thresholds = {g: round(cuts[g], 4) for g, _ in PERCENTILE_CUTS}

    # ---- 2b) 뉴스·검색어트렌드 시그널 (선별 호출 · 실패해도 수집은 계속) ----
    trend_end = (now - timedelta(days=1)).date()
    trend_start = trend_end - timedelta(days=29)
    signals = {
        "news": {"enabled": True, "checked": 0, "recent7d": 0, "errors": 0, "window_days": NEWS_WINDOW_DAYS,
                 "api": NEWS_API_HUB},
        "trend": {"enabled": True, "checked": 0, "rising15": 0, "errors": 0, "rise_pct": TREND_RISE_PCT,
                  "start": trend_start.isoformat(), "end": trend_end.isoformat(), "time_unit": "date",
                  "api": DATALAB_API_HUB},
    }
    # 뉴스: homepan(홈판·핫이슈) 키워드만 — 최근 7일 기사 여부·표본 제목
    for it in [x for x in items if x["purpose"] == "homepan"][:NEWS_CHECK_MAX]:
        try:
            sig = news_signal(it["keyword"], client_id, client_secret, now)
            it.update(sig)
            signals["news"]["checked"] += 1
            if sig["newsRecent7d"]:
                signals["news"]["recent7d"] += 1
        except Exception as e:
            signals["news"]["errors"] += 1
            print(f"  ! 뉴스 신호 실패 '{it['keyword']}': {e}", file=sys.stderr)
        time.sleep(max(0.05, args.sleep))
    # 검색어트렌드: 상위(경쟁률순) 키워드 + homepan — 최근 7일 vs 직전 7일 기울기
    trend_targets: list[dict] = []
    seen_trend: set[str] = set()
    for it in items[:TREND_CHECK_TOP] + [x for x in items if x["purpose"] == "homepan"]:
        if it["keyword"] in seen_trend:
            continue
        seen_trend.add(it["keyword"])
        trend_targets.append(it)
    for i in range(0, len(trend_targets), TREND_MAX_GROUPS):
        batch = trend_targets[i:i + TREND_MAX_GROUPS]
        try:
            res = trend_signal_batch([b["keyword"] for b in batch], client_id, client_secret,
                                     trend_start.isoformat(), trend_end.isoformat())
        except Exception as e:
            signals["trend"]["errors"] += 1
            print(f"  ! 검색어트렌드 신호 실패({', '.join(b['keyword'] for b in batch)}): {e}", file=sys.stderr)
            continue
        for b in batch:
            sig = res.get(str(b["keyword"])[:90])
            if not sig:
                continue
            b.update(sig)
            signals["trend"]["checked"] += 1
            if sig.get("trendDelta") is not None and sig["trendDelta"] > TREND_RISE_PCT:
                signals["trend"]["rising15"] += 1
        time.sleep(max(0.05, args.sleep))

    print(f"뉴스 신호: homepan {signals['news']['checked']}개 조회 · 최근 {NEWS_WINDOW_DAYS}일 기사 있음 {signals['news']['recent7d']}개"
          + (f" · 실패 {signals['news']['errors']}건" if signals["news"]["errors"] else ""))
    print(f"검색어트렌드 신호: {signals['trend']['checked']}개 조회({trend_start.isoformat()}~{trend_end.isoformat()}) · 급상승(+{TREND_RISE_PCT:.0f}%↑) {signals['trend']['rising15']}개"
          + (f" · 실패 {signals['trend']['errors']}건" if signals["trend"]["errors"] else ""))

    by_purpose = {p: 0 for p in PURPOSE_KEYS}
    for it in items:
        by_purpose[it["purpose"]] += 1
    by_band = {}
    for b in bands:
        by_band[b["name"]] = sum(1 for it in items if b["min"] <= it["monthlySearches"] < b["max"])

    out = {
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "source": "naver_api",
        "method": "월 검색량 = 네이버 검색광고 키워드도구(PC+모바일, 반올림·'< 10'은 보수적 추정) · 발행 문서수 = "
                  + ("네이버 개발자센터 검색 OpenAPI 블로그 검색" if api_mode == "developers" else "NAVER API HUB 블로그 검색")
                  + " total · 경쟁률 = 문서수 ÷ 월 검색량 · 선발 = 월 검색량 "
                  + f"{min_volume:,}~{max_volume:,}회 범위의 복합·소형(롱테일) 키워드 중심"
                  + " · 복합어 = 2어절 이상·기능성 접미어(방법·후기·비교·추천·가격·주의사항…)·7자 이상 롱테일"
                  + " · 목적 = 카테고리+키워드 패턴 자동 분류(homepan 홈판·핫이슈 / shopping 쇼핑커넥트 / info 정보·검색)"
                  + f" · 스캔 = 후보 {scan_keywords}개를 블로그 검색(display={TITLE_TOP_N}, sort=sim)으로 측정해 문서수와 상위 {TITLE_TOP_N}개 글 제목 일치(titleMatchCount 0~{TITLE_TOP_N}, 태그·공백 제거 후 정확 포함·titleMatchRate) 및 최근 {FRESH_WINDOW_DAYS}일 글 수(top10FreshCount)를 함께 기록"
                  + f" · 알짜 선발 = 스캔 측정치에서 ratio 오름차순 → titleMatchCount 오름차순(제목 빈틈 우선) 상위 {max_keywords}개(ratio ≤ {ALZA_RATIO_CUT:.1f}가 충분하면 그 안에서만, 부족하면 titleMatchCount ≤ {TITLE_GAP_MAX}이면서 ratio ≤ {ALZA_GAP_RATIO_CAP:.1f}인 제목 빈틈을 더하고 나머지는 경쟁률 순으로 채움)"
                  + " · 등급 = 오늘 실측 분포 백분위(상위 10% S+ · 25% S · 50% A · 75% B · 나머지 C)",
        "grade_method": "percentile",
        "grade_basis": {
            "method": "percentile",
            "n": len(items),
            "rule": "경쟁률 오름차순 — 상위 10% S+ 천종산삼 · 상위 25% S 산삼 · 상위 50% A 영지 · 상위 75% B 더덕 · 나머지 C 도라지",
            "cuts": thresholds,
            "by_grade": by_grade,
        },
        "thresholds": thresholds,
        "fixed_thresholds": {g: t for g, t in FIXED_THRESHOLDS},
        "seed_count": sum(len(c.get("seeds", [])) for c in seeds_doc.get("categories", [])),
        "min_monthly_volume": min_volume,
        "max_monthly_volume": max_volume,
        "max_keywords": max_keywords,
        "scan_keywords": scan_keywords,
        "selection": sel_summary,
        "alza": alza_summary,
        "expansion": exp_summary,
        "expansions": expansions_out,
        "season_excluded": {
            "date": today,
            "count": season_excluded,
            "by_term": season_hits,
            "rules": [{"terms": list(t), "exclude_from": f"{s[0]:02d}-{s[1]:02d}", "exclude_to": f"{e[0]:02d}-{e[1]:02d}"}
                      for t, s, e in EXPIRED_SEASON_RULES],
            "note": "지난 시즌 키워드는 KST 오늘 날짜 기준으로 자동 제외 — 예: 크리스마스·성탄절·산타·루돌프·크리스마스트리 12/26~10/31, 추석 10/20~8/14, 설날 2/21~12/14. 수능은 연중 정보성 검색이 꾸준해 자동 제외하지 않음.",
        },
        "signals": signals,
        "counts": {
            "total": len(items),
            "by_grade": by_grade,
            "by_purpose": by_purpose,
            "by_band": by_band,
            "compound": sum(1 for it in items if it.get("compound")),
            "derived": sum(1 for it in items if it.get("derivedFrom")),
            "titleGap": sum(1 for it in items if int(it.get("titleMatchCount", 99)) <= TITLE_GAP_MAX),
            "ratioLe1": sum(1 for it in items if float(it["ratio"]) <= 1.0),
            "ratioLe2": sum(1 for it in items if float(it["ratio"]) <= 2.0),
            "ratioLe5": sum(1 for it in items if float(it["ratio"]) <= ALZA_RATIO_CUT),
        },
        "items": items,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"저장 완료: {out_path} · {len(items)}개 · 등급 {by_grade} · 목적 {by_purpose} · 구간 {by_band} · 복합어 {out['counts']['compound']}개 · "
          f"제목 빈툼(≤{TITLE_GAP_MAX}/10) {out['counts']['titleGap']}개 · ratio≤1 {out['counts']['ratioLe1']} · ≤2 {out['counts']['ratioLe2']}"
          + (f" · 실패 {errors}건" if errors else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
