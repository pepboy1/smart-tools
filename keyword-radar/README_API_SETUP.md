# 키워드 심마니 — 네이버 무료 API 연결 가이드 (약 5분)

`keyword-radar/index.html`은 **지금도 바로 동작**합니다. 다만 API를 연결하기 전까지는 목록에 **`예시 데이터 · API 연결 전`** 배지가 붙고, 가상의 예시 수치가 보입니다.
아래 무료 키 5개를 GitHub Secrets에 한 번만 넣어 두면, GitHub Actions가 **실제 월 검색량·발행 문서수**로 `keyword-radar/keywords.json`을 갱신하고 사이트 배지가 **`실측 데이터 · 네이버 API`**로 바뀝니다.

> 🔒 **API 키는 절대 `index.html`이나 저장소 파일에 적지 않습니다.** 키는 GitHub Actions의 **Secrets**(암호화 저장소)에만 보관되고, Actions 실행 중에만 환경변수로 쓰입니다. 정적 사이트(GitHub Pages)는 키를 볼 수 없습니다.

---

## 1. 무엇을 쓰나요? (둘 다 무료)

| 값 | 어디서 | 무엇에 쓰나요 |
| --- | --- | --- |
| `NAVER_AD_API_KEY` | 네이버 검색광고 — **엑세스라이선스** | `keywordstool` 월 검색량 조회 |
| `NAVER_AD_SECRET_KEY` | 네이버 검색광고 — **비밀키** | 요청 서명(HMAC-SHA256) 생성 |
| `NAVER_AD_CUSTOMER_ID` | 네이버 검색광고 — **CUSTOMER_ID**(광고주 번호) | `X-Customer` 헤더 |
| `NAVER_CLIENT_ID` | NAVER API HUB(네이버 클라우드 플랫폼) — **Client ID** | 블로그 검색(NAVER API HUB) |
| `NAVER_CLIENT_SECRET` | NAVER API HUB(네이버 클라우드 플랫폼) — **Client Secret** | 블로그 검색(NAVER API HUB) |

(짧은 이름 `API_KEY`, `SECRET_KEY`, `CUSTOMER_ID`, `CLIENT_ID`, `CLIENT_SECRET`으로 넣어도 스크립트·워크플로가 똑같이 인식합니다.)

---

## 2. 네이버 검색광고 키 3개 받기

