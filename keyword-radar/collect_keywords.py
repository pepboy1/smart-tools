#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""키워드 심마니 v5 — 네이버 무료 API 데이터 수집 스크립트.

흐름
  1) 네이버 검색광고 '키워드도구'(keywordstool) → 월 검색량(PC + 모바일)과 연관 키워드
     + 머리 키워드에 접미어를 붙인 복합검색어 조합 실측(확장 — 일반 접미어 / 쇼핑 실물 접미어)
  2) NAVER API HUB 뉴스 검색(/search/v1/news) → 최근 1~3일 뉴스 제목에서 실시간 이슈 명사구를 뽑아
     검색광고 월 검색량으로 검증한 뒤 홈판·핫이슈(homepan) 후보에 동적으로 더한다
     (일회성 재난·사고·정치·범죄·민원 이슈는 HOMEPAN_EXCLUDE_PATTERNS로 제외).
  3) 블로그 검색 API(display=10, sort=sim) → 발행 문서수(total) + 상위 10개 글 제목 일치·신선도
     - 기본값: NAVER API HUB(네이버 클라우드 플랫폼) https://naverapihub.apigw.ntruss.com/search/v1/blog
       (헤더 X-NCP-APIGW-API-KEY-ID / X-NCP-APIGW-API-KEY)
     - NAVER_SEARCH_API_MODE=developers: 기존 네이버 개발자센터 openapi.naver.com
  4) 경쟁률 = 발행 문서수 ÷ 월 검색량 → 오늘 실측 분포 백분위 등급 S+ / S / A / B / C
     (등급 표기는 알파벳만 쓴다 — 상위 10% S+ · 상위 25% S · 상위 50% A · 상위 75% B · 나머지 C)
  5) 목적(homepan 홈판·핫이슈 / shopping 쇼핑커넥트 / info 정보·검색)별 목표 수량을 채워
     keyword-radar/keywords.json 으로 저장 (index.html이 자동으로 실측 데이터로 전환)

필요한 환경변수(둘 다 무료)
  - 네이버 검색광고: NAVER_AD_API_KEY(엑세스라이선스) · NAVER_AD_SECRET_KEY(비밀키) · NAVER_AD_CUSTOMER_ID
    (짧은 이름 API_KEY · SECRET_KEY · CUSTOMER_ID 도 인식)
  - NAVER API HUB(기본): NAVER_CLIENT_ID · NAVER_CLIENT_SECRET
  - 선택: NAVER_SEARCH_API_MODE = hub(기본값) | developers(기존 개발자센터 키 호환)

키가 없으면 아무것도 하지 않고 정상 종료(exit 0)한다 — 자동 실행에서 실패 메일이 가지 않도록.
표준 라이브러리만 사용한다.

v4 (2026-12-27) — 등급 알파벳 전용 · 목적별 3분류 정비 · 실물 상품·실시간 홈판 이슈 강화
  - 등급은 S+ · S · A · B · C 알파벳만 표시한다(한약재 별칭 없음).
  - 목적 분류(purpose_of)
      · 가전/쇼핑(SHOPPING_CATEGORY) = 실물 소비재(네이버 쇼핑·쿠팡 상품 링크를 붙일 수 있는 제품·식품·
        선물·용품) → shopping. 보험·금융·민원·교육·매장·의료·도박·날씨 재난은 SHOPPING_EXCLUDE_PATTERNS로
        차단하고, 제품 카테고리 키워드에도 적용되는 강한 제외는 SHOPPING_HARD_EXCLUDE_PATTERNS로 따로 둔다.
      · HOMEPAN_PATTERNS(시즌·방송·일정·운세·연말정산 등)와 뉴스 파생 후보 → homepan
      · 나머지 → info
  - HARD_EXCLUDE_PATTERNS: 고객센터·콜센터·전화번호·로또·복권·프로토·토토·인강·보험사·창업·매장·지점·
    시험접수·재난 날씨·포털·브랜드·차종명 단독어는 후보풀에서 아예 뺀다.
  - 뉴스 기반 홈판 씨앗(homepan_news): 주제 쿼리(연말정산·지원금·건강·다이어트·방송·넷플릭스·여행·신제품·
    스마트폰·전세·적금·설날·겨울방학·운세·맛집·편의점 신상 등)로 최근 window_days일 뉴스 제목을 모아
    명사구(1~2어)를 추출하고, 검색광고 API 월 검색량(300~50,000회)으로 검증해 후보에 더한다.
  - 목적별 수량: 스캔 후보는 scan_quota(homepan 60 · shopping 100 · info 120), 최종 수록은
    purpose_targets(homepan 26 · shopping 44 · info 80 = 150)로 채운 뒤 목적별 알짜(ratio 오름차순 →
    제목 빈틈 우선)로 고르고 남는 자리는 전체 알짜 순으로 채운다.
  - 실전 제목(title_for): 키워드 유형별(차이·비교 / 양식·다운로드 / 증상·원인 / 레시피 / 수리·관리 /
    정책·신청 / 제품·추천 / 이슈·편성표 / 방법 / 맛집·여행)로 바로 쓸 수 있는 블로그 제목 1줄.
  - 신호: homepan 키워드는 뉴스 검색으로 최근 7일 기사 여부(newsRecent7d·newsTitle), 상위 키워드+homepan은
    데이터랩 검색어트렌드로 최근 7일 vs 직전 7일 기울기(trendDelta) → 카드의 📰 최신이슈 / 📈 급상승 배지.

v5 (2026-12-28) — 2층 키워드 구조 · 중복 정규화 · 쇼핑커넥트 엄격 분류 · 발행 큐 카드
  - 2층 구조: 1층은 2~3단어 실측 코어 키워드(월 검색량·발행 문서수·제목 일치율·경쟁률 실측), 2층은 3~5단어
    확장 롱테일(제목·소제목 템플릿 — 검색광고 API가 4~5단어를 '<10'으로 뭉개므로 검색량을 지어내지 않고
    '미측정 템플릿'으로만 표기). 카드마다 쓸 제목 1개 + 소제목 3개 + 근거 한 줄을 만든다.
  - 최소 검색량 하한: 월 500회 미만은 수요 없는 죽은 키워드로 걸러낸다(seed_keywords.json min_monthly_volume).
  - 중복 정규화: 띄어쓰기·조사·어순·유의어(디비↔DB, 초등학교↔초등 등)·연도·일반 꼬리(추천·후기·비교…)만 다른
    키워드는 variant_key()로 묶어 대표 1개만 노출하고, 나머지는 카드의 '유사어 N개'로 접는다. 대표는 경쟁률(ratio)·
    제목 빈틈(titleMatchCount)이 좋은 표기 우선.
  - 주제별 노출 상한(theme_of): 로또·복권 1개, 보험·고객센터(보험사별) 2개, 연말정산 2개, 해돋이·일출 2개,
    넷플릭스 2개, 스키장 2개 등 같은 주제가 한 탭을 도배하지 않게 제한한다(초과분은 theme_capped에 기록).
  - 쇼핑커넥트 엄격 분류: 실물 상품 구매의도가 분명한 가전/쇼핑 카테고리만 shopping. 보험·금융·고객센터·콜센터·
    전화번호·다이렉트·인강·창업·매장·로또·조리법·효능 정보는 shopping에서 제외(info 또는 제외).
  - 쇼핑인사이트(NAVER API HUB /shopping/v1/category/keywords → 실패 시 /shopping/v1/categories 분야 추이로 폴백):
    쇼핑 키워드의 7일/30일 상대 클릭 추이를 쇼핑 점수·배지에 반영. 7일 표본이 얇으면 '30일 기준'으로 대체 표기.
  - 검색어트렌드도 60일을 받아 7일/30일 기울기를 함께 계산하고, 7일 표본이 얇으면 trendBasis='30d'로 표기.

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
# 쇼핑인사이트(NAVER API HUB) — 키워드별 트렌드가 기본, 실패/표본 없음이면 분야별 트렌드로 폴백
SHOPPING_INSIGHT_KEYWORDS_API = "https://naverapihub.apigw.ntruss.com/shopping/v1/category/keywords"
SHOPPING_INSIGHT_CATEGORIES_API = "https://naverapihub.apigw.ntruss.com/shopping/v1/categories"
TREND_WINDOW_DAYS = 60          # 검색어트렌드·쇼핑인사이트 조회 기간(일) — 7일/30일 기울기 동시 계산
TREND_THIN_MIN_DAYS = 5         # 최근 7일·직전 7일 중 값이 있는 날이 이보다 적으면 '7일 표본 얇음' → 30일 기준 대체
NEWS_WINDOW_DAYS = 7          # 최근 7일 내 뉴스가 있으면 '📰 최신이슈'
NEWS_CHECK_MAX = 40           # 뉴스 조회는 homepan(홈판·핫이슈) 키워드에만, 최대 40개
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
DEFAULT_MIN_VOLUME = 500
DEFAULT_MAX_VOLUME = 50000
DEFAULT_BANDS = [
    {"name": "소형", "min": 300, "max": 5000, "share": 0.50},
    {"name": "중형", "min": 5000, "max": 15000, "share": 0.30},
    {"name": "중대형", "min": 15000, "max": 30000, "share": 0.15},
    {"name": "상한", "min": 30000, "max": 50000, "share": 0.05},
]
DEFAULT_COMPOUND_SHARE = 0.85          # 구간 목표 중 복합검색어 몫(나머지는 단일어로 채움)
MIN_PLAIN_CHARS = 3                     # 단일어 보충은 3자 이상만('복지·과잉·외과' 같은 2자 넓은 단어 제외)
# 2~3어절 조합 확장(v4) — 베이스 28개 × 접미어(일반 12 / 쇼핑 실물 13) ≈ 340조합을 검색광고 API로 실측
DEFAULT_EXPANSION_SUFFIXES = ["후기", "비교", "가격", "방법", "단점", "차이", "원인", "효능", "양식", "사용법", "설치", "정리"]
# 실물 상품(가전/쇼핑·쇼핑커넥트) 베이스에 붙이는 구매 의도 접미어
DEFAULT_SHOPPING_SUFFIXES = ["추천", "순위", "비교", "선물세트", "가성비", "대용량", "소형", "미니", "1인용", "무선", "저소음", "원목", "겨울용"]
DEFAULT_EXPANSION_BASES = 28
# 쇼핑인사이트(쇼핑 클릭 추이) 분야 코드 — 네이버쇼핑 cat_id 최상위 분야. 키워드에 맞는 분야를 못 찾으면 디지털/가전.
SHOPPING_INSIGHT_CATS = (
    ("50000003", "디지털/가전", ("청소기", "가습기", "공기청정기", "스피커", "드라이어", "체중계", "보조배터리", "에어프라이어",
                          "식기세척기", "다리미", "제습기", "처리기", "분쇄기", "충전기", "모니터", "키보드", "마우스",
                          "노트북", "태블릿", "스마트워치", "이어폰", "헤드셋", "카메라", "tv", "냉장고", "세탁기", "건조기")),
    ("50000008", "생활/건강", ("영양제", "비타민", "마그네슘", "코엔자임", "오메가", "유산균", "물티슈", "세제", "섬유유연제",
                          "샴푸", "치약", "마스크", "소독", "방향제", "탈취제", "수납", "정리함", "매트", "이불", "베개",
                          "커튼", "수건", "핸드크림", "크림", "로션", "미백", "보습")),
    ("50000006", "식품", ("한우", "소고기", "돼지고기", "과일", "견과", "홍삼", "커피", "간식", "선물세트", "쌀", "김치")),
    ("50000000", "패션의류", ("패딩", "조끼", "코트", "자켓", "니트", "가디건", "티셔츠", "바지", "원피스", "양말")),
    ("50000001", "패션잡화", ("머플러", "목도리", "장갑", "가방", "지갑", "신발", "슬리퍼", "모자")),
    ("50000005", "출산/육아", ("기저귀", "분유", "유모차", "아기", "영아", "육아")),
    ("50000007", "스포츠/레저", ("캠핑", "등산", "낚시", "자전거", "헬스", "요가", "운동")),
    ("50000004", "가구/인테리어", ("원목", "책상", "의자", "소파", "수납장", "조명")),
)
DEFAULT_SHOPPING_CAT = "50000003"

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
    # v4 — 실전 블로그 글감 꼬리
    "양식", "다운로드", "동파", "복원", "해결", "편성표", "다시보기", "동결", "제설",
)

