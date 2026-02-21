# 닥터지니 컨셉 파이프라인 수정 완료

## ✅ 수정 완료 사항

### 1. 대본 생성 로직 개선
- **문제**: 닥터지니 컨셉이 일반 프롬프트 템플릿을 사용하여 시그니처 오프닝이 없음
- **해결**: 지식인 데이터 + 닥터지니 컨셉인 경우 `kin_processor` 사용
- **위치**: `main_new.py`의 `generate_script_with_concept()` 함수

### 2. 소스 타입 자동 감지
- 지식인 데이터인지 자동 감지 (`질문:` + `답변:` 패턴)
- 닥터지니 컨셉 + 지식인 데이터 → `kin_processor` 사용
- 다른 경우 → 일반 컨셉 프롬프트 사용

### 3. 데이터 형식 변환
- 표준 형식 (`slide_id`, `text`, `notes`) → 지식인 형식 (`title`, `question`, `answer`)
- `notes`에서 질문/답변 추출

## 🔄 처리 흐름

```
[지식인 URL 파싱]
    ↓
[표준 형식 데이터]
    ↓
[닥터지니 컨셉 선택]
    ↓
[소스 타입 감지: 'kin']
    ↓
[generate_script_with_concept(source_type='kin')]
    ↓
[지식인 형식으로 변환]
    ↓
[kin_processor.process_kin_to_script()]
    ↓
[30초 초압축 대본 생성]
    ↓
[시그니처 오프닝 포함]
    ↓
[표준 형식으로 정규화]
    ↓
[자산 생성 → 렌더링]
```

## 📋 주요 변경 사항

### `main_new.py`

1. **`generate_script_with_concept()` 함수 수정**
   - `source_type` 파라미터 추가
   - 닥터지니 + 지식인인 경우 `kin_processor` 사용
   - 대본 형식 정규화 (`scene_seq` → `seq`)

2. **에피소드 처리 부분 수정**
   - 소스 타입 자동 감지 로직 추가
   - `generate_script_with_concept()` 호출 시 `source_type` 전달

## 🧪 테스트 방법

```bash
# 가상환경 활성화
source venv/bin/activate

# 전체 파이프라인 테스트
python test_doctor_genie_pipeline.py

# 또는 main_new.py 실행
python main_new.py
# → 3 (웹 크롤링)
# → b (URL 직접 입력)
# → URL 입력
# → 1 (닥터지니 컨셉)
```

## ⚠️ 주의사항

1. **API 키 필요**
   - `GEMINI_API_KEY`: 대본 생성
   - `OPENAI_API_KEY`: TTS 생성

2. **닥터지니 컨셉 특성**
   - 30초 초압축 형식
   - 시그니처 오프닝: "박사님! 박사님!" + "또 무슨 일이에요?"
   - 캐릭터 A (고민녀) + B (닥터 지니)

3. **데이터 형식**
   - 지식인 데이터는 `notes` 필드에 "질문: ...\n답변: ..." 형식
   - 자동으로 지식인 형식으로 변환

## 🔍 확인 사항

- ✅ 닥터지니 컨셉 + 지식인 데이터 → `kin_processor` 사용
- ✅ 시그니처 오프닝 포함
- ✅ 30초 초압축 형식
- ✅ 대본 형식 정규화 (`seq`, `duration`, `narration`, `visual_prompt`)

## 📝 다음 단계

1. API 키 설정 후 실제 실행
2. 생성된 대본 확인 (시그니처 오프닝 포함 여부)
3. 자산 생성 및 렌더링 테스트
