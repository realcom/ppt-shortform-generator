# URL 직접 파싱 테스트 가이드

## 테스트할 URL
```
https://kin.naver.com/qna/detail.naver?d1id=7&dirId=70104&docId=491277209&qb=6rG06rCV6rKA7KeE&enc=utf8
```

## 예상 흐름

### 1. 파서 선택 단계
```
python main_new.py
→ 입력 소스 선택: 3 (웹 크롤링)
→ 웹 크롤링 옵션: b (URL 직접 입력)
→ URL 입력: https://kin.naver.com/qna/detail.naver?...
```

### 2. 파서 실행
- `parser_factory.detect_source_type()` → `'kin'` 감지
- `KinParser` 인스턴스 생성
- `KinParser.parse()` 실행
  - `is_url = True` 감지
  - `collect_kin_data(url, ...)` 호출
  - `KinCollector.fetch_single_question(url)` 실행
  - 모바일 URL로 변환: `https://m.kin.naver.com/qna/dirs/70104/docs/491277209`
  - 크롤링 → 질문/답변 추출
  - 표준 형식으로 변환

### 3. JSON 저장
```
assets/temp/parsed/kin_url_491277209_parsed.json
```

### 4. InputSource 로드
- JSON 파일 로드
- 표준 데이터 형식으로 변환

### 5. 컨셉 선택
- 사용자가 컨셉 선택 (예: 닥터지니)

### 6. 대본 생성
- 컨셉 프롬프트 사용
- Gemini API 호출

### 7. 자산 생성
- TTS 생성
- 이미지 생성

### 8. 렌더링
- 최종 MP4 출력

## 확인 사항

### ✅ 수정 완료
1. `KinCollector.fetch_single_question()` 메서드 추가
2. `collect_kin_data()`가 URL을 감지하여 단일 질문 처리
3. `KinParser`가 URL을 감지하여 적절히 처리
4. `main_new.py`에서 URL 입력 옵션 제공

### ⚠️ 확인 필요
1. 실제 크롤링이 잘 되는지 (__NEXT_DATA__ 파싱)
2. 질문/답변이 제대로 추출되는지
3. 표준 형식 변환이 올바른지
4. 전체 파이프라인이 끝까지 실행되는지

## 테스트 명령어

```bash
# 1. 파서만 테스트
python -c "
from src.parsers.parser_factory import create_parser
parser = create_parser('kin', 'https://kin.naver.com/qna/detail.naver?d1id=7&dirId=70104&docId=491277209')
data = parser.parse()
print(f'수집 완료: {len(data)}개')
print(data[0] if data else '데이터 없음')
"

# 2. 전체 파이프라인 테스트
python main_new.py
# → 3 (웹 크롤링)
# → b (URL 직접 입력)
# → URL 붙여넣기
# → 컨셉 선택
```

## 예상 결과

### 표준 데이터 형식
```json
[
  {
    "slide_id": 1,
    "text": "특수건강검진 대장내시경 주기는 어떻게 되나요?",
    "notes": "질문: 이번에 특수건강검진을 받기로 했는데...\n답변: 대장내시경 주는 4년입니다...",
    "images": []
  }
]
```

### 최종 출력
- `assets/output/kin_url_491277209_doctor_genie_20260123/ep1_final.mp4`