# 목적 분류(홈판·핫이슈 / 쇼핑커넥트 / 정보·검색) — 카테고리 + 키워드 패턴 기반 자동 태깅
PURPOSE_KEYS = ("homepan", "shopping", "info")
# 목적별 수량 목표 — 최종 수록(max_keywords 150)과 스캔 후보(scan_keywords 280)를 목적별로 나눠 채운다.
DEFAULT_PURPOSE_TARGETS = {"homepan": 26, "shopping": 44, "info": 80}
DEFAULT_SCAN_QUOTA = {"homepan": 60, "shopping": 100, "info": 120}
# 실물 소비재(네이버 쇼핑·쿠팡 상품 링크를 붙일 수 있는 제품·식품·선물·용품) 카테고리 이름
SHOPPING_CATEGORY = "가전/쇼핑"
HOMEPAN_PATTERNS = (
    "크리스마스", "연말", "연초", "새해", "설날", "설연휴", "추석", "명절", "연휴", "휴가", "방학", "개학",
    "수능", "개봉", "출시", "신작", "컴백", "시즌", "티저", "예고편", "예매", "축제", "페스티벌", "콘서트",
    "전시", "공연", "드라마", "영화", "예능", "아이돌", "월드컵", "올림픽", "환율", "금리",
    "한파", "논란", "화제", "트렌드", "유행",
    "블랙프라이데이", "송년", "신년", "카운트다운", "해맞이", "해돋이", "일출", "떡국", "벚꽃", "단풍",
    "연말정산", "정미년", "병오년",
    # v4 — 방송·편성·운세
    "편성표", "방송", "다시보기", "넷플릭스", "OTT", "티빙", "토정비결", "신년운세",
)
# homepan에서 거르는 일회성 재난·사고·정치·범죄·민원·보험·고객센터 이슈 (뉴스 제목 명사구에도 적용)
HOMEPAN_EXCLUDE_PATTERNS = (
    "폭설", "대설", "눈길", "제설", "빙판", "교통사고", "사고", "추락", "충돌", "화재", "지진", "산불", "홍수",
    "태풍", "폭염", "한파특보", "미세먼지", "날씨",
    "살인", "폭행", "성폭력", "구속", "체포", "재판", "판결", "선고", "탄핵", "사망", "별세", "부고", "실종",
    "숨져", "부상", "사기", "횡령", "마약",
    "선거", "후보", "여론조사", "국회", "대통령", "장관", "검찰", "경찰", "법원", "압수수색", "영장", "파업",
    "집회", "시위",
    "보험", "고객센터", "콜센터", "전화번호", "상담원",
)
# 쇼핑커넥트 오분류 차단 블랙리스트 — 이런 단어가 들어간 키워드는 쇼핑커넥트로 분류하지 않는다.
SHOPPING_EXCLUDE_PATTERNS = (
    # 보험·금융·민원
    "보험", "손해보험", "생명보험", "화재", "다이렉트", "고객센터", "콜센터", "상담원", "전화번호", "사고접수",
    "대출", "금리", "신용", "카드발급", "적금", "예금", "연금", "주식", "증시", "주가", "코인", "환율", "부동산",
    "청약", "분양", "전세", "월세", "임대", "세금", "연말정산", "환급",
    # 교육·학원·인강
    "인강", "메가스터디", "엠베스트", "대성마이맥", "이투스", "EBS", "학원", "과외", "학습지", "자격증", "시험",
    "수능", "토익", "기출", "강의",
    # 매장·창업·서비스·행정
    "창업", "가맹", "프랜차이즈", "매장", "지점", "영업시간", "위치", "가는길", "주차", "예약", "접수", "발급",
    "조회", "계산기", "모의계산", "신청", "조건", "자격", "방법", "후기", "비교견적", "자동차가격", "신차", "중고차",
    "리스", "렌트카", "전기차가격", "병원", "의원", "한의원", "약국", "치과", "성형", "로또", "복권", "프로토",
    "토토", "날씨", "폭설", "한파특보", "지진",
)
# 실물 상품 카테고리(가전/쇼핑) 키워드에도 적용하는 강한 제외 — 위 목록에서 '방법·후기·위치·영업시간·주차' 같은
# 일반 단어를 뺀 것. 상품 키워드(예: '가습기 후기')는 살리고 보험·금융·교육·매장·의료·도박·재난만 막는다.
SHOPPING_HARD_EXCLUDE_PATTERNS = (
    "보험", "화재", "다이렉트", "고객센터", "콜센터", "상담원", "전화번호", "사고접수", "대출", "금리", "신용",
    "카드발급", "적금", "예금", "연금", "주식", "증시", "주가", "코인", "환율", "부동산", "청약", "분양", "전세",
    "월세", "임대", "세금", "연말정산", "환급",
    "인강", "메가스터디", "엠베스트", "대성마이맥", "이투스", "EBS", "학원", "과외", "학습지", "자격증", "시험",
    "수능", "토익", "기출", "강의",
    "창업", "가맹", "프랜차이즈", "매장", "지점", "예약", "접수", "발급", "조회", "계산기", "모의계산", "신청",
    "자격", "비교견적", "자동차가격", "신차", "중고차", "리스", "렌트카", "전기차가격", "병원", "의원", "한의원",
    "약국", "치과", "성형", "로또", "복권", "프로토", "토토", "날씨", "폭설", "한파특보", "지진",
    # v4.1 — 진료·접종·약 정보는 상품이 아니다
    "예방접종", "백신", "주사", "비아그라", "팔팔정", "보청기", "독감", "폐렴", "대상포진", "변비약", "검진", "시술", "수술",
    "처방", "임플란트", "틀니", "치료", "면역",
    # v4.1 — 영양·효능·증상 정보 키워드도 상품 링크용이 아니다
    "효능", "복용", "부작용", "증상", "원인", "수치", "많은음식", "칼로리", "레시피", "다이어트",
    # v5 — 조리법·활용법은 상품이 아니라 정보 글감(예: 에어프라이어고구마)
    "조리법", "만드는법", "끓이는법", "먹는법", "에어프라이어고구마", "에어프라이어감자", "에어프라이어계란",
    "전자레인지계란", "보관법", "손질법", "활용법",
    # v5.1 — 'OO브랜드'는 구매의도가 아닌 비교·정보 글감이라 쇼핑커넥트에서 뺀다
    "브랜드",
)
# '리스'는 자동차 리스를 뜻하므로 구리스·리스키 같은 동음 단어는 제외 판정에서 뺀다.
SHOPPING_PATTERN_EXCEPTIONS = {"리스": ("구리스", "리스키")}
# 이 말로 끝나는 키워드는 상품 카테고리여도 쇼핑커넥트로 보지 않는다 (예: '마그네슘음식').
SHOPPING_SUFFIX_EXCLUDE = ("음식", "세척", "제거", "주기", "청소", "요리")
# 후보풀에서 아예 빼는 저품질 키워드 — 민원·고객센터·로또·복권·인강 브랜드·보험사·창업·매장·재난·포털·브랜드 단독어
HARD_EXCLUDE_PATTERNS = (
    # 민원·고객센터·전화번호
    "고객센터", "콜센터", "상담원", "전화번호", "사고접수", "1대1문의",
    # 로또·복권·도박
    "로또", "복권", "프로토", "토토", "당첨번호", "당첨확인", "예상번호", "당첨금", "당첨조회",
    # 인강·학원·교재 브랜드
    "인강", "메가스터디", "엠베스트", "대성마이맥", "이투스", "EBS", "이비에스", "나비효과", "신사고",
    # 보험사·금융 민원
    "손해보험", "생명보험", "화재보험", "자동차보험", "실비보험", "보험료", "보험사", "다이렉트",
    # 창업·가맹·매장·지점
    "창업", "가맹점", "프랜차이즈", "매장", "지점",
    # 시험 접수
    "원서접수", "시험접수",
    # 의약품 브랜드
    "팔팔정",
    # 재난·날씨
    "폭설", "대설", "한파특보", "폭염", "태풍", "장마", "미세먼지", "지진", "산불",
    # 포털·브랜드·차종명 단독어 (경쟁 의미 없는 검색어)
    "무신사", "올리브영", "유니클로", "다이소", "코스트코", "트레이더스", "지그재그", "에이블리", "29CM", "SSG",
    "오아시스마켓", "호갱노노", "LH청약", "굿닥", "예방접종도우미", "알바몬", "잡코리아", "알바천국", "워크넷",
    "고용24", "동행복권", "홈택스", "국민신문고", "복지로", "빽다방", "파파존스", "도미노피자", "메가커피",
    "컴포즈커피", "배달의민족", "요기요", "쿠팡이츠", "마켓컬리", "성심당", "이케아",
    "테슬라", "볼보", "벤츠", "포르쉐", "아이오닉", "폴스타", "BYD", "쏘렌토", "싼타페", "스포티지", "투싼",
    "셀토스", "그랜저", "카니발", "팰리세이드", "아르카나", "콜레오스", "캐스퍼", "코나", "모델Y",
)

# v5.1 — 반복형 연락처·번호 조회 제외 목록(설정 가능) — 업체명만 바꾼 반복형(보험사·은행·카드사 전화번호·고객센터·콜센터,
# 로또 당첨번호 등)은 정보 가치가 낮고 목록을 채우므로 후보풀에서 뺀다. seed_keywords.json의 repeat_exclude.patterns로
# 추가·수정할 수 있다(예: 나중에 '로또번호' 같은 반복 유형을 config에 한 줄만 더하면 다음 실행부터 반영).
DEFAULT_REPEAT_EXCLUDE_PATTERNS = (
    "전화번호", "고객센터", "콜센터", "대표번호", "상담원", "사고접수", "1대1문의",
    "로또번호", "로또당첨번호", "당첨번호", "당첨확인", "예상번호", "당첨금", "당첨조회",
)
REPEAT_EXCLUDE_PATTERNS: list[str] = list(DEFAULT_REPEAT_EXCLUDE_PATTERNS)
# 연락처 조회 반복형 판별 — 같은 주제(업체명만 다른 전화번호·고객센터 등)는 한 묶음(상한 1)으로 접는다
CONTACT_LOOKUP_PATTERNS = ("전화번호", "고객센터", "콜센터", "대표번호", "상담원", "사고접수")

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
# 쓰지 않기로 한 단어(등급 별명 등)가 검색 키워드로 섞이지 않게 거르는 조각 — 문서에 단어가 그대로 적히지 않도록 조각으로 결합한다.
BANNED_WORD_FRAGMENTS = (
    "".join(("산", "삼")), "".join(("도", "라", "지")), "".join(("더", "덕")),
    "".join(("영", "지")), "".join(("빈", "집")),
)

SHOPPING_PATTERNS = (
    "추천", "가격", "비교", "후기", "리뷰", "할인", "세일", "쿠폰", "단가", "최저가", "가성비", "구매", "판매",
    "배송", "반품", "교환", "견적", "요금제", "특가", "공동구매", "체험단", "선물세트", "세트", "선물", "싸게",
    "가격대", "출고", "할부", "사이즈", "순위",
)
# 위 쇼핑 패턴으로 shopping을 붙일 수 있는 카테고리 — 맛집/요리·여행/방송·교육/취업·금융/정책·생활/정보·자동차의
# 장소·콘텐츠·행정 키워드(맛집 추천·견적서 양식·차량 가격…)가 쇼핑으로 오분류되지 않게, 실물 상품이 실제로 섞이는
# 카테고리만 허용한다. (실물 상품 씨앗은 가전/쇼핑 카테고리에 모여 있다)
PATTERN_SHOPPING_CATEGORIES = ("건강/의학", "육아/반려동물")
CAR_SHOPPING_PATTERNS = (
    "신차", "중고차", "시세", "할부", "리스", "렌트", "출고",
)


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


def is_hard_excluded(keyword: str) -> bool:
    """후보풀에서 아예 빼는 저품질 키워드(고객센터·로또·인강·보험사·창업·매장·재난·브랜드 단독어·금지 단어·반복형 제외목록)."""
    ku = norm_kw(keyword)
    if any(norm_kw(w) in ku for w in BANNED_WORD_FRAGMENTS):
        return True
    if any(norm_kw(p) in ku for p in REPEAT_EXCLUDE_PATTERNS):
        return True
    return any(norm_kw(p) in ku for p in HARD_EXCLUDE_PATTERNS)


def is_homepan_excluded(keyword: str) -> bool:
    """홈판·핫이슈에서 거르는 일회성 재난·사고·정치·범죄·민원·보험·고객센터 이슈."""
    ku = norm_kw(keyword)
    return any(norm_kw(p) in ku for p in HOMEPAN_EXCLUDE_PATTERNS)


def _excl_hit(ku: str, patterns) -> bool:
    for p in patterns:
        pn = norm_kw(p)
        if pn and pn in ku:
            ex = SHOPPING_PATTERN_EXCEPTIONS.get(p)
            if ex and any(e in ku for e in ex):
                continue
            return True
    return False


def shopping_excluded(keyword: str, product_category: bool = False) -> bool:
    """쇼핑커넥트 제외 판정 — product_category(가전/쇼핑) 키워드에는 강한 제외만 적용한다."""
    ku = norm_kw(keyword)
    if any(ku.endswith(norm_kw(x)) for x in SHOPPING_SUFFIX_EXCLUDE):
        return True
    if _excl_hit(ku, SHOPPING_HARD_EXCLUDE_PATTERNS):
        return True
    if product_category:
        return False
    return _excl_hit(ku, SHOPPING_EXCLUDE_PATTERNS)


# 부분 문자열 오탐 방지 — 이 단어가 함께 있으면 홈판 패턴으로 보지 않는다 (예: '연휴' ↔ '자연휴양림').
HOMEPAN_PATTERN_EXCEPTIONS = {"연휴": ("휴양림",)}


def homepan_pattern_hit(kc: str) -> bool:
    for p in HOMEPAN_PATTERNS:
        pn = norm_kw(p)
        if pn and pn in kc:
            ex = HOMEPAN_PATTERN_EXCEPTIONS.get(p)
            if ex and any(e in kc for e in ex):
                continue
            return True
    return False


def purpose_of(keyword: str, category: str) -> str:
    """목적 자동 분류: homepan(홈판·핫이슈) / shopping(쇼핑커넥트) / info(정보·검색).

    - 가전/쇼핑(실물 소비재) 카테고리는 강한 제외(SHOPPING_HARD_EXCLUDE_PATTERNS)에 걸리지 않으면 shopping.
    - HOMEPAN_PATTERNS·뉴스 파생은 homepan (일회성 사고·정치·민원·보험은 제외).
    - 그 밖에 쇼핑 패턴(추천·가격·비교·후기…)은 실물 상품이 섞이는 카테고리(PATTERN_SHOPPING_CATEGORIES)에서만
      shopping으로 보고, SHOPPING_EXCLUDE_PATTERNS에 걸리면 shopping이 아니다.
    """
    kc = norm_kw(keyword)
    product_cat = (category == SHOPPING_CATEGORY)
    blocked = shopping_excluded(keyword, product_cat)
    if product_cat and not blocked:
        return "shopping"
    if not is_homepan_excluded(keyword) and homepan_pattern_hit(kc):
        return "homepan"
    if (not blocked and category in PATTERN_SHOPPING_CATEGORIES
            and any(norm_kw(p) in kc for p in SHOPPING_PATTERNS)):
        return "shopping"
    if not blocked and category == "자동차/모빌리티" and any(norm_kw(p) in kc for p in CAR_SHOPPING_PATTERNS):
        return "shopping"
    return "info"


# ============================================================================
# v5 — 중복 정규화(변형 클러스터) · 주제별 노출 상한
# ============================================================================
# 유의어만 다른 표기 — 정규화 키에서 같은 말로 묶는다. (예: 디비손해보험 ↔ DB손해보험, 초등학교 ↔ 초등)
VARIANT_SYNONYMS = (
    ("디비", "db"), ("케이비", "kb"), ("엔에이치", "nh"),
    ("초등학교", "초등"), ("초등학생", "초등"), ("초등부", "초등"),
    ("실수령액", "실수령"), ("당첨번호", "번호"),
)
# 일반 꼬리 — 어근이 같으면 같은 변형으로 본다 (예: 집들이선물 ↔ 집들이선물추천)
VARIANT_TRAILING_SUFFIXES = ("추천", "후기", "비교", "가격", "순위", "정리", "총정리", "방법", "사용법", "최저가", "가성비", "할인", "세일", "특가")
# 여러 글자 조사만 뗀다 (한 글자 조사는 '제주도→제주' 같은 오탐을 막기 위해 뗘지 않는다)
VARIANT_JOSA_MULTI = ("에서는", "으로는", "이라고", "이라는", "이라도", "에서도", "에게는", "에서", "에게", "으로", "까지", "부터", "보다", "처럼", "이란", "라는", "이나", "이랑", "하고", "이며", "이고")

# 주제별 노출 상한 — 같은 주제가 한 탭을 도배하지 않게 제한한다. (테마 이름, 최대 개수, 포함 패턴)
THEME_RULES = (
    ("로또·복권", 1, ("로또", "복권", "프로토", "토토", "당첨번호", "당첨확인", "예상번호", "로또실수령")),
    ("연말정산", 2, ("연말정산",)),
    ("해돋이·일출", 2, ("해돋이", "해맞이", "일출")),
    ("넷플릭스", 2, ("넷플릭스",)),
    ("OTT 신작", 2, ("디즈니플러스", "티빙", "웨이브", "왓챠", "쿠팡플레이", "애플TV")),
    ("스키장", 2, ("스키장", "스키")),
    ("청소기", 3, ("청소기",)),
    ("마그네슘", 2, ("마그네슘",)),
    ("경량패딩", 2, ("경량패딩",)),
    ("가습기", 2, ("가습기",)),
    ("제습기", 2, ("제습기",)),
    ("입학선물", 2, ("입학선물", "입학준비물", "입학 준비물")),
)
# 보험사·고객센터·전화번호류 — 보험사별로 묶어 같은 보험사 최대 2개(대표 1 + 다른 상담 종류 1)
INSURER_NAMES = (
    "DB손해보험", "삼성화재", "현대해상", "KB손해보험", "메리츠화재", "한화손해보험", "흥국화재",
    "롯데손해보험", "캐롯손해보험", "하나손해보험", "AXA", "농협손해보험", "NH농협손해보험",
    "삼성생명", "한화생명", "교보생명", "신한라이프", "미래에셋생명", "동양생명", "KB라이프", "DB생명",
)
INSURANCE_HINTS = ("보험", "고객센터", "콜센터", "상담원", "전화번호", "사고접수", "다이렉트")


