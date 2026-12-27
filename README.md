# 스마트 도구 (smart-tools)

설치 없이 브라우저에서 바로 쓰는 무료 생활 계산 도구 모음입니다. 모든 페이지는 정적 HTML/CSS/JS로 동작하며, 서버·백엔드가 없습니다.

- 사이트 주소: https://pepboy1.github.io/smart-tools/

## 구성

| 경로 | 도구 | 내용 |
| --- | --- | --- |
| `/` | 허브 | 아홉 도구로 가는 첫 화면 |
| `/saju-health/` | 맞춤사주 | 오행 분포·사주 6대 점수·오늘운세·2027 신년운세·오늘뭐먹지?·행운템 (재미로 보는 오행 웰빙 루틴) |
| `/gunghap/` | 궁합 | 연인·썸·부부·친구·동업 2인 궁합 — 5축 레이더(끌림·대화·현실·신뢰·지속력), 천간합·육합·삼합·충·원진 분석, 공유 카드 |
| `/jeongtong-saju/` | 정통사주 | 정밀 만세력 — 원국표(지장간·십신·12운성·12신살·공망·귀인/살), 오행·격국·용신, 10년 대운, 2027 정미년 세운·월운, 정통 5대 풀이, 진태양시 보정·야자시/조자시 |
| `/animal-oracle/` | 마음의 숲 오라클 | 흙·물·바람·불·영혼 5원소 25장 오리지널 동물 오라클 카드 — 오늘의 한 장(3D 플립), 두 장 관계 궁합(연인·부부·친구·동료, 케미 점수·좋은 점·조심할 점·노력할 점·메시지, 결과 복사), 쿠팡 파트너스 검색 위젯 |
| `/hanja-lab/` | 한·중·일 한자 랩 | 60자 한·중·일 한자 비교 학습 — 훈음·간체·병음·신자체·음훈독, Web Speech API 기기 내장 음성으로 독음·대표 단어 듣기(ko-KR·zh-CN·ja-JP, 1.0x/0.75x), 비교 퀴즈·따라쓰기·학습 현황. 순수 학습 앱(광고·제휴 없음) |
| `/unit-price/` | 단가 계산기 | 생수·물티슈·화장지·세탁세제·샴푸·커피·라면·건전지 단가 비교 |
| `/supplement-price/` | 영양제 단가 계산기 | 오메가3·마그네슘·비타민D·유산균 1일치·함량당 단가 비교 |
| `/price-radar/` | 가격 레이더 | 30일 가격 추이·목표가 알림 UI (현재 샘플 데이터) |
| `/coco-cart/` | 코코트 | 코스트코·트레이더스 이번 주 할인 카탈로그 — `deals.json`(현재) + `deals_history.json`(날짜별 스냅샷, `scripts/deals_history.py`로 append/diff/validate) |
| `/keyword-radar/` | 키워드 심마니 | 경쟁률(발행 문서수 ÷ 월 검색량)로 S+·S·A 꿀키워드(산삼 같은 틈새 키워드) 캐기 — 예시 데이터(API 연결 전)·직접 계산기·CSV/JSON 가져오기·제목 아이디어 복사. 실측 자동 갱신은 `collect_keywords.py` + 워크플로 원본 `keyword-radar/github-actions/keyword-radar-update.yml`(GitHub 웹에서 `.github/workflows/`로 한 번 복사; 피클 GitHub 연결에 workflows 권한 없음) + 네이버 무료 API 키를 GitHub Secrets에 등록 — 자세한 건 `keyword-radar/README_API_SETUP.md` |

## 공용 만세력 엔진

- `shared/manse.js` — `gunghap/`, `jeongtong-saju/`가 함께 쓰는 순수 JS 만세력 엔진(외부 유료 API 없음).
  - 절기: 한국천문연구원(KASI) 「24기 입기 시각(1920–2100), 2026-12-17 판」 중 1929–2028 구간.
  - 음양력: KARI 기준 음양력 데이터 1929–2027 구간(윤달 포함).
  - 일주: 1970-01-01 기준 일수 + 17 (mod 60) — 대한민국 표준 만세력과 300건 교차 검증.
  - 진태양시 보정(서울 −32분 등)·야자시/조자시·출생시간 모름(3기둥) 옵션 지원.

## 메모

- 개인정보 입력·전송이 없고, 입력값은 브라우저(localStorage 등)에만 저장됩니다. 공유 문구에는 생년월일이 포함되지 않습니다.
- 세 도구 페이지(`unit-price/`, `supplement-price/`, `price-radar/`)에는 쿠팡 파트너스 검색 위젯(`https://coupa.ng/cr2WVy` iframe)과 대가성 고지 문구("이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.")가 들어 있습니다.
  - `unit-price/`: 대표 상품 바로가기(`#quickGrid`) 아래
  - `supplement-price/`: 결과 카드 CTA 영역, 비교 링크 버튼 아래
  - `price-radar/`: 정렬 툴바 아래 목록 위 슬림 바 (가격·이력은 여전히 샘플 데이터)
- 방문자 카운터(abacus.jasoncameron.dev, ns `pepboy1-smart-tools`): 허브 `hub-total`/`hub-YYYY-MM-DD`, 맞춤사주 `saju-health-*`, 정통사주 `jeongtong-*`, 궁합 `gunghap-*`, 마음의 숲 오라클 `oracle-*`, 별빛 타로 `tarot-*`, 한자 랩 `hanjalab-*`.
- 한자 랩(`hanja-lab/`)의 발음 듣기는 별도 서버 없이 브라우저 내장 `speechSynthesis`를 사용합니다. 보이스가 없는 기기·브라우저에서는 토스트로 안내하며, 학습 기록은 `hl_*` 키로 localStorage에만 저장됩니다.
- GitHub Pages: `main` 브랜치 루트(`/`) 배포.