1. https://searchad.naver.com 에 네이버 아이디로 로그인합니다(광고를 집행하지 않아도 계정만 있으면 됩니다).
2. 광고 관리 화면(https://manage.searchad.naver.com)에서 **도구(Tools) → API 사용 관리(API Manager)** 로 들어갑니다.
3. **액세스 라이선스 발급**을 눌러 나온 값을 `NAVER_AD_API_KEY`로 적어 둡니다.
4. 같은 화면의 **비밀키** 값을 `NAVER_AD_SECRET_KEY`로 적어 둡니다.
5. **CUSTOMER_ID**(광고주 번호, 숫자)를 `NAVER_AD_CUSTOMER_ID`로 적어 둡니다.

> 화면 메뉴 이름은 시기에 따라 조금 다를 수 있습니다(예: 'API 사용 관리', 'API Manager').
> 비밀키는 요청 헤더로 나가지 않고 서명 계산에만 쓰입니다.

---

## 3. NAVER API HUB(ncloud) 키 2개 받기

> 2026-07-31 이후 신규 발급되는 블로그 검색 키는 **네이버 클라우드 플랫폼(NAVER API HUB)** 에서 발급합니다. (기본값 `NAVER_SEARCH_API_MODE=hub`)

1. https://www.ncloud.com 에 로그인 → **콘솔**에 접속합니다.
2. **Menu → All Services → Application Services → NAVER API HUB** 로 들어갑니다.
3. **Subscription → `[서비스 이용 신청]`** 을 누르고 약관에 동의합니다.
4. **Application → `[Application 등록]`** → **NAVER 검색** → **블로그**를 선택 → 이름을 입력(영문·숫자·`-`, 20자 이내) → 완료합니다.
5. **`[인증 정보]`** 에서 **Client ID** → `NAVER_CLIENT_ID`, **Client Secret** → `NAVER_CLIENT_SECRET` 로 적어 둡니다.

> 기존 네이버 개발자센터 키(2026-07-31 이전 발급, 2027-06-30 지원 종료 예정)를 계속 쓸 때는 GitHub Secrets에 `NAVER_SEARCH_API_MODE=developers` 를 하나 더 추가하면 기존 `openapi.naver.com` 방식으로 그대로 동작합니다. 기본값은 `hub`라서 새 키만 있으면 이 값은 넣지 않아도 됩니다.

---

## 4. GitHub Secrets에 넣기

1. https://github.com/pepboy1/smart-tools → **Settings → Secrets and variables → Actions** 로 갑니다.
2. **New repository secret**을 눌러 아래 5개를 하나씩 추가합니다.

   | Name | Value |
   | --- | --- |
   | `NAVER_AD_API_KEY` | 2번에서 받은 액세스라이선스 |
   | `NAVER_AD_SECRET_KEY` | 2번에서 받은 비밀키 |
   | `NAVER_AD_CUSTOMER_ID` | 2번에서 받은 CUSTOMER_ID |
   | `NAVER_CLIENT_ID` | 3번에서 받은 Client ID |
   | `NAVER_CLIENT_SECRET` | 3번에서 받은 Client Secret |

   *(짧은 이름 5개로 넣어도 됩니다: `API_KEY`, `SECRET_KEY`, `CUSTOMER_ID`, `CLIENT_ID`, `CLIENT_SECRET`.)*
   *(기존 개발자센터 키를 계속 쓸 때만 선택으로 `NAVER_SEARCH_API_MODE` = `developers` 를 추가합니다. 기본값 `hub`는 NAVER API HUB를 씁니다.)*

---

## 5. 워크플로 파일을 저장소에 올리기 (처음 한 번 · GitHub 웹에서 1분)

> ⚠️ 피클의 GitHub 연결에는 `workflows` 권한이 없어 `.github/workflows/` 파일을 자동으로 푸시하지 못했습니다. 그래서 워크플로 원본을 이 저장소의 **`keyword-radar/github-actions/keyword-radar-update.yml`** 에 "복사용 원본"으로 두었습니다. 아래처럼 GitHub 웹에서 한 번만 복사해 올려 주세요.

1. https://github.com/pepboy1/smart-tools → **Add file → Create new file**
2. 파일 이름 칸에 `.github/workflows/keyword-radar-update.yml` 입력
3. `keyword-radar/github-actions/keyword-radar-update.yml` 내용을 전부 복사해 붙여넣기
4. **Commit changes** (Commit directly to the `main` branch)

이러면 **Actions** 탭 왼쪽 목록에 **키워드 심마니 데이터 갱신**이 나타납니다.

---

## 6. 처음 한 번 수동 실행하기

1. https://github.com/pepboy1/smart-tools → **Actions** 탭 → 왼쪽에서 **키워드 심마니 데이터 갱신** 선택.
2. **Run workflow** → Branch `main` → 초록색 **Run workflow** 버튼.
3. 1~2분 뒤 초록 체크가 뜨면 `keyword-radar/keywords.json`이 커밋되고, 사이트(https://pepboy1.github.io/smart-tools/keyword-radar/)가 새로고침하면 배지가 **`실측 데이터 · 네이버 API … 갱신`**으로 바뀝니다. (Pages 반영에 몇 분 더 걸릴 수 있어요.)

### 키가 아직 없을 때도 실패하지 않습니다
워크플로에는 **Secrets 확인 가드**가 있습니다. 5개 중 하나라도 비어 있으면 수집을 건너뛰고 정상 종료(초록 체크)하므로 실패 메일이 오지 않습니다.
`collect_keywords.py`도 키가 없으면 `[건너뜀] …`만 출력하고 exit 0으로 끝납니다.

---

## 7. 매일 자동 갱신으로 바꾸기 (선택)

키 연결과 수동 실행이 확인되면 `.github/workflows/keyword-radar-update.yml`에서 아래 주석을 풀고 커밋하면 매일 오전 9시(KST)에 자동으로 갱신됩니다.

```yaml
  schedule:
    - cron: "0 0 * * *"   # 09:00 KST (UTC 00:00)
```

- 수집 범위는 `keyword-radar/seed_keywords.json`의 씨앗 키워드(주제 9개: 생활/정보 · 건강/의학 · 맛집/요리 · 가전/쇼핑 · 자동차/모빌리티 · 금융/정책 · 여행/방송 · 육아/반려동물 · 교육/취업, 약 430개)와 그 연관 키워드, 머리 키워드에 접미어(일반 12개 · 쇼핑 실물 13개)를 붙여 실측한 복합검색어 조합, 그리고 `homepan_news` 주제 쿼리(연말정산·지원금·건강·다이어트·방송·넷플릭스·여행·신제품·스마트폰·전세·적금·설날·겨울방학·운세·맛집·편의점 신상 등 32개)로 최근 3일 뉴스 제목에서 뽑아 검색광고 월 검색량으로 검증한 실시간 홈판 씨앗입니다. 씨앗을 고치거나 추가하면 다음 실행부터 반영됩니다.
- 한 번 실행에 검색광고 API 약 90회(씨앗 5개씩 묶음) + 약 65~75회(복합 확장 조합 5개씩 묶음, `expansion.max_bases` 28 × 접미어 약 12개) + 약 25회(뉴스 명사구 검증) · 뉴스 검색 약 32회(주제) + 최대 40회(홈판 신호) · 검색어트렌드 약 10회 · 블로그 검색 최대 280회(`scan_keywords`, 기본)를 호출합니다. 무료 일일 한도(25,000회) 안에서 여유롭게 돌고, 호출 사이에 짧은 간격을 둡니다.
- 워크플로의 `scan_keywords`·`max_keywords`·`min_volume`은 `.github/workflows/keyword-radar-update.yml`의 실행 명령에 인자로 바꿀 수 있습니다(예: `--max-keywords 280 --final-keywords 150` · `--max-keywords`가 블로그 스캔 수, `--final-keywords`가 최종 수록 수).

---

## 8. 내 PC에서 미리 시험하기 (선택)

```bash
export NAVER_AD_API_KEY="..."
export NAVER_AD_SECRET_KEY="..."
export NAVER_AD_CUSTOMER_ID="..."
export NAVER_CLIENT_ID="..."
export NAVER_CLIENT_SECRET="..."
# 기존 개발자센터 키를 쓸 때만: export NAVER_SEARCH_API_MODE="developers"

python3 keyword-radar/collect_keywords.py --max-keywords 5 --final-keywords 3 --out /tmp/keywords_test.json
```

`/tmp/keywords_test.json`을 열어 항목이 나오면 정상입니다.

---

## 9. 계산 방식과 주의할 점

- **월 검색량** = 검색광고 키워드도구의 `monthlyPcQcCnt + monthlyMobileQcCnt`. 10 미만은 API가 `"< 10"` 문자열을 주므로 보수적으로 5로 계산합니다.
- **발행 문서수** = NAVER API HUB 블로그 검색의 `total`(기본값 · `NAVER_SEARCH_API_MODE=developers`이면 네이버 개발자센터 OpenAPI의 `total`).
- **제목 일치·신선도(v3, 2026-12-27)**: 블로그 검색을 `display=10`·`sort=sim`으로 한 번에 받아(추가 호출 0회) 상위 10개 글의 제목에서 HTML 태그·공백을 지우고 키워드가 그대로 들어간 글 수 `titleMatchCount`(0~10)와 비율 `titleMatchRate`, 최근 90일 안에 올라온 글 수 `top10FreshCount`(`postdate` 기준)를 기록합니다. 제목 일치가 적을수록 '제목 빈틈'(상위 노출 글들이 제목으로 그 키워드를 노리는 글이 거의 없음)입니다.
- **후보 선발(v4, 목적별 배분)**: 월 검색량 300~50,000회만 선발합니다 — 초대형 단일 브랜드·포털어는 검색량 상한(50,000회)에서 빠지고, 고객센터·콜센터·전화번호·로또·복권·프로토·토토·인강·보험사·창업·매장·지점·시험접수·재난 날씨·포털/브랜드/차종명 단독어는 `HARD_EXCLUDE_PATTERNS`로 후보풀에서 아예 뺍니다. 검색량 구간 비중은 소형 300~5,000(50%) · 중형 5,000~15,000(30%) · 중대형 15,000~30,000(15%) · 상한 30,000~50,000(5%)이고, 구간 목표의 약 85%(`compound_share`)는 **복합검색어**로 채웁니다. 스캔 후보 280개는 목적별 배분 `scan_quota`(homepan 60 · shopping 100 · info 120)으로 나눠 뽑고, homepan은 뉴스 파생 후보를 먼저 최대 30개, shopping은 실물 상품 씨앗 가족(씨앗으로 시작하는 키워드)을 먼저 최대 55개(`seed_family_quotas.shopping`) 스캔 대상에 넣습니다. (`seed_keywords.json`의 `min_monthly_volume`·`max_monthly_volume`·`volume_bands`·`max_keywords`·`compound_share`·`purpose_targets`·`scan_quota`로 조정 가능)
- **알짜 선발(v4)**: 위 방식으로 뽑은 후보 280개(`scan_keywords`)를 블로그 검색으로 실제 측정한 뒤, 목적별 목표 `purpose_targets`(homepan 26 · shopping 44 · info 80 = 150)만큼 목적별로 `ratio` 오름차순 → `titleMatchCount` 오름차순(제목 빈틈 우선) → 검색량 큰 순으로 고르고, 남는 자리는 전체 알짜 순으로 채웁니다. 결과 통계는 `keywords.json`의 `alza`·`selection`에 기록됩니다.
- **정렬**: 화면 기본은 추천순(경쟁률 로그 + 제목 일치 벌점 − 검색량 가점)이고, 경쟁률 낮은순 · 제목 빈틈순 · 검색량순 · 문서수 적은순 · 급상승순을 고를 수 있습니다.
- **경쟁률** = 발행 문서수 ÷ 월 검색량. 낮을수록 꿀키워드(저경쟁).
- **등급(실측 분포 백분위, 알파벳 전용)**: 고정 임계값 대신 **오늘 실측한 키워드들의 경쟁률 분포**로 등급 컷을 정합니다 — 경쟁률 오름차순 상위 10% `S+` · 상위 25% `S` · 상위 50% `A` · 상위 75% `B` · 나머지 `C`. 등급 표기는 화면·배지·필터·범례·제목·OG에서 **알파벳만** 씁니다. 컷은 `keywords.json`의 `thresholds`·`grade_basis`에 저장되고 화면에도 “오늘 실측 N개 기준”으로 표시됩니다. 예시 데이터·직접 계산기·내 CSV는 고정 기준(`S+` 0.05 미만 · `S` 0.15 미만 · `A` 0.40 미만 · `B` 1.00 미만 · `C` 그 이상)을 씁니다.
- **목적(purpose)**: 키워드마다 `homepan`(📣 홈판·핫이슈 — `HOMEPAN_PATTERNS` 시즌·방송·일정·운세·연말정산 + 뉴스 파생, 일회성 재난·사고·정치·민원·보험은 제외) / `shopping`(🛒 쇼핑커넥트 — **가전/쇼핑(실물 소비재) 카테고리** 키워드만, 보험·금융·민원·교육·매장·의료·도박·날씨 재난은 `SHOPPING_EXCLUDE_PATTERNS`·`SHOPPING_HARD_EXCLUDE_PATTERNS`로 차단) / `info`(📖 정보·검색 — 나머지)로 자동 태깅합니다. 규칙은 `collect_keywords.py`의 `purpose_of()`와 `index.html`의 `purposeOf()`가 같습니다.
- **지난 시즌 자동 제외**: KST 오늘 날짜 기준으로 시즌이 지난 키워드는 후보 선발 전에 자동으로 뺍니다(`EXPIRED_SEASON_RULES`). 크리스마스·성탄절·산타·루돌프·크리스마스트리 `12/26~10/31`, 블랙프라이데이·블프 `12/5~10/15`, 할로윈 `11/2~9/15`, 빼빼로데이 `11/13~10/15`, 발렌타인 `2/16~1/15`, 화이트데이 `3/16~2/15`, 어버이날·스승의날 `5/17~4/10`, 추석 `10/20~8/14`(8/15~10/19 유효), 설날·설연휴 `2/21~12/14`(12/15~2/20 유효) 제외(제외 기간은 연말을 넘어가는 형태 또는 그 안). 수능은 연중 정보성 검색이 꾸준해 자동 제외하지 않습니다. 제외 건수는 `keywords.json`의 `season_excluded`에 기록됩니다.
- **뉴스 기반 홈판 씨앗(v4)**: `homepan_news.topics` 주제 쿼리로 NAVER API HUB 뉴스 검색(`sort=date`, `display=20`)을 호출해 최근 3일 기사 제목에서 명사구(1~2어절·조사 제거)를 뽑고, 검색광고 키워드도구로 월 검색량을 검증해 300~50,000회 범위의 명사구를 `homepan` 후보로 더합니다(주제어가 들어간 명사구만 남기고 인물명·날짜는 버리며, 재난·사고·정치·범죄·민원·보험·고객센터 패턴은 `HOMEPAN_EXCLUDE_PATTERNS`로 제외). 집계는 `keywords.json`의 `homepan_news`에 기록됩니다.
- **검색어트렌드 신호(📈 급상승)**: 상위 20개(경쟁률순) + `homepan` 키워드를 데이터랩 검색어트렌드(`POST https://naverapihub.apigw.ntruss.com/search-trend/v1/search`, 일간 30일, 5그룹씩)로 조회해 최근 7일 평균 vs 직전 7일 평균 기울기(`trendDelta`)를 기록합니다. +15% 초과면 📈 급상승 배지.
- 뉴스·트렌드 호출은 선별 키워드에만 하고, 403/404·429 등 오류가 나면 경고만 남기고 수집은 그대로 계속합니다(신호 항목은 비어 있음).
- **복합 키워드 확장**: 머리 키워드(중형 5,000~300,000회, 대형 300,000회 초과~2,000만 회, 공백 없음·2~6자, 저품질 제외)에 접미어를 붙인 조합(28개 베이스 × 접미어 약 12개)을 검색광고 API로 실측 조회합니다. `가전/쇼핑`(쇼핑커넥트) 베이스에는 `추천·순위·비교·선물세트·가성비·대용량·소형·미니·1인용·무선·저소음·원목·겨울용` 실물 구매 의도 접미어를, 그 밖의 베이스에는 `후기·비교·가격·방법·단점·차이·원인·효능·양식·사용법·설치·정리`를 붙입니다. 실측된 조합은 (1) 월 300~50,000회이면 후보로 더해 선발 대상에 넣고(선발되면 `derivedFrom`·`derivedSuffix` 표시), (2) 실측 검색량은 `keywords.json`의 `expansions`에 담아 카드의 **복합 확장 칩**에 씁니다.
- 검색광고 API는 공백을 지워 집계하므로 씨앗 키워드는 공백을 지워 보내고, 표시는 원래 띄어쓰기로 합니다. 연관 키워드는 API가 돌려준 형태(공백 없음) 그대로 표시됩니다.
- 네이버 블로그 `total`은 띄어쓰기·시점·필터에 따라 달라질 수 있습니다. 꿀키워드 판정 전에 사이트의 **네이버 검색 확인** 버튼으로 실제 문서를 한 번 확인하세요.
- 수집 데이터는 참고용이며, 네이버 각 서비스 이용약관·API 호출 정책을 지켜 사용하세요. 과도한 호출이나 재판매는 하지 않습니다.
- 블로그 검색은 NAVER API HUB의 **일일 호출 한도 25,000회** 안에서 동작합니다.

---

## 10. v5 (2026-12-28) — 2층 구조 · 중복 정규화 · 쇼핑커넥트 엄격 분류 · 발행 큐 카드

- **2층 키워드 구조**: 1층은 2~3단어 **실측 코어**(월 검색량·발행 문서수·제목 일치율·경쟁률을 API로 실측), 2층은 3~5단어 **확장 롱테일**(카드의 `📌 쓸 제목 1개` · `📑 소제목 3개` 템플릿). 검색광고 API가 4~5단어를 `10 미만`으로 뭉개므로 2층 소제목에는 검색량을 붙이지 않고 “미측정 템플릿”으로 표기합니다. `keywords.json` 각 항목의 `tier`·`wordCount`·`subheads`·`evidence`에 들어갑니다.
- **최소 검색량 하한**: `seed_keywords.json`의 `min_monthly_volume`을 500으로 올려 월 500회 미만의 수요 없는 키워드를 거릅니다.
- **중복 정규화(변형 클러스터)**: 띄어쓰기·조사·어순·유의어(`디비↔DB`, `초등학교↔초등` 등)·연도·일반 꼬리(`추천`·`후기`·`비교`·`가격`·`순위` 등)만 다른 키워드는 `variant_key()`로 묶어 **대표 1개만 노출**하고 나머지는 카드의 `🔁 유사어 N개` 접기로 넣습니다. 대표는 경쟁률(`ratio`) → 제목 빈틈(`titleMatchCount`) → 검색량 순으로 고릅니다. 각 항목에 `clusterKey`·`clusterSize`·`variants`가 기록되고, 접힌 목록은 `v5.cluster`에 남습니다.
- **주제별 노출 상한**: 같은 주제가 탭을 도배하지 않게 `theme_of()`로 상한을 둡니다 — 로또·복권 1, 보험사·고객센터(보험사별) 2, 연말정산 2, 해돋이·일출 2, 넷플릭스 2, 스키장 2, 청소기 3, 마그네슘·경량패딩·가습기·제습기·입학선물 2. 한도 초과분은 `v5.theme_cap`에 기록합니다.
- **쇼핑커넥트 엄격 분류**: `shopping`은 `가전/쇼핑`(실물 소비재) 카테고리이면서 `SHOPPING_HARD_EXCLUDE_PATTERNS`(보험·금융·고객센터·콜센터·전화번호·다이렉트·인강·창업·매장·로또·조리법·효능 등)에 걸리지 않은 키워드만. 보험·금융·고객센터·전화번호·로또는 `HARD_EXCLUDE_PATTERNS`로 후보풀에서도 뺍니다(이중 안전장치).
- **쇼핑인사이트(NAVER API HUB)**: 같은 `NAVER_CLIENT_ID`·`NAVER_CLIENT_SECRET` 키로 `POST https://naverapihub.apigw.ntruss.com/shopping/v1/category/keywords`(키워드별 클릭 추이)를 호출하고, 표본이 없으면 `POST .../shopping/v1/categories`(분야별 클릭 추이)로 폴백합니다. 최근 7일 vs 직전 7일, 최근 30일 vs 직전 30일 상대 클릭 추이를 계산해 쇼핑 점수·배지(`🛒 클릭 +X%`)·근거 한 줄에 반영하고, 7일 표본이 얇으면 `30일 기준`으로 대체 표기합니다. API가 권한·한도 문제로 실패하면 오류 수만 기록하고 수집은 그대로 계속합니다(안전 폴백). NCP 콘솔에서 쇼핑인사이트 API가 활성화돼 있어야 키워드별 값이 채워집니다.
- **검색어트렌드 60일 확장**: 데이터랩 검색어트렌드를 60일 일간으로 받아 7일/30일 기울기를 함께 계산하고, 최근 7일·직전 7일 중 값이 있는 날이 5일 미만이거나 직전 7일 평균이 0이면 `trendBasis: "30d"`(30일 기준)로 대체 표기합니다.
- **발행 큐 카드**: 카드마다 `📌 쓸 제목 1개`(기존 `~ 총정리` 문구 제거, 원클릭 복사) · `📑 소제목 3개`(3~5단어 확장 롱테일 템플릿, 개별/3개 일괄 복사) · `🧾 근거 한 줄`(월 검색량·문서수·경쟁률·제목 일치·7일/30일 트렌드·쇼핑 클릭 추이)을 표시합니다.
- **반복형 연락처·번호 조회 제외(설정 가능, v5.1)**: `seed_keywords.json`의 `repeat_exclude.patterns`에 지정한 단어(`전화번호`·`고객센터`·`콜센터`·`대표번호`·`상담원`·`사고접수`·`1대1문의`·`로또번호`·`당첨번호` 등)가 들어간 키워드는 **쇼핑커넥트·정보 탭 구분 없이** 후보풀에서 뺍니다. 남아 있는 경우에도 `theme_of()`가 `연락처 조회` 한 묶음(노출 상한 1)으로 접어 업체명만 바꿔 반복되는 항목이 목록을 채우지 못합니다. 새 반복 유형은 `repeat_exclude.patterns` 배열에 단어를 하나 추가하면 다음 실행부터 반영됩니다. `keywords.json`의 `repeat_exclude`에 제외 패턴·건수·예시가 기록됩니다.