def variant_key(keyword: str) -> str:
    """중복 정규화 키 — 띄어쓰기·조사·어순·유의어·연도·일반 꼬리(추천·후기…)만 다른 키워드를 같은 키로 묶는다.

    예: '로또 번호' · '번호 로또' · '로또번호' → 같은 키, '디비손해보험고객센터' ↔ 'DB손해보험고객센터',
        '초등학교입학선물' · '초등입학선물' · '초등학생입학선물' → 같은 키, '집들이선물' ↔ '집들이선물추천'.
    """
    kw = str(keyword or "").strip().lower()
    toks = [t for t in re.split(r"[\s\-_/]+", kw) if t]
    out: list[str] = []
    for t in toks:
        for suf in VARIANT_JOSA_MULTI:
            if t.endswith(suf) and len(t) - len(suf) >= 2:
                t = t[:-len(suf)]
                break
        for a, b in VARIANT_SYNONYMS:
            t = t.replace(a, b)
        t = re.sub(r"(19|20)\d{2}", "", t)
        if t in VARIANT_TRAILING_SUFFIXES:
            continue
        for sx in VARIANT_TRAILING_SUFFIXES:
            if t.endswith(sx) and len(t) > len(sx) + 1:
                t = t[:-len(sx)]
                break
        if t:
            out.append(t)
    return "".join(sorted(out))


def theme_of(keyword: str) -> tuple[str, int]:
    """주제(테마) 키와 노출 상한 — 같은 주제가 탭을 도배하지 않게 한다. 없으면 ('', 0)."""
    kc = norm_kw(keyword)
    # 업체명만 바꾼 전화번호·고객센터·콜센터 반복형은 한 묶음(대표 1개)으로 접는다
    if any(x in kc for x in CONTACT_LOOKUP_PATTERNS):
        return ("연락처 조회", 1)
    if any(x in kc for x in INSURANCE_HINTS):
        kc_db = kc.replace("디비", "DB")
        for ins in INSURER_NAMES:
            if norm_kw(ins) in kc_db:
                return ("보험:" + norm_kw(ins), 2)
        return ("보험·고객센터", 2)
    for name, cap, pats in THEME_RULES:
        if any(norm_kw(p) in kc for p in pats):
            return (name, cap)
    return ("", 0)


def _rep_sort_key(it: dict):
    """대표어 선정 기준 — 경쟁률(ratio) 좋은 순 → 제목 빈틈(titleMatchCount) 좋은 순 → 검색량 큰 순."""
    return (float(it.get("ratio", 999)), int(it.get("titleMatchCount", 99)),
            -int(it.get("monthlySearches", 0)), str(it.get("keyword", "")))


def cluster_measured_items(measured: list[dict], pool_variants: dict | None = None) -> tuple[list[dict], dict]:
    """같은 variant_key 항목을 대표 1개로 묶는다. 묶인 변형은 대표의 variants(유사어)에 접는다.

    대표는 _rep_sort_key(경쟁률 · 제목 빈틈 · 검색량) 순으로 뽑는다.
    pool_variants: {(purpose, variant_key): [{'keyword','volume'}]} — 스캔되지 않아 실측은 없지만 풀에 있던 변형.
    """
    groups: dict[tuple, list[dict]] = {}
    order: list[tuple] = []
    for it in measured:
        k = (it.get("purpose") or "info", variant_key(it["keyword"]))
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(it)
    kept: list[dict] = []
    folded: list[dict] = []
    for k in order:
        g = groups[k]
        g.sort(key=_rep_sort_key)
        rep = g[0]
        variants: list[dict] = []
        for v in g[1:]:
            variants.append({
                "keyword": v["keyword"], "monthlySearches": int(v["monthlySearches"]),
                "docCount": int(v["docCount"]), "ratio": float(v["ratio"]),
                "titleMatchCount": int(v.get("titleMatchCount", 0)), "measured": True,
            })
            folded.append({"keyword": v["keyword"], "foldedInto": rep["keyword"], "purpose": k[0]})
        seen_kw = {rep["keyword"].strip().lower()} | {v["keyword"].strip().lower() for v in variants}
        for pv in ((pool_variants or {}).get(k) or []):
            pk = str(pv.get("keyword") or "").strip()
            if not pk or pk.lower() in seen_kw:
                continue
            seen_kw.add(pk.lower())
            variants.append({"keyword": pk, "monthlySearches": int(pv.get("volume") or 0), "measured": False})
        rep["clusterKey"] = k[1]
        rep["clusterSize"] = 1 + len(variants)
        rep["variants"] = variants[:8]
        rep["variantsTruncated"] = max(0, len(variants) - 8)
        kept.append(rep)
    summary = {
        "total_before": len(measured), "total_after": len(kept),
        "folded_count": len(folded),
        "clusters_with_variants": sum(1 for it in kept if int(it.get("clusterSize", 1)) > 1),
        "examples": folded[:20],
    }
    return kept, summary


def apply_theme_cap(items: list[dict], default_cap: int = 2) -> tuple[list[dict], dict]:
    """같은 주제(theme_of)가 한 목적 탭에 차지하는 수를 상한(기본 2 · 로또 1 · 청소기 3)으로 제한한다."""
    theme_groups: dict[tuple, list[dict]] = {}
    for it in items:
        th, cap = theme_of(it["keyword"])
        it["themeKey"] = th
        it["themeCap"] = cap
        if th:
            theme_groups.setdefault((it.get("purpose") or "info", th), []).append(it)
    drop: set[int] = set()
    capped: list[dict] = []
    by_theme: dict[str, int] = {}
    for (purpose, th), g in theme_groups.items():
        cap = max(1, int(g[0].get("themeCap") or default_cap))
        if len(g) <= cap:
            continue
        keep = sorted(g, key=_rep_sort_key)[:cap]
        keep_ids = {id(x) for x in keep}
        for it in g:
            if id(it) in keep_ids:
                continue
            drop.add(id(it))
            capped.append({"keyword": it["keyword"], "theme": th, "purpose": purpose,
                           "monthlySearches": int(it["monthlySearches"]), "ratio": float(it["ratio"])})
            by_theme[th] = by_theme.get(th, 0) + 1
    kept = [it for it in items if id(it) not in drop]
    summary = {"cap_default": default_cap, "capped_count": len(capped), "by_theme": by_theme, "examples": capped[:20]}
    return kept, summary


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


# ============================================================================
# v5.7 — 세부 품목명 정규화·확장 규칙 (브랜드 + 포괄 대분류 1단어 → 브랜드 + 세부 품목)
# ============================================================================
# 사용자 피드백(2026-12-30): "키워드가 좀 모호해 샤크청소기 보다는 샤크 무선청소기가 낫고 거기에
# 에보파워 플러스 등이 붙으면 더 나을거 같아 … jbl스피커는 jbl블루투스스피커 고, 플립, 펄스, 차지
# 등의 하부 키워드가 붙으면 더 나을거 같아".
#  1) 포괄 상위어(genericHead) 판별 → 스캔 후보에서 감점(-1)·정제(세부 품목이 풀에 있으면 제외)
#  2) 세부 품목·모델명 조합(specificProduct) 가점(+3 — 일반 복합어 2 · 롱테일 1 · 단일어 0 보다 높게)
#  3) 최종 카드에 refinedKeyword(표기 추천) · subKeywords(실제 국내 유통 라인업, 검색량 미측정) 부착
GENERIC_CATEGORY_WORDS = (
    "청소기", "스피커", "이어폰", "헤드폰", "가습기", "제습기", "공기청정기", "청정기", "체중계",
    "드라이어", "드라이기", "다리미", "마사지기", "에어프라이어", "정수기", "선풍기", "밥솥",
    "면도기", "칫솔", "키보드", "마우스", "모니터", "태블릿", "스마트워치", "보조배터리",
)
# 포괄 대분류 앞에 붙는 수식어(브랜드가 아님) — '바디드라이어'·'차량용청소기' 같은 상품 분류어를 브랜드로 오인하지 않게.
GENERIC_MODIFIER_PREFIXES = (
    "차량용", "업소용", "무선", "로봇", "스팀", "핸디", "미니", "대용량", "유아", "캠핑", "휴대용",
    "가정용", "사무용", "음식물", "미생물", "스마트", "전기", "자동", "초경량", "저소음", "바디",
    "헤어", "의류", "공기", "물걸레", "침구", "핸드", "보조", "무선청소", "유선",
    # 상품 분류·부위·장소 수식어 (브랜드가 아님) — '다리마사지기'·'블루투스스피커'·'화장실제습기' 오탐 방지
    "다리", "블루투스", "화장실", "주방", "욕실", "침실", "거실", "현관", "사무실", "전신", "목", "허리",
    "무릎", "어깨", "손목", "발", "손", "아기", "어린이", "키즈", "반려동물", "강아지", "고양이",
    "캠핑용", "야외", "실외", "실내", "차량", "집", "가정", "업소",
)
SPECIFIC_PRODUCT_SCORE = 3   # v5.7 — 세부 품목·모델명 조합 가점(일반 복합어 2 · 롱테일 1 · 단일어 0 · 포괄 상위어 -1)
BS_RULES_CFG: dict = {"enabled": False, "rules": [], "generic_words": list(GENERIC_CATEGORY_WORDS)}


def load_brand_specific_rules(seeds_doc: dict | None) -> dict:
    """seed_keywords.json의 brand_specific_rules 를 읽는다(없으면 빈 규칙)."""
    cfg = (seeds_doc or {}).get("brand_specific_rules") or {}
    rules = []
    for r in (cfg.get("rules") or []):
        if not isinstance(r, dict):
            continue
        brand = str(r.get("brand") or "").strip()
        generic = str(r.get("generic") or "").strip()
        if not brand or not generic:
            continue
        rules.append({
            "brand": brand,
            "generic": generic,
            "category": str(r.get("category") or SHOPPING_CATEGORY),
            "specific": [str(s).strip() for s in (r.get("specific") or []) if str(s).strip()],
            "subKeywords": [dict(s) for s in (r.get("subKeywords") or [])
                            if isinstance(s, dict) and str(s.get("keyword") or "").strip()],
            "source": str(r.get("source") or ""),
        })
    words = [str(w).strip() for w in (cfg.get("generic_category_words") or []) if str(w).strip()]
    return {"enabled": bool(cfg.get("enabled", bool(rules))), "rules": rules,
            "generic_words": words or list(GENERIC_CATEGORY_WORDS)}


def brand_generic_info(keyword: str, bs_cfg: dict | None = None) -> dict:
    """브랜드 + 포괄 대분류 1단어(예: 샤크청소기 · JBL스피커 · 인바디체중계) 판별.

    반환: {"generic": bool, "brand": str, "genericWord": str, "rule": dict|None, "specific": [str]}
    - 규칙(brand_specific_rules.rules)에 정확히 일치하면 generic=True + 그 규칙의 specific/subKeywords 를 돌려준다.
    - 규칙에 없어도 '공백 없이 포괄 대분류 단어로 끝나는 1어절 + 수식어가 아닌 접두(브랜드)'면 generic=True.
    """
    kw = str(keyword or "").strip()
    out = {"generic": False, "brand": "", "genericWord": "", "rule": None, "specific": []}
    if not kw:
        return out
    nk = norm_kw(kw)
    cfg = bs_cfg or {}
    for r in (cfg.get("rules") or []):
        bn, gn = norm_kw(r.get("brand", "")), norm_kw(r.get("generic", ""))
        if bn and gn and nk == bn + gn:
            out.update({"generic": True, "brand": r.get("brand", ""), "genericWord": r.get("generic", ""),
                        "rule": r, "specific": list(r.get("specific") or [])})
            return out
    words = cfg.get("generic_words") or GENERIC_CATEGORY_WORDS
    if " " in kw:
        return out
    # 규칙 브랜드로 시작하며 브랜드+대분류보다 긴 말(예: 샤크무선청소기 · JBL플립)은 세부 품목 쪽으로 본다
    for r in (cfg.get("rules") or []):
        bn = norm_kw(r.get("brand", ""))
        if bn and nk != bn and nk.startswith(bn):
            return out
    for g in sorted(words, key=lambda x: -len(norm_kw(x))):
        gn = norm_kw(g)
        if len(nk) <= len(gn) + 1 or not nk.endswith(gn):
            continue
        prefix = nk[: -len(gn)]
        if any(prefix == m or prefix.startswith(m) for m in GENERIC_MODIFIER_PREFIXES):
            continue
        compact = "".join(kw.split())
        brand = compact[: len(compact) - len(g)]
        out.update({"generic": True, "brand": brand, "genericWord": g, "rule": None, "specific": []})
        return out
    return out


def specific_product_info(keyword: str, bs_cfg: dict | None = None) -> dict:
    """세부 품목·모델명 조합 판별 — 규칙의 specific(예: 샤크 무선청소기) · subKeywords(에보파워 플러스·플립) ·
    브랜드로 시작하는 2어절 이상 키워드(예: 샤크 에보파워 · JBL 플립).

    반환: {"specific": bool, "rule": dict|None, "kind": "specific"|"subKeyword"|"brand_phrase"|""}
    """
    kw = str(keyword or "").strip()
    out = {"specific": False, "rule": None, "kind": ""}
    if not kw:
        return out
    nk = norm_kw(kw)
    for r in (bs_cfg or {}).get("rules") or []:
        bn, gn = norm_kw(r.get("brand", "")), norm_kw(r.get("generic", ""))
        if bn and gn and nk == bn + gn:
            continue      # 브랜드+포괄 대분류 그 자체(예: '샤크 청소기')는 세부 품목이 아니다
        for s in r.get("specific") or []:
            if nk == norm_kw(s):
                return {"specific": True, "rule": r, "kind": "specific"}
        for sub in r.get("subKeywords") or []:
            sk = norm_kw(sub.get("keyword", ""))
            lb = norm_kw(sub.get("label", ""))
            if sk and (nk == sk or nk.startswith(sk)):
                return {"specific": True, "rule": r, "kind": "subKeyword"}
            if lb and len(lb) >= 2 and lb in nk and (len(lb) >= 3 or nk.startswith(bn)):
                return {"specific": True, "rule": r, "kind": "subKeyword"}
        if bn and " " in kw and nk.startswith(bn) and len(nk) >= len(bn) + 2:
            return {"specific": True, "rule": r, "kind": "brand_phrase"}
    return out


def attach_subkeywords(it: dict, bs_cfg: dict | None = None) -> None:
    """v5.7 — 최종 카드에 refinedKeyword·subKeywords 메타를 붙인다(실측값은 절대 건드리지 않는다).

    브랜드+포괄 대분류 1단어(예: 샤크청소기)면 refinedKeyword(예: 샤크 무선청소기)와
    실제 국내 유통이 확인된 하위 키워드 목록(subKeywords)을, 이미 세부 품목이면 subKeywords 만 붙인다.
    measuredFor 에는 실측 수치의 기준이 된 원본 키워드를 남긴다.
    """
    kw = str(it.get("keyword") or "")
    gi = brand_generic_info(kw, bs_cfg)
    rule = gi.get("rule")
    if gi.get("generic") and rule and rule.get("specific"):
        it["refinedKeyword"] = rule["specific"][0]
    if rule is None:
        si = specific_product_info(kw, bs_cfg)
        rule = si.get("rule") if si.get("specific") else None
    if not rule:
        return
    subs = rule.get("subKeywords") or []
    if not subs:
        return
    out = []
    for s in subs:
        row = {"label": str(s.get("label") or s.get("keyword")).strip(), "keyword": str(s.get("keyword")).strip()}
        if s.get("note"):
            row["note"] = str(s.get("note")).strip()
        out.append(row)
    it["subKeywords"] = out
    it["measuredFor"] = kw
    if rule.get("source"):
        it["subKeywordSource"] = rule["source"]


