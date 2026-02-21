# URL 직접 파싱 기능 추가 완료

## ✅ 수정 완료 사항

### 1. `KinCollector.fetch_single_question()` 메서드 추가
- 단일 URL에서 질문/답변을 크롤링하는 메서드
- 기존 `collect()` 메서드의 크롤링 로직 재사용
- `__NEXT_DATA__` JSON 파싱으로 질문/답변 추출

### 2. `collect_kin_data()` 함수 개선
- URL을 감지하여 단일 질문 모드로 전환
- 검색어와 URL 모두 처리 가능

### 3. `KinParser` 개선
- URL 감지 로직 추가 (`is_url` 속성 활용)
- URL인 경우 적절한 파일명 생성
- 크롤링 실패 시 에러 처리

### 4. `main_new.py` URL 입력 지원
- 웹 크롤링 옵션에서 URL 직접 입력 가능
- 자동 타입 감지 및 파서 선택

## 🔄 전체 파이프라인 흐름

```
[URL 입력]
    ↓
[parser_factory.detect_source_type()] → 'kin' 감지
    ↓
[KinParser 인스턴스 생성]
    ↓
[KinParser.parse()]
    ↓
[collect_kin_data(url)] → URL 감지
    ↓
[KinCollector.fetch_single_question(url)]
    ↓
[모바일 URL 변환] → 크롤링 → 질문/답변 추출
    ↓
[표준 형식 변환]
    ↓
[JSON 저장]
    ↓
[InputSource 로드]
    ↓
[컨셉 선택]
    ↓
[대본 생성] → [자산 생성] → [렌더링]
    ↓
[최종 MP4 출력]
```

## 📋 구조상 논의 사항

### 1. URL 처리 방식
**현재 구조:**
- `KinParser`가 URL을 받으면 `collect_kin_data()`를 호출
- `collect_kin_data()`가 URL을 감지하여 `fetch_single_question()` 호출

**장점:**
- 기존 함수 재사용
- 검색어와 URL 모두 동일한 인터페이스

**개선 가능성:**
- `KinParser`에서 직접 URL을 처리하는 방법도 고려 가능
- 하지만 현재 구조가 더 일관성 있음

### 2. 에러 처리
**현재:**
- 크롤링 실패 시 `None` 반환
- `KinParser`에서 빈 리스트 체크 후 에러 발생

**개선 가능성:**
- 더 구체적인 에러 메시지
- 재시도 로직 추가

### 3. 파일명 생성
**현재:**
- URL인 경우: `kin_url_{docId}.json`
- 검색어인 경우: `kin_{query}_{max_results}.json`

**충돌 가능성:**
- 같은 docId를 가진 URL이 여러 번 입력되면 덮어쓰기
- 타임스탬프 추가 고려 가능

## 🧪 테스트 시나리오

### 시나리오 1: URL 직접 입력
```
입력: https://kin.naver.com/qna/detail.naver?d1id=7&dirId=70104&docId=491277209
예상 결과:
- 단일 질문 크롤링
- 표준 형식 데이터 1개
- 영상 1개 생성
```

### 시나리오 2: 검색어 입력
```
입력: "대장내시경"
예상 결과:
- 검색 결과 수집
- 표준 형식 데이터 여러 개
- 에피소드 분할 후 영상 여러 개 생성
```

## ⚠️ 주의사항

1. **네이버 API 키 필요**: 크롤링은 API 키 없이도 가능하지만, 검색 기능은 API 키 필요
2. **크롤링 딜레이**: 서버 부하 방지를 위해 딜레이 포함
3. **JavaScript 렌더링**: `__NEXT_DATA__` 방식으로 해결했지만, 구조 변경 시 문제 가능

## 🔮 향후 개선 가능성

1. **캐싱**: 같은 URL을 다시 파싱할 때 캐시 사용
2. **배치 처리**: 여러 URL을 한 번에 처리
3. **에러 복구**: 크롤링 실패 시 재시도
4. **진행 상황 표시**: 크롤링 중 진행률 표시
