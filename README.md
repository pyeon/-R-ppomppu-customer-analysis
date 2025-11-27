# 📱 뽐뿌 알뜰폰 크롤러

뽐뿌 휴대폰 게시판에서 알뜰폰 관련 정보를 자동 수집하는 시스템

## 🎯 주요 기능

### 1. 키워드 기반 필터링
- 11개 주요 키워드: 알뜰폰, MVNO, 0원, 유모바일, 미디어로그 등
- 제목 매칭으로 관련 게시물만 수집

### 2. 다양한 실행 모드
- **hourly_06/12/18/24**: 6시간마다 해당 시간대 게시물 수집
- **yesterday**: 어제 하루 전체 게시물 정리
- **past3days**: 최근 3일 게시물 종합 분석
- **manual**: 수동 실행

### 3. 자동화 스케줄
- **매 6시간**: KST 06:00, 12:00, 18:00, 24:00
- **매일 09:00**: 어제 하루 전체 정리

## 📁 파일 구조

```
├── config.py                          # 설정 파일
├── ppomppu_crawler.py                 # 메인 크롤러
├── .github/workflows/
│   └── ppomppu_mvno_crawler.yml      # GitHub Actions
├── market_data/ppomppu/              # 원본 데이터
│   ├── ppomppu_hourly_06_20251127_060015.json
│   ├── ppomppu_hourly_06_20251127_060015.xlsx
│   └── ...
└── analysis_reports/ppomppu/         # 분석 리포트
    ├── ppomppu_hourly_06_2025-11-27.md
    └── ...
```

## 🔧 설정

### 1. GitHub Secrets 설정
```
TELEGRAM_BOT_TOKEN          # 텔레그램 봇 토큰
TELEGRAM_CHAT_ID_PPOMPPU    # 텔레그램 채팅 ID
```

### 2. config.py 수정
```python
# 키워드 추가/수정
KEYWORDS = [
    "알뜰폰",
    "MVNO",
    # ... 추가 키워드
]

# 탐색 페이지 수 조정
MAX_PAGES = 15
```

## 💾 저장 형식

### 1. JSON (market_data/ppomppu/)
```json
{
  "collection_time": "2025-11-27T06:00:15+09:00",
  "mode": "hourly_06",
  "statistics": {
    "total_collected": 150,
    "keyword_matched": 23
  },
  "all_posts": [...],
  "filtered_posts": [...]
}
```

### 2. Excel (market_data/ppomppu/)
| date | matched_keyword | title | link | sort_key |
|------|----------------|-------|------|----------|
| 25/11/27 06:30 | 알뜰폰 | ... | ... | ... |

### 3. Markdown (analysis_reports/ppomppu/)
```markdown
# 📱 뽐뿌 알뜰폰 분석 리포트

## 📊 수집 정보
- 수집 시각: 2025-11-27 06:00:15
- 실행 모드: hourly_06
...
```

## 📱 Telegram 알림

### 요약 형식
```
📱 뽐뿌 알뜰폰 분석 완료

🎯 ⏰ 00:00~06:00 게시물
📅 2025-11-27 06:00 수집 (KST)

📊 수집 결과
  • 전체 수집: 150개
  • 키워드 매칭: 23개
  • 매칭률: 15.3%

🔑 검색 키워드
알뜰폰, MVNO, 0원, 유모바일, 미디어로그

💾 저장된 파일
  • JSON: ✅
  • Excel: ✅
  • Markdown: ✅

🕐 2025-11-27 06:00 KST
```

## 🚀 실행 방법

### 1. 자동 실행 (GitHub Actions)
- 스케줄에 따라 자동 실행
- 로그는 Actions 탭에서 확인

### 2. 수동 실행
```bash
# 로컬
python ppomppu_crawler.py manual

# 특정 모드
python ppomppu_crawler.py hourly_06
python ppomppu_crawler.py yesterday
python ppomppu_crawler.py past3days
```

### 3. GitHub Actions 수동 트리거
- Actions 탭 → "Ppomppu MVNO Crawler" → Run workflow
- 원하는 모드 선택 후 실행

## 📊 데이터 활용

### 1. 시간대별 트렌드 분석
```python
import json
import pandas as pd

# JSON 로드
with open('market_data/ppomppu/ppomppu_hourly_06_*.json') as f:
    data = json.load(f)

# 매칭률 분석
match_rate = data['statistics']['keyword_matched'] / data['statistics']['total_collected']
```

### 2. 키워드별 인기도 분석
```python
df = pd.read_excel('market_data/ppomppu/ppomppu_*.xlsx')
keyword_counts = df['matched_keyword'].value_counts()
```

### 3. 시계열 분석
```python
# 여러 파일 통합
import glob

files = glob.glob('market_data/ppomppu/*.xlsx')
df_list = [pd.read_excel(f) for f in files]
df_all = pd.concat(df_list)
```

## 🔍 GitHub Actions 제한 해결 패턴

이 크롤러는 GitHub Actions 사용량 제한을 우회하기 위해 다음 패턴을 사용합니다:

1. **API 호출** → 뽐뿌 웹 크롤링
2. **데이터 저장** → JSON, Excel, Markdown 3종 저장
3. **Git Push** → 저장소에 커밋
4. **Telegram 요약만** → 전체 데이터는 저장소에, 알림은 요약만

### 장점
- ✅ 저장소 활용으로 Actions 실행 시간 최소화
- ✅ 다중 포맷 저장으로 데이터 백업 및 활용성 증대
- ✅ Telegram은 요약만 전송하여 메시지 수 절감
- ✅ Git 히스토리로 모든 데이터 추적 가능

## ⚙️ 고급 설정

### 1. 크롤링 속도 조절
```python
# ppomppu_crawler.py
if page < MAX_PAGES:
    time.sleep(2)  # 페이지당 2초 대기
```

### 2. 키워드 가중치 설정
```python
# config.py - 향후 구현 가능
KEYWORD_WEIGHTS = {
    "알뜰폰": 1.0,
    "0원": 1.5,  # 더 중요한 키워드
}
```

### 3. 알림 임계값 설정
```python
# 매칭 게시물이 N개 이상일 때만 알림
MIN_POSTS_FOR_NOTIFICATION = 5
```

## 📈 성능 최적화

### 현재 설정
- 최대 페이지: 15페이지
- 페이지당 대기: 2초
- 예상 실행 시간: ~30초

### 최적화 옵션
```python
# 빠른 수집 (주의: 차단 위험)
MAX_PAGES = 10
time.sleep(1)

# 안전한 수집
MAX_PAGES = 20
time.sleep(3)
```

## 🐛 트러블슈팅

### 1. GitHub Actions 실패
```yaml
# permissions 확인
permissions:
  contents: write
```

### 2. Telegram 알림 안됨
- Secrets 설정 확인
- Chat ID 형식 확인 (숫자 또는 @channel)

### 3. 인코딩 에러
```python
# EUC-KR 인코딩 확인
response.encoding = 'euc-kr'
```

## 📝 라이센스

MIT License

## 🤝 기여

이슈 및 PR 환영합니다!