# v4 — 키워드 유형별 '실전 블로그 제목' 1줄 (index.html의 titleFor()와 같은 규칙)
TITLE_FALLBACK_BY_CATEGORY = {
    "건강/의학": "{kw} — 증상부터 대처법까지 짚어 보기",
    "맛집/요리": "{kw} — 재료와 조리 순서, 실패 없는 홈쿡 팁",
    "자동차/모빌리티": "{kw} — 시기와 비용, 미리 챙길 체크리스트",
    "육아/반려동물": "{kw} — 시기와 준비물, 꼭 알아야 할 주의사항",
    "교육/취업": "{kw} — 자격·일정·준비물 짚어 보기",
    "금융/정책": "{kw} — 조건과 절차, 놓치기 쉬운 포인트",
    "여행/방송": "{kw} — 일정과 코스, 챙기면 좋은 팁",
    "가전/쇼핑": "{kw} — 가격과 후기, 고르는 기준",
}


def title_for(keyword: str, category: str, purpose: str, year: int) -> str:
    """v5 — 키워드 유형별 '쓸 제목 1개'(한입 클릭형 실전 블로그 제목).

    뻔한 '~ 총정리'를 쓰지 않고 질문·체크포인트·숫자를 앞세운 제목을 만든다.
    유형: 차이·비교 / 양식·다운로드 / 증상·원인 / 레시피·조리 / 수리·관리 / 제품·추천·후기(쇼핑 전용) /
          정보 가격·비용 / 계산기 / 정책·신청·조건 / 이슈·편성표 / 방법·사용법 / 맛집·여행 / 카테고리 기본값.
    index.html의 titleFor()와 같은 규칙.
    v5.2 — 쇼핑형 제목 템플릿('살까 말까'·'가격·성능·후기'·'배송 마감일')은 purpose == 'shopping'에만 붙인다.
    info(정보·검색) 탭에는 가격·비용·요금 단어가 있어도 정보형 제목만 쓴다.
    """
    kw = str(keyword or "").strip()
    if not kw:
        return ""
    nk = norm_kw(kw)
    # --- 차이·비교
    if any(h in nk for h in ("차이", "차이점", "구별", "구분")):
        return f"{kw} — 헷갈리기 쉬운 차이점, 고르는 기준까지"
    if "비교" in nk:
        if purpose == "shopping":
            return f"{kw}, 가격·성능·후기 한눈에 비교"
        return f"{kw} — 조건별로 따져 본 비교와 선택 기준"
    # --- 양식·서류
    if any(h in nk for h in ("양식", "서식", "신청서", "계약서", "동의서", "견본", "다운로드")):
        return f"{kw} 무료 양식 — 작성 방법과 놓치기 쉬운 칸"
    # --- 증상·원인
    if any(h in nk for h in ("예방접종", "백신")):
        return f"{kw} — 언제 맞을까? 시기와 비용, 주의사항"
    if any(h in nk for h in ("효능", "효과")):
        return f"{kw}, 얼마나 먹어야 할까? 기대 효과와 주의할 점"
    if "복용" in nk:
        return f"{kw} — 빈속? 식후? 복용 시간과 주의사항"
    if any(h in nk for h in ("증상", "원인", "통증", "질환", "부작용", "치료", "수치")):
        return f"{kw} — 초기 신호와 지금 해야 할 대처"
    # --- 제품·추천·후기 (쇼핑커넥트는 제품명에 '청소·세척' 같은 말이 들어가도 제품 제목으로)
    #     v5.2 — 쇼핑형 제목('살까 말까'·'가격·성능·후기'·'배송 마감일')은 purpose == 'shopping'에만 붙인다.
    #     info(정보·검색) 탭 키워드에는 같은 단어가 들어가도 정보형 제목만 쓴다.
    if purpose == "shopping":
        if any(h in nk for h in ("선물세트", "선물", "답례품")):
            return f"{kw} — 예산대별 추천과 배송 마감일 체크"
        if any(h in nk for h in ("추천", "순위", "가성비", "비교")):
            return f"{kw}, 가격·성능·후기 비교와 고르는 기준"
        return f"{kw}, 살까 말까? 가격과 후기 짚어 보기"
    # --- 정보·검색 — 가격표·가격·비용·요금 정보형 (예: 한국타이어가격표, 대장내시경비용)
    if purpose == "info" and any(h in nk for h in ("가격표", "가격", "비용", "요금", "시세", "견적", "단가",
                                                    "출고가", "이용료", "월요금", "수수료")):
        return f"{kw}, 최신 기준·보는 법과 주의점"
    # --- 레시피·조리
    if any(h in nk for h in ("레시피", "만드는법", "담그는법", "끓이는법", "만들기", "먹는법", "맛있게", "양념",
                             "조리", "반찬", "찌개", "볶음", "무침", "찜", "전골", "김치")):
        return f"{kw} — 실패 없이 만드는 황금 비율과 조리 순서"
    # --- 수리·관리·해결
    if any(h in nk for h in ("동파", "해결", "복원", "제거", "청소", "관리", "교체", "설치", "수리", "방지",
                             "점검", "수거", "세척", "보관", "주기")):
        return f"{kw} — 셀프로 해결하는 방법과 미리 막는 예방 팁"
    # --- 정보·검색의 추천·후기·선물 단어 (홈판 '순위'는 이슈 제목, info에는 쇼핑 문구를 쓰지 않는다)
    if purpose == "info" and any(h in nk for h in ("추천", "순위", "후기", "리뷰", "가성비", "선물세트",
                                                    "선물", "대용량", "최저가", "할인", "세일", "특가", "구매", "판매", "답례품")):
        if any(h in nk for h in ("선물세트", "선물", "답례품")):
            return f"{kw} — 고르는 기준과 준비 체크리스트"
        if any(h in nk for h in ("추천", "순위", "가성비", "비교")):
            return f"{kw} — 고르는 기준과 비교 포인트"
        return f"{kw}, 최신 기준·보는 법과 주의점"
    # --- 계산기
    if "계산기" in nk or nk.endswith("계산"):
        return f"{kw}, 내 경우엔 얼마? 계산 기준과 사용법 ({year})"
    # --- 정책·신청·조건
    if any(h in nk for h in ("신청", "조건", "지원금", "자격", "환급", "감면", "공제", "신고", "발급", "기간",
                             "조회", "납부", "연말정산", "보조금")):
        return f"{kw} — 대상·신청 방법, 놓치면 아쉬운 기준 ({year})"
    # --- 이슈·편성표
    if purpose == "homepan" or any(h in nk for h in ("편성표", "방송", "출연", "개봉", "예매", "일정", "축제", "공연",
                                                     "전시", "운세", "토정비결", "명단", "발표", "신작", "컴백")):
        if any(h in nk for h in ("편성표", "방송", "출연", "다시보기")):
            return f"{kw} — 오늘 몇 시? 편성 시간과 다시보기"
        if any(h in nk for h in ("운세", "토정비결", "사주")):
            return f"{kw} — 올해 흐름과 띠별 핵심만 짧게"
        if any(h in nk for h in ("신작", "개봉", "컴백", "티저", "예고편")):
            return f"{kw} — 공개 일정과 이번 주 화제작"
        return f"{kw} — 지금 많이 찾는 이유와 챙길 포인트"
    # --- 방법·사용법
    if any(h in nk for h in ("방법", "사용법", "순서", "절차", "준비물", "꿀팁", "팁", "고르는법")):
        return f"{kw} — 순서대로 따라 하는 방법과 주의사항"
    # --- 장소·맛집·여행
    if any(h in nk for h in ("맛집", "가볼만한곳", "갈만한곳")):
        if "맛집" in nk:
            return f"{kw} — 메뉴·주차·영업시간 한 번에"
        return f"{kw} — 당일치기 코스와 주차·입장료"
    # --- 기본값
    if purpose == "homepan":
        return f"{kw} — 지금 많이 찾는 이유와 챙길 포인트"
    if purpose == "info" and category == "가전/쇼핑":
        # v5.2 — 가전/쇼핑 카테고리여도 info(예: 마그네슘많은음식·목도리브랜드)에는 쇼핑형 기본 제목을 쓰지 않는다
        return f"{kw} — 꼭 알아야 할 핵심과 주의사항"
    return TITLE_FALLBACK_BY_CATEGORY.get(category, "{kw} — 꼭 알아야 할 핵심과 주의사항").format(kw=kw)


# v5 — 2층(3~5단어 확장 롱테일) 소제목 템플릿: 대상 + 상황/증상 + 해결·비교 꼬리
SUBHEAD_TAILS = {
    "shopping": (("추천", "순위", "비교"), ("가격", "후기", "정리"), ("구매", "전", "체크리스트")),
    "homepan": (("일정", "시간", "정리"), ("이유", "배경", "정리"), ("꿀팁", "주의사항", "체크")),
    "건강/의학": (("초기", "증상", "원인"), ("대처", "관리", "방법"), ("예방", "생활", "습관")),
    "맛집/요리": (("재료", "조리", "순서"), ("황금", "비율", "팁"), ("보관", "주의사항", "정리")),
    "금융/정책": (("대상", "신청", "조건"), ("기간", "절차", "정리"), ("놓치기", "쉬운", "포인트")),
    "생활/정보": (("방법", "순서", "정리"), ("서류", "준비물", "확인"), ("주의사항", "헷갈리는", "포인트")),
    "자동차/모빌리티": (("시기", "비용", "정리"), ("교체", "점검", "방법"), ("주의사항", "체크", "포인트")),
    "육아/반려동물": (("시기", "준비물", "정리"), ("주의사항", "체크", "포인트"), ("자주", "묻는", "질문")),
    "교육/취업": (("일정", "준비물", "정리"), ("자격", "조건", "확인"), ("합격", "팁", "정리")),
    "여행/방송": (("일정", "코스", "정리"), ("주차", "입장료", "팁"), ("주의사항", "체크", "포인트")),
    "default": (("방법", "순서", "정리"), ("핵심", "포인트", "정리"), ("주의사항", "체크", "포인트")),
}


def subheads_for(keyword: str, category: str, purpose: str) -> list[str]:
    """2층 확장 롱테일 — 3~5단어 소제목 3개(제목·소제목용 템플릿).

    검색광고 API는 4~5단어를 '<10'으로 뭉개므로 소제목에는 검색량을 붙이지 않는다(미측정 템플릿).
    키워드 단어 수 + 꼬리 단어 수가 3~5개가 되게 맞추고, 이미 들어 있는 꼬리 단어는 되풀이하지 않는다.
    """
    kw = str(keyword or "").strip()
    if not kw:
        return []
    toks = kw.split()
    n = len(toks)
    key = purpose if purpose in ("shopping", "homepan") else category
    tails = SUBHEAD_TAILS.get(key) or SUBHEAD_TAILS["default"]
    nk = norm_kw(kw)
    out: list[str] = []
    for tail in tails:
        if n >= 5:
            out.append(kw)
            continue
        room = max(1, 5 - n)
        parts = [t for t in tail if norm_kw(t) not in nk][:room]
        for extra in ("핵심", "정리", "포인트"):
            if n + len(parts) >= 3:
                break
            if norm_kw(extra) not in nk and extra not in parts:
                parts.append(extra)
        out.append(" ".join([kw] + parts))
    res: list[str] = []
    for p in out:
        if p not in res:
            res.append(p)
    i = 0
    while len(res) < 3 and out:
        res.append(out[i % len(out)])
        i += 1
    return res[:3]


def _fmt_ratio_short(r: float) -> str:
    r = float(r or 0)
    if r < 0.01:
        return f"{r:.4f}"
    if r < 0.1:
        return f"{r:.3f}"
    return f"{r:.2f}"


def evidence_for(it: dict) -> str:
    """근거 한 줄 — 실측값만(월 검색량·문서수·경쟁률·제목 일치·트렌드/쇼핑 클릭 추이) 이어 붙인다."""
    parts = [f"월 {int(it.get('monthlySearches', 0)):,}회 검색",
             f"문서 {int(it.get('docCount', 0)):,}건",
             f"경쟁률 {_fmt_ratio_short(it.get('ratio', 0))}"]
    tm = it.get("titleMatchCount")
    if tm is not None:
        parts.append(f"제목 일치 {int(tm)}/10")
    td = it.get("trendDelta")
    if td is not None:
        parts.append(f"검색 트렌드 {float(td):+.1f}% ({'30일 기준' if it.get('trendBasis') == '30d' else '7일'})")
    sd = it.get("shopTrendDelta")
    if sd is not None:
        src = "쇼핑 분야 클릭" if it.get("shopTrendSource") == "category" else "쇼핑 클릭"
        parts.append(f"{src} {float(sd):+.1f}% ({'30일 기준' if it.get('shopTrendBasis') == '30d' else '7일'})")
    return " · ".join(parts)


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
        "newsTitle": latest_title[:80],
        "newsTotal": int(data.get("total") or 0),
    }


def trend_metrics_from_series(series: list[dict], end_date) -> dict:
    """일간 ratio 시계열 → 7일·30일 기울기. 7일 표본이 얇으면 '30일 기준'으로 대체한다.

    - 최근 7일(0~6일 전) 평균 vs 직전 7일(7~13일 전) 평균 → trendDelta7
    - 최근 30일(0~29일 전) 평균 vs 직전 30일(30~59일 전) 평균 → trendDelta30
    - 최근 7일·직전 7일 중 값이 있는 날이 TREND_THIN_MIN_DAYS(5)일 미만이거나 직전 7일 평균이 0이면
      '7일 표본 얇음'으로 보고 trendBasis='30d' + trendDelta=trendDelta30 으로 대체 표기.
    """
    vals: dict[str, float] = {}
    for p in series or []:
        d = str(p.get("period") or "")[:10]
        if not d:
            continue
        try:
            vals[d] = float(p.get("ratio"))
        except (TypeError, ValueError):
            continue

    def window_avg(from_days_ago: int, to_days_ago: int):
        got = []
        for i in range(from_days_ago, to_days_ago + 1):
            v = vals.get((end_date - timedelta(days=i)).isoformat())
            if v is not None and v > 0:
                got.append(v)
        return (sum(got) / len(got), len(got)) if got else (None, 0)

    r7, n7 = window_avg(0, 6)
    p7, np7 = window_avg(7, 13)
    r30, n30 = window_avg(0, 29)
    p30, np30 = window_avg(30, 59)

    def pct(a, b):
        if a is None or b is None or b <= 0:
            return None
        return round((a - b) / b * 100.0, 1)

    d7 = pct(r7, p7)
    d30 = pct(r30, p30)
    thin = (n7 < TREND_THIN_MIN_DAYS) or (np7 < TREND_THIN_MIN_DAYS) or (d7 is None)
    if not thin:
        return {"trendDelta": d7, "trendDelta7": d7, "trendDelta30": d30, "trendBasis": "7d",
                "trendRecent": round(r7, 1), "trendPrev": round(p7, 1), "trendDays7": n7, "trendDays30": n30}
    if d30 is not None:
        return {"trendDelta": d30, "trendDelta7": d7, "trendDelta30": d30, "trendBasis": "30d",
                "trendRecent": round(r30, 1), "trendPrev": round(p30, 1), "trendDays7": n7, "trendDays30": n30}
    return {"trendDelta": None, "trendDelta7": d7, "trendDelta30": d30, "trendBasis": None,
            "trendRecent": None, "trendPrev": None, "trendDays7": n7, "trendDays30": n30}


def trend_signal_batch(keywords: list[str], client_id: str, client_secret: str,
                       start_date: str, end_date: str) -> dict:
    """검색어트렌드(데이터랩) 일간 60일 — 최근 7일 vs 직전 7일, 최근 30일 vs 직전 30일 기울기(%). 최대 5그룹. 실패 시 예외."""
    names = [str(k)[:90] for k in keywords[:TREND_MAX_GROUPS]]
    body = json.dumps({
        "startDate": start_date, "endDate": end_date, "timeUnit": "date",
        "keywordGroups": [{"groupName": n, "keywords": [k]} for n, k in zip(names, keywords[:TREND_MAX_GROUPS])],
    }, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(DATALAB_API_HUB, data=body, method="POST", headers={
        "X-NCP-APIGW-API-KEY-ID": client_id, "X-NCP-APIGW-API-KEY": client_secret,
        "Content-Type": "application/json"})
    data = http_json(req)
    end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
    out = {}
    for res in data.get("results") or []:
        title = str(res.get("title") or "")
        out[title] = trend_metrics_from_series(res.get("data") or [], end_dt)
    return out


def shopping_insight_cat(keyword: str) -> tuple[str, str]:
    """쇼핑 키워드 → 쇼핑인사이트 최상위 분야 코드·이름 (기본: 디지털/가전 50000003)."""
    kc = norm_kw(keyword)
    for code, name, pats in SHOPPING_INSIGHT_CATS:
        if any(norm_kw(p) in kc for p in pats):
            return code, name
    return DEFAULT_SHOPPING_CAT, "디지털/가전"


def shopping_insight_keywords_batch(keywords: list[str], cat_code: str, client_id: str, client_secret: str,
                                    start_date: str, end_date: str) -> dict:
    """쇼핑인사이트 키워드별 클릭 추이(NAVER API HUB /shopping/v1/category/keywords) — 한 번에 최대 5개 키워드."""
    body = json.dumps({
        "startDate": start_date, "endDate": end_date, "timeUnit": "date",
        "category": str(cat_code),
        "keyword": [{"name": str(k)[:90], "param": [str(k)]} for k in keywords[:5]],
    }, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(SHOPPING_INSIGHT_KEYWORDS_API, data=body, method="POST", headers={
        "X-NCP-APIGW-API-KEY-ID": client_id, "X-NCP-APIGW-API-KEY": client_secret,
        "Content-Type": "application/json"})
    data = http_json(req)
    end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
    out = {}
    for res in data.get("results") or []:
        title = str(res.get("title") or "")
        out[title] = trend_metrics_from_series(res.get("data") or [], end_dt)
    return out


def shopping_insight_categories_batch(cats: list[tuple[str, str]], client_id: str, client_secret: str,
                                      start_date: str, end_date: str) -> dict:
    """쇼핑인사이트 분야별 클릭 추이(NAVER API HUB /shopping/v1/categories) — 한 번에 최대 3개 분야."""
    body = json.dumps({
        "startDate": start_date, "endDate": end_date, "timeUnit": "date",
        "category": [{"name": name, "param": [code]} for code, name in cats[:3]],
    }, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(SHOPPING_INSIGHT_CATEGORIES_API, data=body, method="POST", headers={
        "X-NCP-APIGW-API-KEY-ID": client_id, "X-NCP-APIGW-API-KEY": client_secret,
        "Content-Type": "application/json"})
    data = http_json(req)
    end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
    out = {}
    for res in data.get("results") or []:
        title = str(res.get("title") or "")
        out[title] = trend_metrics_from_series(res.get("data") or [], end_dt)
    return out


def attach_shopping_insight(items: list[dict], client_id: str, client_secret: str,
                            start_date: str, end_date: str, sleep_s: float = 0.15) -> dict:
    """쇼핑커넥트 항목에 쇼핑인사이트 7일/30일 상대 클릭 추이를 붙인다.

    1) 분야(cat_id)별로 묶어 키워드별 추이(/shopping/v1/category/keywords)를 조회
    2) 키워드별 값이 없으면(표본 없음) 같은 분야의 분야별 추이(/shopping/v1/categories)로 폴백
    3) API 실패·권한 제한이면 circuits를 열어 남은 호출을 멈추고 오류 수만 기록 — 수집은 계속
    """
    shop = [it for it in items if it.get("purpose") == "shopping"]
    summary = {
        "enabled": bool(shop), "api_keywords": SHOPPING_INSIGHT_KEYWORDS_API,
        "api_categories": SHOPPING_INSIGHT_CATEGORIES_API, "start": start_date, "end": end_date,
        "checked": 0, "keyword_checked": 0, "keyword_calls": 0, "category_fallback": 0,
        "category_calls": 0, "soft_30d": 0, "errors": 0, "thin_min_days": TREND_THIN_MIN_DAYS,
        "note": "쇼핑인사이트 상대 클릭 추이(ratio) 기준 7일 vs 직전 7일 · 30일 vs 직전 30일. 7일 표본이 얇으면 '30일 기준' 대체 표기.",
    }
    if not shop:
        return summary
    groups: dict[str, list[dict]] = {}
    for it in shop:
        code, name = shopping_insight_cat(it["keyword"])
        it["shopCatCode"] = code
        it["shopCatName"] = name
        groups.setdefault(code, []).append(it)
    kw_circuit = False
    for code, group in groups.items():
        if kw_circuit:
            break
        for i in range(0, len(group), 5):
            batch = group[i:i + 5]
            try:
                res = shopping_insight_keywords_batch([b["keyword"] for b in batch], code, client_id, client_secret, start_date, end_date)
                summary["keyword_calls"] += 1
            except urllib.error.HTTPError as e:
                summary["errors"] += 1
                if e.code in (401, 403):
                    kw_circuit = True
                    print(f"  ! 쇼핑인사이트 권한 오류(분야 {code}, HTTP {e.code}) — 남은 키워드 호출을 멈추고 분야 폴백", file=sys.stderr)
                    break
                # 400 등 해당 묶음 오류면 낱개로 재시도(한 키워드가 묶음을 막지 않게)
                print(f"  ! 쇼핑인사이트 키워드 묶음 실패(분야 {code}, HTTP {e.code}) → 낱개 재시도", file=sys.stderr)
                res = {}
                for b in batch:
                    try:
                        res.update(shopping_insight_keywords_batch([b["keyword"]], code, client_id, client_secret, start_date, end_date))
                        summary["keyword_calls"] += 1
                    except urllib.error.HTTPError as e2:
                        summary["errors"] += 1
                        if e2.code in (401, 403):
                            kw_circuit = True
                            break
                    except Exception as e2:
                        summary["errors"] += 1
                        print(f"  ! 쇼핑인사이트 키워드 낱개 실패 '{b['keyword']}': {e2}", file=sys.stderr)
                    time.sleep(max(0.05, sleep_s))
                if kw_circuit:
                    break
            except Exception as e:
                summary["errors"] += 1
                kw_circuit = True
                print(f"  ! 쇼핑인사이트 키워드 조회 실패(분야 {code}): {e}", file=sys.stderr)
                break
            for b in batch:
                m = res.get(str(b["keyword"])[:90])
                if not m or m.get("trendBasis") is None:
                    continue
                b["shopTrendDelta"] = m.get("trendDelta")
                b["shopTrendDelta7"] = m.get("trendDelta7")
                b["shopTrendDelta30"] = m.get("trendDelta30")
                b["shopTrendBasis"] = m.get("trendBasis")
                b["shopTrendSource"] = "keyword"
                b["shopTrendRecent"] = m.get("trendRecent")
                b["shopTrendPrev"] = m.get("trendPrev")
                summary["keyword_checked"] += 1
            time.sleep(max(0.05, sleep_s))
    missing = [it for it in shop if it.get("shopTrendBasis") is None]
    if missing:
        need_codes: list[str] = []
        for it in missing:
            if it["shopCatCode"] not in need_codes:
                need_codes.append(it["shopCatCode"])
        name_by_code = {code: name for code, name, _ in SHOPPING_INSIGHT_CATS}
        cat_res: dict = {}
        cat_circuit = False
        for i in range(0, len(need_codes), 3):
            chunk = need_codes[i:i + 3]
            cats = [(c, name_by_code.get(c, "디지털/가전")) for c in chunk]
            try:
                cat_res.update(shopping_insight_categories_batch(cats, client_id, client_secret, start_date, end_date))
                summary["category_calls"] += 1
            except urllib.error.HTTPError as e:
                summary["errors"] += 1
                print(f"  ! 쇼핑인사이트 분야 조회 실패(HTTP {e.code}): {e}", file=sys.stderr)
                if e.code in (401, 403):
                    cat_circuit = True
                    break
                continue
            except Exception as e:
                summary["errors"] += 1
                cat_circuit = True
                print(f"  ! 쇼핑인사이트 분야 조회 실패: {e}", file=sys.stderr)
                break
            time.sleep(max(0.05, sleep_s))
        if not cat_circuit:
            for it in missing:
                m = cat_res.get(it.get("shopCatName") or "")
                if not m or m.get("trendBasis") is None:
                    continue
                it["shopTrendDelta"] = m.get("trendDelta")
                it["shopTrendDelta7"] = m.get("trendDelta7")
                it["shopTrendDelta30"] = m.get("trendDelta30")
                it["shopTrendBasis"] = m.get("trendBasis")
                it["shopTrendSource"] = "category"
                it["shopTrendRecent"] = m.get("trendRecent")
                it["shopTrendPrev"] = m.get("trendPrev")
                summary["category_fallback"] += 1
    summary["checked"] = sum(1 for it in shop if it.get("shopTrendBasis"))
    summary["soft_30d"] = sum(1 for it in shop if it.get("shopTrendBasis") == "30d")
    return summary


# ============================================================================
# v4 — 뉴스 검색 기반 실시간 홈판·핫이슈 씨앗 수집
# ============================================================================
NEWS_DEFAULT_WINDOW_DAYS = 3
NEWS_DEFAULT_DISPLAY = 20
NEWS_DEFAULT_MAX_PHRASES = 120
NEWS_DEFAULT_SCAN_QUOTA = 30
NEWS_DEFAULT_TOPICS = (
    ("연말정산", "금융/정책"), ("지원금", "금융/정책"), ("적금", "금융/정책"), ("전세", "금융/정책"),
    ("전기요금", "생활/정보"), ("신년", "생활/정보"), ("설날", "생활/정보"), ("겨울방학", "생활/정보"),
    ("운세", "생활/정보"), ("연말", "생활/정보"),
    ("건강", "건강/의학"), ("다이어트", "건강/의학"), ("감기", "건강/의학"), ("독감", "건강/의학"),
    ("방송", "여행/방송"), ("넷플릭스", "여행/방송"), ("드라마", "여행/방송"), ("영화", "여행/방송"),
    ("여행", "여행/방송"), ("해돋이", "여행/방송"),
    ("신제품", "가전/쇼핑"), ("스마트폰", "가전/쇼핑"), ("가전", "가전/쇼핑"),
    ("맛집", "맛집/요리"), ("편의점 신상", "맛집/요리"), ("겨울 간식", "맛집/요리"),
    ("자동차", "자동차/모빌리티"), ("전기차", "자동차/모빌리티"),
    ("육아", "육아/반려동물"), ("반려동물", "육아/반려동물"),
    ("대학 입시", "교육/취업"), ("취업", "교육/취업"),
)
NEWS_TOPIC_CATEGORY = {q: c for q, c in NEWS_DEFAULT_TOPICS}
# 뉴스 제목에서 명사구를 뽑을 때 버리는 흔한 단어 (정규화: 공백 제거·대문자)
NEWS_STOP_TOKENS = frozenset(norm_kw(t) for t in (
    "오늘", "어제", "내일", "지금", "이번", "올해", "내년", "작년", "최신", "속보", "단독", "종합", "영상",
    "사진", "인터뷰", "기자", "뉴스", "관련", "대한", "위한", "통해", "대해", "따라", "의한", "예정", "발표",
    "공개", "확정", "인상", "인하", "개편", "개시", "도입", "추진", "강화", "확대", "축소", "시행", "지속",
    "급증", "급감", "증가", "감소", "최초", "최대", "최소", "최고", "역대", "전국", "지역", "현장", "상황",
    "문제", "논란", "화제", "관심", "주의", "경고", "안내", "알림", "확인", "방법", "내용", "결과", "계획",
    "사업", "제도", "정책", "지원", "출시", "공식", "신규", "인기", "돌파", "기록", "판매", "매출", "주간",
    "오전", "오후", "시간", "분야", "업계", "관계자", "정부", "지자체", "서울", "경기", "부산", "인천",
    "대구", "광주", "대전", "울산", "세종", "제공", "운영", "진행", "개최", "참여", "신청", "모집", "마감",
    "선정", "수상", "후보", "대상", "시상", "명단", "기사", "다시", "함께", "가장", "너무", "매우",
))
# 조사 떼기용 꼬리 (긴 것부터)
NEWS_PARTICLE_SUFFIXES = (
    "에서는", "으로는", "으로도", "까지는", "부터는", "이라고", "이라는", "이라도", "에서도", "에게는",
    "에서", "에게", "으로", "까지", "부터", "보다", "처럼", "같이", "마다", "조차", "마저", "밖에", "대로",
    "이란", "라는", "이나", "이랑", "하고", "이며", "이고",
    "은", "는", "이", "가", "을", "를", "의", "에", "도", "만", "로", "와", "과", "랑", "란",
)
# 명사구 끝에 붙으면 빼는 용언·관형형 꼬리
NEWS_VERB_ENDINGS = (
    "한다", "된다", "이다", "있다", "없다", "않다", "같다", "하다", "받다", "주다", "나다", "가다", "오다",
    "보다", "내다", "대다", "했다", "됐다", "하는", "되는", "있는", "없는", "받는", "주는", "나오는",
    "오는", "가는", "보는", "먹는", "파는", "사는", "같은", "위한", "대한", "통한", "관한", "따른", "의한",
)


def fetch_news_titles(query: str, client_id: str, client_secret: str, display: int,
                      now: datetime, window_days: int) -> list[dict]:
    """NAVER API HUB 뉴스 검색(최신순) → 최근 window_days일 안의 기사 제목·요약. 실패 시 예외."""
    q = urllib.parse.urlencode({"query": query, "display": display, "start": 1, "sort": "date", "format": "json"})
    req = urllib.request.Request(NEWS_API_HUB + "?" + q, headers={
        "X-NCP-APIGW-API-KEY-ID": client_id, "X-NCP-APIGW-API-KEY": client_secret}, method="GET")
    data = http_json(req)
    out = []
    limit = window_days * 86400 + 3600
    for row in data.get("items") or []:
        pub = parse_pubdate(row.get("pubDate"))
        if pub is None:
            continue
        if (now - pub).total_seconds() > limit:
            continue
        out.append({"title": clean_text(row.get("title")), "desc": clean_text(row.get("description")), "pub": pub})
    return out


def strip_josa(token: str) -> str:
    for suf in NEWS_PARTICLE_SUFFIXES:
        if len(token) - len(suf) >= 2 and token.endswith(suf):
            return token[:-len(suf)]
    return token


def news_phrase_ok(text: str) -> bool:
    """뉴스 제목에서 뽑은 명사구가 키워드 후보로 쓸 만한지 — 길이·한글·금지 패턴."""
    t = str(text or "").strip()
    if not t or len(t.split()) > 3:
        return False
    nk = norm_kw(t)
    if not (2 <= len(nk) <= 18):
        return False
    if not any("가" <= ch <= "힣" for ch in t):
        return False
    if nk in NEWS_STOP_TOKENS:
        return False
    # v5.1 — 기관·행사 이름(센터·연구원·협회·재단 등)은 블로그 키워드로 쓰지 않는다
    if str(t).endswith(("센터", "연구원", "협회", "재단", "위원회", "복지관", "박람회", "캠페인", "설명회", "간담회", "사업보고회")):
        return False
    if is_hard_excluded(t) or is_homepan_excluded(t):
        return False
    if any(t.split()[-1].endswith(ve) for ve in NEWS_VERB_ENDINGS):
        return False
    return True


def extract_news_phrases(articles: list[dict], topic: str, stats: dict) -> None:
    """기사 제목에서 명사구(1~3어)를 뽑아 stats[norm]에 모은다 (제목별 중복은 한 번만).

    v4.1 — 주제어(토픽)가 들어간 명사구만 남긴다(인물 이름·기관명·일반 명사 오수집 방지) + 숫자가 든 말(날짜 등)은 버린다.
    """
    topic_toks = [norm_kw(x) for x in str(topic).split() if x.strip()]
    topic_norm = norm_kw(topic)
    for art in articles:
        title = re.sub(r"\[[^\]]*\]|【[^】]*】|\([^)]*\)|<[^>]*>", " ", str(art.get("title") or ""))
        title = re.sub(r"[^0-9A-Za-z가-힣\s]", " ", title)
        raw = [t for t in title.split() if t]
        if not raw:
            continue
        toks = [strip_josa(t) for t in raw]
        cands = set()
        for i, t in enumerate(toks):
            if t:
                cands.add(t)
            if t != raw[i]:
                cands.add(raw[i])
        for i in range(len(toks) - 1):
            a, b = toks[i], toks[i + 1]
            if len(a) >= 2 and len(b) >= 2:
                cands.add(a + " " + b)
        for i in range(len(toks) - 2):
            a, b, c3 = toks[i], toks[i + 1], toks[i + 2]
            if len(a) >= 2 and len(b) >= 2 and len(c3) >= 2:
                cands.add(a + " " + b + " " + c3)
        for ph in cands:
            if not news_phrase_ok(ph):
                continue
            if any(ch.isdigit() for ch in ph):
                continue
            pn = norm_kw(ph)
            if topic_toks and not any(tk and tk in pn for tk in topic_toks):
                continue
            if pn == topic_norm and len(topic_toks) == 1:
                continue        # 한 단어 주제어 그 자체(예: '운세'·'가전')는 너무 넓어서 뉴스 씨앗으로 쓰지 않는다
            rec = stats.get(pn)
            if rec is None:
                rec = {"phrase": ph, "titles": set(), "topics": {}, "latest": art["pub"], "sample": art["title"]}
                stats[pn] = rec
            rec["titles"].add(art["title"])
            rec["topics"][topic] = rec["topics"].get(topic, 0) + 1
            if art["pub"] > rec["latest"]:
                rec["latest"] = art["pub"]
                rec["sample"] = art["title"]


def rank_news_phrases(stats: dict, max_phrases: int) -> list[dict]:
    rows = []
    for pn, rec in stats.items():
        cnt = len(rec["titles"])
        if cnt < 1:
            continue
        rows.append({"n": pn, "phrase": rec["phrase"], "count": cnt, "topics": rec["topics"],
                     "latest": rec["latest"], "sample": rec["sample"]})
    rows.sort(key=lambda r: (-r["count"], -len(r["n"]), r["n"]))
    return rows[:max_phrases]


def validate_news_phrases(phrases: list[dict], ad_key: str, ad_secret: str, customer_id: str,
                          min_volume: int, max_volume: int,
                          sleep_s: float = 0.15) -> tuple[list[dict], dict]:
    """뉴스 명사구를 검색광고 키워드도구로 월 검색량 검증(5개씩 묶음). 같은 응답의 연관 키워드도 모은다."""
    measured = []
    related: dict[str, dict] = {}
    calls = 0
    errors = 0
    for i in range(0, len(phrases), 5):
        batch = phrases[i:i + 5]
        try:
            rows = fetch_keywordstool([p["phrase"] for p in batch], ad_key, ad_secret, customer_id)
            calls += 1
        except Exception as e:
            errors += 1
            print(f"  ! 뉴스 씨앗 조회 실패({', '.join(p['phrase'] for p in batch)}): {e}", file=sys.stderr)
            time.sleep(max(0.05, sleep_s))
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
            if (min_volume <= v <= max_volume and rn not in related and news_phrase_ok(rk)
                    and any(rn == p["n"] or p["n"] in rn or rn in p["n"] for p in batch)):
                src = next((p for p in batch if rn == p["n"] or p["n"] in rn or rn in p["n"]), None)
                # 명사구보다 너무 긴 연관어·대학 이름은 다른 주제의 키워드일 수 있어 연관어로 담지 않는다
                # (예: '대학' → '서영대학교파주캠퍼스' 같은 오수집 방지)
                if (src and len(rn) <= len(src["n"]) + 4
                        and not any(x in rn for x in ("대학교", "대학원", "캠퍼스"))):
                    related[rn] = {"n": rn, "kw": rk, "volume": v,
                                   "topics": (src.get("topics") or {}) if src else {}}
        for p in batch:
            v = got.get(p["n"])
            if v is not None:
                measured.append({**p, "volume": v})
        time.sleep(max(0.05, sleep_s))
    return measured, {"calls": calls, "errors": errors, "related": related}


def collect_homepan_news(news_cfg: dict, client_id: str, client_secret: str, ad_key: str, ad_secret: str,
                         customer_id: str, now: datetime, min_volume: int, max_volume: int,
                         sleep_s: float = 0.15) -> tuple[list[dict], dict]:
    """뉴스 검색 → 명사구 추출 → 검색광고 월 검색량 검증 → 홈판·핫이슈 후보 목록."""
    topics = []
    for t in (news_cfg.get("topics") or []):
        if isinstance(t, dict):
            q = str(t.get("query") or "").strip()
            cat = str(t.get("category") or "").strip() or NEWS_TOPIC_CATEGORY.get(q, "생활/정보")
        else:
            q = str(t).strip()
            cat = NEWS_TOPIC_CATEGORY.get(q, "생활/정보")
        if q:
            topics.append((q, cat))
    if not topics:
        topics = list(NEWS_DEFAULT_TOPICS)
    window_days = int(news_cfg.get("window_days", NEWS_DEFAULT_WINDOW_DAYS))
    display = int(news_cfg.get("display", NEWS_DEFAULT_DISPLAY))
    max_phrases = int(news_cfg.get("max_phrases", NEWS_DEFAULT_MAX_PHRASES))
    scan_quota = int(news_cfg.get("scan_quota", NEWS_DEFAULT_SCAN_QUOTA))

    stats: dict = {}
    topics_ok = topics_err = 0
    articles = 0
    for q, cat in topics:
        try:
            arts = fetch_news_titles(q, client_id, client_secret, display, now, window_days)
            topics_ok += 1
        except Exception as e:
            topics_err += 1
            print(f"  ! 뉴스 씨앗 실패 '{q}': {e}", file=sys.stderr)
            time.sleep(max(0.05, sleep_s))
            continue
        articles += len(arts)
        extract_news_phrases(arts, q, stats)
        time.sleep(max(0.05, sleep_s))

    ranked = rank_news_phrases(stats, max_phrases)
    measured, vinfo = validate_news_phrases(ranked, ad_key, ad_secret, customer_id, min_volume, max_volume, sleep_s)

    def cat_of(topic_counts: dict) -> str:
        if not topic_counts:
            return "생활/정보"
        top_topic = sorted(topic_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        for tq, tc in topics:
            if tq == top_topic:
                return tc
        return "생활/정보"

    out: list[dict] = []
    seen: set[str] = set()
    in_range = 0
    for m in sorted(measured, key=lambda x: (-int(x["volume"]), x["n"])):
        v = int(m["volume"])
        if not (min_volume <= v <= max_volume):
            continue
        in_range += 1
        if m["n"] in seen:
            continue
        seen.add(m["n"])
        tcounts = m.get("topics") or {}
        out.append({
            "n": m["n"], "kw": m["phrase"], "volume": v, "category": cat_of(tcounts),
            "from_news": True,
            "news_topic": sorted(tcounts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if tcounts else "",
            "news_sample": str(m.get("sample") or "")[:80],
        })
    related_added = 0
    cap = max(scan_quota * 2, scan_quota + 10)
    for rn, r in sorted(vinfo["related"].items(), key=lambda kv: (-kv[1]["volume"], kv[0])):
        if rn in seen:
            continue
        if len(out) >= cap:
            break
        seen.add(rn)
        out.append({"n": rn, "kw": r["kw"], "volume": int(r["volume"]), "category": cat_of(r.get("topics") or {}),
                    "from_news": True, "news_related": True, "news_sample": ""})
        related_added += 1
    summary = {
        "enabled": True, "window_days": window_days, "display": display,
        "topics": [{"query": q, "category": c} for q, c in topics],
        "topics_ok": topics_ok, "topics_error": topics_err, "articles": articles,
        "phrase_candidates": len(ranked), "validation_calls": vinfo["calls"], "validation_errors": vinfo["errors"],
        "measured": len(measured), "in_range": in_range, "added": len(out), "related_added": related_added,
        "sample_phrases": [{"phrase": r["phrase"], "count": r["count"]} for r in ranked[:15]],
    }
    return out, summary


def pick_expansion_bases(pool: list[dict], max_bases: int, category_order: list[str]) -> list[dict]:
    """복합검색어 확장 조합의 베이스(머리 키워드)를 고른다.

    중형 머리(월 5,000~300,000회)와 대형 머리(월 300,000회 초과~2,000만 회)를 번갈아,
    카테고리를 돌아가며 최대 max_bases개 — 공백 없음 · 2~6자 · 복합 접미어 없음 · 한글 포함 · 저품질 제외.
    예: 가습기 · 전기요 · 비타민D · 연금저축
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
        if is_hard_excluded(kw) or is_homepan_excluded(kw):
            continue
        if c.get("from_news"):
            continue      # 뉴스 파생 홈판 후보는 확장 베이스로 쓰지 않는다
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


def measure_expansions(bases: list[dict], suffixes: list[str], shopping_suffixes: list[str],
                       ad_key: str, ad_secret: str, customer_id: str) -> tuple[list[dict], list[dict], int]:
    """베이스 키워드 + 접미어 조합(예: 가습기+추천 · 콜레스테롤+후기)을 검색광고 API로 실측 조회한다.

    쇼핑커넥트(가전/쇼핑·shopping) 베이스에는 실물 구매 의도 접미어(shopping_suffixes)를,
    그 밖의 베이스에는 일반 접미어(suffixes)를 붙인다.
    각 호출이 돌려준 연관 키워드 전체가 아니라 '요청한 조합 그 자체'가 돌아온 경우만 취한다.
    반환: (실측된 조합 목록, 후보로 더할 수 있는 항목, 실패 묶음 수)
    실측 조합: {"kw", "n", "suffix", "base": 베이스 dict, "volume": int}
    """
    combos = []
    for b in bases:
        base_kw = str(b["kw"]).strip()
        b_purpose = b.get("purpose") or purpose_of(base_kw, b.get("category", ""))
        sfxs = shopping_suffixes if b_purpose == "shopping" else suffixes
        for sfx in sfxs:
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
        # v5.7 — 세부 품목·모델명 조합(2어절 이상) 가점(3) · 브랜드+포괄 대분류 1단어 감점(-1)
        if BS_RULES_CFG.get("enabled"):
            si = specific_product_info(c["kw"], BS_RULES_CFG)
            if si.get("specific"):
                c["specificProduct"] = True
                c["compound"] = True
                if not c["compoundKind"]:
                    c["compoundKind"] = "세부 품목·모델"
                c["compoundScore"] = max(int(c["compoundScore"]), SPECIFIC_PRODUCT_SCORE)
            elif brand_generic_info(c["kw"], BS_RULES_CFG).get("generic"):
                c["genericHead"] = True
                c["compound"] = True
                c["compoundKind"] = "포괄 상위어"
                c["compoundScore"] = -1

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

    등급은 알파벳만 쓴다: 상위 10% S+ · 상위 25% S · 상위 50% A · 상위 75% B · 나머지 C.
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


def select_scan_candidates(pool: list[dict], scan_total: int, quota: dict,
                           min_volume: int, max_volume: int, bands: list[dict], category_order: list[str],
                           compound_share: float = DEFAULT_COMPOUND_SHARE,
                           news_quota: int = 0, seed_family_quota: int = 0) -> tuple[list[dict], dict]:
    """스캔(블로그 측정) 후보를 목적별 배분(scan_quota)으로 나눠 고른다.

    homepan은 뉴스 파생 후보(from_news)를 먼저 최대 news_quota개 스캔 대상에 넣어 실시간 이슈를 보강하고,
    shopping은 실물 상품 씨앗의 가족(seedFamily — 씨앗으로 시작하는 키워드)을 먼저 최대 seed_family_quota개 넣어
    가습기·전기요·에어프라이어 같은 실물 상품 키워드가 스캔되게 한다. 남는 몫은 전체 풀에서 채운다.
    """
    by_p: dict[str, list[dict]] = {p: [] for p in PURPOSE_KEYS}
    for c in pool:
        by_p.setdefault(c.get("purpose") or "info", []).append(c)
    selected: list[dict] = []
    chosen: set[str] = set()
    summaries: dict[str, dict] = {}

    def add(part: list[dict]) -> None:
        for c in part:
            if c["n"] in chosen:
                continue
            chosen.add(c["n"])
            selected.append(c)

    for p in PURPOSE_KEYS:
        q = max(0, int((quota or {}).get(p, 0)))
        pool_p = by_p.get(p) or []
        if q <= 0:
            continue
        if p == "homepan":
            news_p = [c for c in pool_p if c.get("from_news")]
            rest_p = [c for c in pool_p if not c.get("from_news")]
            part_n: list[dict] = []
            if news_quota > 0 and news_p:
                part_n, _ = select_compound_longtail(
                    news_p[:], min(q, news_quota), min_volume, max_volume, bands, category_order, compound_share)
                add(part_n)
            remain = q - sum(1 for c in selected if c.get("purpose") == "homepan")
            if remain > 0:
                leftover = [c for c in news_p if c["n"] not in chosen] + rest_p
                part_r, _ = select_compound_longtail(
                    leftover, remain, min_volume, max_volume, bands, category_order, compound_share)
                add(part_r)
            summaries[p] = {
                "quota": q, "selected": sum(1 for c in selected if c.get("purpose") == "homepan"),
                "news_selected": len(part_n), "news_pool": len(news_p), "pool": len(pool_p),
            }
        elif p == "shopping" and seed_family_quota > 0:
            fam = [c for c in pool_p if c.get("seedFamily")]
            rest_p = [c for c in pool_p if not c.get("seedFamily")]
            part_f: list[dict] = []
            if fam:
                part_f, _ = select_compound_longtail(
                    fam[:], min(q, seed_family_quota), min_volume, max_volume, bands, category_order, compound_share)
                add(part_f)
            remain = q - sum(1 for c in selected if c.get("purpose") == "shopping")
            if remain > 0:
                leftover = [c for c in fam if c["n"] not in chosen] + rest_p
                part_r, s = select_compound_longtail(
                    leftover, remain, min_volume, max_volume, bands, category_order, compound_share)
                add(part_r)
            summaries[p] = {
                "quota": q, "selected": sum(1 for c in selected if c.get("purpose") == "shopping"),
                "seed_family_selected": len(part_f), "seed_family_pool": len(fam), "pool": len(pool_p),
            }
        else:
            part, s = select_compound_longtail(pool_p, q, min_volume, max_volume, bands, category_order, compound_share)
            add(part)
            summaries[p] = {
                "quota": q, "selected": sum(1 for c in selected if c.get("purpose") == p),
                "pool": len(pool_p), "compound_selected": s.get("compound_selected"),
                "by_tier": s.get("by_tier"), "pool_in_band": s.get("pool_in_band"),
            }

    if len(selected) < scan_total:
        rest = [c for c in pool if c["n"] not in chosen]
        part, _ = select_compound_longtail(rest, scan_total - len(selected), min_volume, max_volume,
                                           bands, category_order, compound_share)
        add(part)

    out_counts = {p: sum(1 for c in selected if (c.get("purpose") or "info") == p) for p in PURPOSE_KEYS}
    summary = {"scan_total": scan_total, "quota": {p: int((quota or {}).get(p, 0)) for p in PURPOSE_KEYS},
               "selected": len(selected), "by_purpose": out_counts, "detail": summaries,
               "news_quota": news_quota, "seed_family_quota": seed_family_quota}
    return selected, summary


def select_alza_by_purpose(measured: list[dict], final_n: int, targets: dict,
                           ratio_cut: float = ALZA_RATIO_CUT, gap_max: int = TITLE_GAP_MAX,
                           gap_ratio_cap: float = ALZA_GAP_RATIO_CAP) -> tuple[list[dict], dict]:
    """목적별 최소 목표(homepan · shopping · info)를 각각 알짜 순으로 채우고 남는 자리는 전체 알짜 순으로 채운다."""
    def sort_key(it: dict):
        return (float(it["ratio"]), int(it.get("titleMatchCount", 0)), -int(it["monthlySearches"]),
                int(it["docCount"]), it["keyword"])

    by_p: dict[str, list[dict]] = {p: [] for p in PURPOSE_KEYS}
    for it in measured:
        by_p.setdefault(it.get("purpose") or "info", []).append(it)

    tgt = {p: max(0, int((targets or {}).get(p, 0))) for p in PURPOSE_KEYS}
    total_t = sum(tgt.values())
    if total_t < final_n:
        tgt["info"] = tgt.get("info", 0) + (final_n - total_t)
    elif total_t > final_n:
        over = total_t - final_n
        cut = min(over, tgt.get("info", 0))
        tgt["info"] -= cut
        over -= cut
        if over > 0:
            tgt["shopping"] = max(0, tgt.get("shopping", 0) - min(over, tgt.get("shopping", 0)))

    picked: list[dict] = []
    chosen: set[str] = set()
    detail: dict[str, dict] = {}
    for p in PURPOSE_KEYS:
        if tgt.get(p, 0) <= 0:
            detail[p] = {"target": 0, "measured": len(by_p.get(p) or []), "selected": 0}
            continue
        part, s = select_alza(by_p.get(p) or [], tgt[p], ratio_cut, gap_max, gap_ratio_cap)
        for it in part:
            if it["keyword"] in chosen:
                continue
            chosen.add(it["keyword"])
            picked.append(it)
        detail[p] = {"target": tgt[p], "measured": len(by_p.get(p) or []), "selected": len(part),
                     "rule": s.get("rule"), "final_counts": s.get("final_counts")}

    if len(picked) < final_n:
        rest = sorted([it for it in measured if it["keyword"] not in chosen], key=sort_key)
        for it in rest:
            if len(picked) >= final_n:
                break
            picked.append(it)
            chosen.add(it["keyword"])

    picked.sort(key=sort_key)
    summary = {
        "strategy": "alza_ratio_titlegap_by_purpose",
        "measured": len(measured),
        "final": len(picked),
        "ratio_cut": ratio_cut,
        "title_gap_max": gap_max,
        "gap_ratio_cap": gap_ratio_cap,
        "targets": tgt,
        "by_purpose": detail,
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
    # v5.1 — 반복형 연락처·번호 조회 제외 목록을 seed_keywords.json의 repeat_exclude로 조정(추가·수정 가능)
    rep_cfg = seeds_doc.get("repeat_exclude") or {}
    if isinstance(rep_cfg.get("patterns"), list) and rep_cfg.get("enabled", True):
        _pats = [str(p).strip() for p in rep_cfg.get("patterns") if str(p).strip()]
        if _pats:
            REPEAT_EXCLUDE_PATTERNS[:] = _pats
    # v5.7 — 브랜드+포괄 대분류 1단어(샤크청소기·JBL스피커) → 세부 품목(샤크 무선청소기·JBL 블루투스스피커) 확장 규칙
    bs_cfg = load_brand_specific_rules(seeds_doc)
    BS_RULES_CFG.clear()
    BS_RULES_CFG.update(bs_cfg)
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
    exp_shopping_suffixes = [str(s) for s in (exp_cfg.get("shopping_suffixes") or DEFAULT_SHOPPING_SUFFIXES) if str(s).strip()]
    exp_max_bases = int(exp_cfg.get("max_bases", DEFAULT_EXPANSION_BASES))
    purpose_targets = {p: int((seeds_doc.get("purpose_targets") or DEFAULT_PURPOSE_TARGETS).get(p, 0)) for p in PURPOSE_KEYS}
    scan_quota = {p: int((seeds_doc.get("scan_quota") or DEFAULT_SCAN_QUOTA).get(p, 0)) for p in PURPOSE_KEYS}
    news_cfg = seeds_doc.get("homepan_news") or {}
    news_enabled = bool(news_cfg.get("enabled", True))
    news_scan_quota = int(news_cfg.get("scan_quota", NEWS_DEFAULT_SCAN_QUOTA))
    seed_family_quota = int((seeds_doc.get("seed_family_quotas") or {}).get("shopping", 0))
    shop_seed_norms = []
    for cat_doc in seeds_doc.get("categories", []):
        if (cat_doc.get("name") or "") == SHOPPING_CATEGORY:
            shop_seed_norms += [norm_kw(sx) for sx in cat_doc.get("seeds", []) if str(sx).strip()]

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

    # ---- 1) v5.7 — 규칙의 세부 품목 씨앗이 아직 없으면 검색광고 API에 한 번 더 조회해 후보에 더한다 ----
    bs_seed_added = 0
    if bs_cfg["enabled"] and bs_cfg["rules"]:
        for r in bs_cfg["rules"]:
            extra = [s for s in r["specific"] if norm_kw(s) not in display_by_norm]
            for i in range(0, len(extra), 5):
                batch = extra[i:i + 5]
                try:
                    rows = fetch_keywordstool(batch, ad_key, ad_secret, customer_id)
                except Exception as e:  # 세부 품목 씨앗 조회 실패가 전체를 막지 않게
                    ad_errors += 1
                    print(f"  ! 세부 품목 씨앗 조회 실패({', '.join(batch)}): {e}", file=sys.stderr)
                    continue
                ad_calls += 1
                cname = r.get("category") or SHOPPING_CATEGORY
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
                    if monthly > volume_by_norm.get(n, -1):
                        volume_by_norm[n] = monthly
                time.sleep(0.15)
            bs_seed_added += len(extra)
        if bs_seed_added:
            print(f"v5.7 세부 품목 씨앗 추가 조회: {bs_seed_added}개 (규칙 {len(bs_cfg['rules'])}개)")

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

    # ---- 0) 저품질 키워드 제외: 고객센터·로또·복권·인강·보험사·창업·매장·재난·포털/브랜드 단독어 + 반복형 제외목록 ----
    hard_hits: dict[str, int] = {}
    repeat_hits: dict[str, int] = {}
    repeat_examples: list[str] = []
    kept = []
    for c in pool:
        if is_hard_excluded(c["kw"]):
            rp = next((p for p in REPEAT_EXCLUDE_PATTERNS if norm_kw(p) in c["n"]), "")
            if rp:
                repeat_hits[rp] = repeat_hits.get(rp, 0) + 1
                if len(repeat_examples) < 12:
                    repeat_examples.append(c["kw"])
            pat = next((p for p in HARD_EXCLUDE_PATTERNS if norm_kw(p) in c["n"]), "기타")
            hard_hits[pat] = hard_hits.get(pat, 0) + 1
            continue
        kept.append(c)
    hard_excluded = len(pool) - len(kept)
    pool = kept
    if hard_excluded:
        top_hits = dict(sorted(hard_hits.items(), key=lambda kv: (-kv[1], kv[0]))[:10])
        print(f"저품질 제외(고객센터·로또·인강·보험사·창업·매장·브랜드 등): {hard_excluded}개 {top_hits}")
        if repeat_hits:
            print(f"  반복형 연락처·번호 조회 제외: {sum(repeat_hits.values())}개 {dict(sorted(repeat_hits.items(), key=lambda kv: (-kv[1], kv[0]))[:8])}")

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

    # ---- 1a-2) v5.7 세부 품목명 정제: 브랜드+포괄 대분류 1단어 → 세부 품목 확장·우대 ----
    refined_out: list[dict] = []
    generic_marked = 0
    if bs_cfg["enabled"]:
        for c in pool:
            si = specific_product_info(c["kw"], bs_cfg)
            if si.get("specific"):
                c["specificProduct"] = True
                c["specificKind"] = si.get("kind") or ""
                continue
            gi = brand_generic_info(c["kw"], bs_cfg)
            if not gi["generic"]:
                continue
            c["genericHead"] = True
            generic_marked += 1
            c["genericBrand"] = gi["brand"]
            c["genericWord"] = gi["genericWord"]
            hints = [s for s in (gi.get("specific") or []) if norm_kw(s) in pool_by_norm]
            if not hints and gi.get("brand"):
                # 규칙 밖 브랜드: 같은 브랜드로 시작하는 2어절 이상 세부 품목 후보를 풀에서 찾는다
                bn = norm_kw(gi["brand"])
                hints = [x["kw"] for x in pool
                         if x["n"].startswith(bn) and " " in x["kw"] and x["n"] != c["n"]][:3]
            c["specificHints"] = hints
        # 세부 품목 후보가 풀에 있고 스캔 가능한 검색량이면 포괄 상위어는 스캔 후보에서 뺀다(정제)
        dropped: set[str] = set()
        for c in pool:
            if not c.get("genericHead") or not c.get("specificHints"):
                continue
            scannable = [h for h in c["specificHints"]
                         if min_volume <= int(pool_by_norm[norm_kw(h)].get("volume") or 0) <= max_volume]
            if scannable:
                dropped.add(c["n"])
                refined_out.append({"generic": c["kw"], "replacedBy": scannable[:3], "volume": int(c.get("volume") or 0)})
        if dropped:
            pool = [c for c in pool if c["n"] not in dropped]
            pool_by_norm = {c["n"]: c for c in pool}
        if generic_marked:
            print(f"v5.7 세부 품목명 정제: 브랜드+포괄 대분류 {generic_marked}개 중 스캔 제외 {len(refined_out)}개 "
                  f"{[(r['generic'], r['replacedBy']) for r in refined_out]}")

    # ---- 1b) 복합검색어 확장: 머리 키워드 + 접미어(일반 / 쇼핑 실물 접미어)를 실측 조회 ----
    expansions_out: dict[str, list[dict]] = {}
    exp_summary = {"enabled": exp_enabled, "suffixes": exp_suffixes, "shopping_suffixes": exp_shopping_suffixes,
                   "base_count": 0, "combos_requested": 0, "measured": 0, "candidate_added": 0, "calls": 0, "errors": 0}
    if exp_enabled and exp_suffixes:
        bases = pick_expansion_bases(pool, exp_max_bases, category_order)
        exp_summary["base_count"] = len(bases)
        exp_summary["bases"] = [{"kw": b["kw"], "category": b["category"],
                                 "purpose": b.get("purpose") or purpose_of(b["kw"], b["category"])} for b in bases]
        if bases:
            combos, measured, exp_errors = measure_expansions(
                bases, exp_suffixes, exp_shopping_suffixes, ad_key, ad_secret, customer_id)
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
            order = {s: i for i, s in enumerate(exp_suffixes + exp_shopping_suffixes)}
            for base_kw in expansions_out:
                expansions_out[base_kw].sort(key=lambda x: (order.get(x["suffix"], 99), -x["monthlySearches"]))

    # ---- 1c) 뉴스 기반 실시간 홈판·핫이슈 씨앗 (동적 보강) ----
    news_summary: dict = {"enabled": news_enabled, "added": 0}
    news_added = 0
    if news_enabled:
        news_cands, news_summary = collect_homepan_news(
            news_cfg, client_id, client_secret, ad_key, ad_secret, customer_id, now, min_volume, max_volume,
            sleep_s=0.15)
        for nc in news_cands:
            n = nc["n"]
            if n in pool_by_norm:
                existing = pool_by_norm[n]
                if not is_expired_season(nc["kw"], now) and nc.get("from_news"):
                    existing["from_news"] = True
                    if nc.get("news_topic"):
                        existing.setdefault("news_topic", nc["news_topic"])
                continue
            if is_expired_season(nc["kw"], now) or is_hard_excluded(nc["kw"]):
                continue
            item = {"n": n, "kw": nc["kw"], "volume": int(nc["volume"]),
                    "category": nc.get("category") or "생활/정보", "from_news": True}
            if nc.get("news_topic"):
                item["news_topic"] = nc["news_topic"]
            if nc.get("news_related"):
                item["news_related"] = True
            pool.append(item)
            pool_by_norm[n] = item
            news_added += 1
        news_summary["added_to_pool"] = news_added
        print(f"뉴스 홈판 씨앗: 주제 {news_summary.get('topics_ok', 0)}개 조회(기사 {news_summary.get('articles', 0)}건) · "
              f"명사구 후보 {news_summary.get('phrase_candidates', 0)}개 → 검색광고 검증 {news_summary.get('measured', 0)}개 · "
              f"범위 안 {news_summary.get('in_range', 0)}개 · 풀 추가 {news_added}개 → 홈판 후보풀 갱신"
              + (f" · 실패 주제 {news_summary.get('topics_error', 0)}·검증 {news_summary.get('validation_errors', 0)}"
                 if (news_summary.get('topics_error') or news_summary.get('validation_errors')) else ""))

    # ---- 1d) 목적 태깅 후 스캔 후보를 목적별로 선발 ----
    for c in pool:
        c["purpose"] = "homepan" if c.get("from_news") else purpose_of(c["kw"], c["category"])
    fam_hits = 0
    for c in pool:
        if c.get("purpose") == "shopping" and not c.get("from_news"):
            cn = c["n"]
            if any(cn == sn or cn.startswith(sn) for sn in shop_seed_norms):
                c["seedFamily"] = True
                fam_hits += 1
    if fam_hits:
        print(f"쇼핑 실물 씨앗 가족 키워드: {fam_hits}개 (씨앗 {len(shop_seed_norms)}개에서 파생) → 스캔 우선 배분 {seed_family_quota}개")
    # v5 — 같은 정규화 키(띄어쓰기·조사·어순·유의어·꼬리만 다른) 풀 변형 목록을 기록해 두면
    #      스캔되지 않은 변형도 대표 카드의 '유사어 N개'에 접을 수 있다.
    pool_variants: dict[tuple, list[dict]] = {}
    for c in pool:
        if int(c["volume"]) > max_volume:
            continue        # 상한 초과 대형 머리단어는 유사어로도 붙이지 않는다
        pv_key = (c.get("purpose") or "info", variant_key(c["kw"]))
        pool_variants.setdefault(pv_key, []).append({"keyword": c["kw"], "volume": int(c["volume"])})
    candidates, sel_summary = select_scan_candidates(
        pool, scan_keywords, scan_quota, min_volume, max_volume, bands, category_order,
        compound_share, news_quota=news_scan_quota, seed_family_quota=seed_family_quota)

    print(f"검색광고 키워드도구: 씨앗 {ad_calls}회 호출 · 전체 후보 {len(pool):,}개(월 검색량 {min_volume:,} 이상)"
          + (f" · 실패 {ad_errors}묶음" if ad_errors else ""))
    print(f"복합 확장 실측: 베이스 {exp_summary['base_count']}개 · 조합 {exp_summary['combos_requested']}개 · "
          f"실측 {exp_summary['measured']}개 · 후보 추가 {exp_summary['candidate_added']}개 · 호출 {exp_summary['calls']}회"
          + (f" · 실패 {exp_summary['errors']}묶음" if exp_summary["errors"] else ""))
    print(f"1차 스캔 후보 {len(candidates)}개 선발 — 목적별 {sel_summary['by_purpose']} (배분 {sel_summary['quota']}) · "
          f"뉴스 파생 스캔 {sel_summary['detail'].get('homepan', {}).get('news_selected', 0)}개")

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
        purpose = cand.get("purpose") or purpose_of(kw, cand["category"])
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
        if cand.get("from_news"):
            it["newsDerived"] = True
            if cand.get("news_topic"):
                it["newsTopic"] = cand["news_topic"]
        if cand.get("news_related"):
            it["newsRelated"] = True
        measured.append(it)
        if blog_calls % 20 == 0:
            print(f"  … {blog_calls}/{len(candidates)} 스캔 측정 완료")
        time.sleep(max(0.0, args.sleep))

    if not measured:
        print("수집된 키워드가 없어 keywords.json을 바꾸지 않습니다.", file=sys.stderr)
        return 1

    # ---- v5) 중복 정규화(변형 클러스터 → 대표 1개) · 주제별 노출 상한 ----
    measured_before_cluster = len(measured)
    measured, cluster_summary = cluster_measured_items(measured, pool_variants)
    measured, theme_summary = apply_theme_cap(measured, default_cap=2)
    print(f"v5 중복 정규화: 스캔 측정 {measured_before_cluster}개 → 대표 {cluster_summary['total_after']}개 "
          f"(변형 {cluster_summary['folded_count']}개 접음 · 유사어 있는 대표 {cluster_summary['clusters_with_variants']}개)")
    print(f"v5 주제 상한: {theme_summary['capped_count']}개 제외 {theme_summary['by_theme']}")

    # ---- 2a) 알짜 선발: 목적별 목표(homepan·shopping·info)를 알짜 순으로 채우고 남는 자리는 전체 알짜 순 ----
    items, alza_summary = select_alza_by_purpose(measured, max_keywords, purpose_targets)
    fc = alza_summary["final_counts"]
    mc = alza_summary["measured_counts"]
    print(f"알짜 선발 {len(items)}개 / 스캔 측정 {len(measured)}개 — 목적별 목표 {alza_summary['targets']} · "
          f"목적별 선발 { {p: alza_summary['by_purpose'].get(p, {}).get('selected', 0) for p in PURPOSE_KEYS} }")
    print(f"  ratio≤1.0 {fc['ratio_le_1']} · ≤2.0 {fc['ratio_le_2']} · ≤{ALZA_RATIO_CUT:.1f} {fc['ratio_le_5']} · "
          f"제목 빈틈(≤{TITLE_GAP_MAX}/10) {fc['title_match_le_3']} · 최대 ratio {fc['ratio_max']} · "
          f"제목 일치 평균 {fc['title_match_avg']}/10")
    print(f"  (스캔 전체 {alza_summary['measured']}개 분포: "
          f"ratio≤1.0 {mc['ratio_le_1']} · ≤2.0 {mc['ratio_le_2']} · ≤{ALZA_RATIO_CUT:.1f} {mc['ratio_le_5']} · "
          f"제목 빈틈 {mc['title_match_le_3']} · 제목 일치 평균 {mc['title_match_avg']}/10)")

    # 등급: 오늘 실측(최종 수록분) 분포 백분위(고정 임계값 대신)
    cuts, by_grade = apply_percentile_grades(items)
    thresholds = {g: round(cuts[g], 4) for g, _ in PERCENTILE_CUTS}

    # ---- 2b) 뉴스·검색어트렌드 시그널 (선별 호출 · 실패해도 수집은 계속) ----
    trend_end = (now - timedelta(days=1)).date()
    trend_start = trend_end - timedelta(days=TREND_WINDOW_DAYS - 1)
    signals = {
        "news": {"enabled": True, "checked": 0, "recent7d": 0, "errors": 0, "window_days": NEWS_WINDOW_DAYS,
                 "api": NEWS_API_HUB},
        "trend": {"enabled": True, "checked": 0, "rising15": 0, "errors": 0, "rise_pct": TREND_RISE_PCT,
                  "start": trend_start.isoformat(), "end": trend_end.isoformat(), "time_unit": "date",
                  "window_days": TREND_WINDOW_DAYS, "thin_min_days": TREND_THIN_MIN_DAYS,
                  "basis_rule": "최근 7일·직전 7일 중 값이 있는 날이 5일 미만이거나 직전 7일 평균이 0이면 30일(최근 30일 vs 직전 30일) 기준으로 대체 표기",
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

    # ---- 2c) 쇼핑인사이트(쇼핑 클릭 추이) — 쇼핑커넥트 항목에 7일/30일 상대 클릭 추이 부착 ----
    shop_summary = attach_shopping_insight(items, client_id, client_secret,
                                            trend_start.isoformat(), trend_end.isoformat(),
                                            sleep_s=max(0.05, args.sleep))
    signals["shopping_insight"] = shop_summary
    if shop_summary["enabled"]:
        print(f"쇼핑인사이트: 쇼핑 {sum(1 for x in items if x['purpose'] == 'shopping')}개 중 {shop_summary['checked']}개 추이 확보 "
              f"(키워드별 {shop_summary['keyword_checked']} · 분야 폴백 {shop_summary['category_fallback']} · 30일 기준 {shop_summary['soft_30d']}) "
              f"· 호출 {shop_summary['keyword_calls']}+{shop_summary['category_calls']}회 · 실패 {shop_summary['errors']}건")

    # ---- v5) 발행 큐 카드 — 2층 확장 롱테일 소제목 3개 + 근거 한 줄 ----
    for it in items:
        it["tier"] = "core"
        it["wordCount"] = len(str(it["keyword"]).split())
        it["subheads"] = subheads_for(it["keyword"], it.get("category", ""), it.get("purpose", "info"))
        it["evidence"] = evidence_for(it)
        attach_subkeywords(it, bs_cfg)   # v5.7 — refinedKeyword · subKeywords(실측은 원본 기준, measuredFor)
    purpose_audit = [{"keyword": it["keyword"], "category": it["category"], "purpose": it["purpose"]}
                     for it in items if it.get("category") == SHOPPING_CATEGORY and it.get("purpose") != "shopping"]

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
                  + " total · 경쟁률 = 문서수 ÷ 월 검색량"
                  + f" · 선발 = 월 검색량 {min_volume:,}~{max_volume:,}회 범위 · 스캔 후보 {scan_keywords}개(목적별 {scan_quota})를 블로그 검색(display={TITLE_TOP_N}, sort=sim)으로 측정해 문서수·상위 {TITLE_TOP_N}개 글 제목 일치(titleMatchCount 0~{TITLE_TOP_N})·최근 {FRESH_WINDOW_DAYS}일 글 수(top10FreshCount) 기록"
                  + f" · 알짜 선발 = 목적별 목표(homepan {purpose_targets.get('homepan')} · shopping {purpose_targets.get('shopping')} · info {purpose_targets.get('info')})를 ratio 오름차순 → titleMatchCount 오름차순으로 채우고 남는 자리는 전체 알짜 순"
                  + " · 목적 = 가전/쇼핑(실물 소비재) 카테고리는 shopping, HOMEPAN_PATTERNS·뉴스 파생은 homepan(일회성 재난·사고·정치·민원·보험 제외), 나머지는 info"
                  + " · 쇼핑커넥트 제외 = 보험·금융·민원·인강·창업·매장·로또·복권·고객센터 등 SHOPPING_EXCLUDE_PATTERNS, 저품질은 HARD_EXCLUDE_PATTERNS로 제외"
                  + " · 뉴스 홈판 씨앗 = NAVER API HUB 뉴스 검색으로 최근 1~3일 제목에서 명사구 추출 → 검색광고 월 검색량으로 검증"
                  + " · 등급 = 오늘 실측 분포 백분위(상위 10% S+ · 25% S · 50% A · 75% B · 나머지 C)"
                  + f" · v5 2층 구조 = 1층 2~3단어 실측 코어(검색량·문서수·제목 일치·경쟁률) + 2층 3~5단어 확장 롱테일(쓸 제목·소제목 3개 템플릿 · 검색량 미측정) · 최소 검색량 하한 월 {min_volume:,}회"
                  + " · 중복 정규화 = 띄어쓰기·조사·어순·유의어·연도·일반 꼬리(추천·후기…)만 다른 키워드를 variant_key로 묶어 경쟁률·제목 빈틈이 좋은 대표 1개만 노출하고 나머지는 '유사어 N개'로 접음"
                  + " · 주제별 노출 상한 = 로또·복권 1 · 보험사·고객센터(보험사별) 2 · 연말정산·해돋이·넷플릭스·스키장 2 · 청소기 3"
                  + " · 쇼핑커넥트 엄격 분류 = 실물 상품 구매의도가 분명한 가전/쇼핑(실물 소비재)만, 보험·금융·고객센터·콜센터·전화번호·인강·창업·매장·로또·조리법·효능은 제외(info 또는 제외)"
                  + " · 쇼핑인사이트 = NAVER API HUB 쇼핑인사이트(키워드별 /shopping/v1/category/keywords → 없으면 분야별 /shopping/v1/categories) 상대 클릭 추이 7일 vs 직전 7일 · 30일 vs 직전 30일, 7일 표본이 얇으면 '30일 기준' 대체 표기"
                  + " · 검색어트렌드 = 데이터랩 60일 일간 7일/30일 기울기, 7일 표본이 얇으면 '30일 기준' 대체 표기(값 있는 날 5일 미만 또는 직전 7일 평균 0)"
                  + " · v5.7 세부 품목명 규칙 = 브랜드+포괄 대분류 1단어(샤크청소기·JBL스피커 등)는 세부 품목 씨앗(샤크 무선청소기·JBL 블루투스스피커 등)으로 확장하고, 2어절 이상 세부 품목·모델명 조합에 가점(일반 복합어보다 우선) · 세부 품목이 후보풀에 있으면 포괄 상위어는 스캔 후보에서 정제 제외 · 카드의 subKeywords(실제 국내 유통 라인업)는 검색량 미측정이며 실측 수치는 measuredFor(원본 키워드) 기준",
        "subkeyword_rules": {
            "enabled": bool(bs_cfg["enabled"]),
            "rule_count": len(bs_cfg["rules"]),
            "rules": [{"brand": r["brand"], "generic": r["generic"], "specific": r["specific"],
                       "subKeywordCount": len(r["subKeywords"])} for r in bs_cfg["rules"]],
            "seeds_added_for_query": bs_seed_added,
            "generic_heads_skipped": refined_out,
            "cards_with_subkeywords": [it["keyword"] for it in items if it.get("subKeywords")],
            "note": "subKeywords·refinedKeyword 는 실제 국내 유통이 확인된 라인업만 넣은 안내용 키워드이고 검색량·문서수는 미측정이다. 카드의 실측 수치(monthlySearches·docCount·ratio·grade·titleMatchCount)는 measuredFor 의 원본 키워드 기준이다.",
        }, 
        "grade_method": "percentile",
        "grade_basis": {
            "method": "percentile",
            "n": len(items),
            "rule": "경쟁률 오름차순 — 상위 10% S+ · 상위 25% S · 상위 50% A · 상위 75% B · 나머지 C",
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
        "purpose_targets": purpose_targets,
        "scan_quota": scan_quota,
        "hard_excluded": {"count": hard_excluded,
                          "top": dict(sorted(hard_hits.items(), key=lambda kv: (-kv[1], kv[0]))[:15])},
        "repeat_exclude": {
            "enabled": bool(rep_cfg.get("enabled", True)),
            "patterns": list(REPEAT_EXCLUDE_PATTERNS),
            "contact_lookup_patterns": list(CONTACT_LOOKUP_PATTERNS),
            "excluded_count": sum(repeat_hits.values()),
            "by_pattern": dict(sorted(repeat_hits.items(), key=lambda kv: (-kv[1], kv[0]))[:15]),
            "examples": repeat_examples,
            "note": "업체명만 바꾼 반복형(보험사·은행·카드사 전화번호·고객센터·콜센터, 로또 당첨번호 등)은 후보풀에서 제외하고, 남아도 theme_of가 '연락처 조회' 한 묶음(상한 1)으로 접는다. seed_keywords.json의 repeat_exclude.patterns로 추가·수정 가능.",
        },
        "homepan_news": news_summary,
        "selection": sel_summary,
        "alza": alza_summary,
        "expansion": exp_summary,
        "expansions": expansions_out,
        "v5": {
            "structure": "2층 키워드 — 1층: 2~3단어 실측 코어(월 검색량·문서수·제목 일치·경쟁률) / 2층: 3~5단어 확장 롱테일(쓸 제목 1개·소제목 3개 템플릿, 검색량 미측정)",
            "min_volume_floor": min_volume,
            "cluster": cluster_summary,
            "theme_cap": theme_summary,
            "shopping_strict": {
                "rule": "shopping은 가전/쇼핑(실물 소비재) 카테고리이면서 SHOPPING_HARD_EXCLUDE_PATTERNS(보험·금융·고객센터·전화번호·인강·창업·매장·로또·조리법·효능 등)에 걸리지 않은 키워드만",
                "shopping_count": by_purpose.get("shopping", 0),
                "reclassified_to_info": purpose_audit,
            },
            "trend_basis_rule": "최근 7일·직전 7일 중 값이 있는 날이 5일 미만이거나 직전 7일 평균이 0이면 30일(최근 30일 vs 직전 30일) 기준으로 대체 표기",
            "shopping_insight": shop_summary,
        },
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
            "by_category": {c: sum(1 for it in items if it["category"] == c)
                            for c in sorted({it["category"] for it in items})},
            "newsDerived": sum(1 for it in items if it.get("newsDerived")),
            "compound": sum(1 for it in items if it.get("compound")),
            "derived": sum(1 for it in items if it.get("derivedFrom")),
            "titleGap": sum(1 for it in items if int(it.get("titleMatchCount", 99)) <= TITLE_GAP_MAX),
            "ratioLe1": sum(1 for it in items if float(it["ratio"]) <= 1.0),
            "ratioLe2": sum(1 for it in items if float(it["ratio"]) <= 2.0),
            "ratioLe5": sum(1 for it in items if float(it["ratio"]) <= ALZA_RATIO_CUT),
            "variantsFolded": cluster_summary["folded_count"],
            "clustersWithVariants": cluster_summary["clusters_with_variants"],
            "themeCapped": theme_summary["capped_count"],
            "shoppingInsight": shop_summary.get("checked", 0),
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
