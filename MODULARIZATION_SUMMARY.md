# Script Processor 모듈화 완료

## ✅ 완료된 작업

### 1. 프로세서 아키텍처 구축
- `BaseScriptProcessor`: 추상 기본 클래스
- `KinScriptProcessor`: 지식인 데이터 전용 프로세서
- `DefaultScriptProcessor`: 기본 대본 생성 프로세서
- `ScriptProcessorFactory`: 프로세서 선택 및 생성 팩토리

### 2. 소스 타입 자동 감지
- `detect_source_type()`: 콘텐츠 데이터에서 소스 타입 자동 감지
- 지식인 데이터: `notes`에 "질문:"과 "답변:" 포함 여부 확인
- PPTX 데이터: `images` 필드 존재 여부 확인

### 3. 프로세서 선택 규칙
- 규칙 기반 선택: `(concept_id, source_type)` → `processor_name`
- 컨셉 JSON 설정: `script_processor` 필드로 명시적 지정 가능
- 기본값: `default` 프로세서

### 4. Concept 클래스 확장
- `script_processor` 필드 추가 (선택적)
- JSON 로드/저장 시 자동 처리

## 📁 새로운 파일 구조

```
src/script_processors/
├── __init__.py
├── base_processor.py      # 추상 기본 클래스
├── kin_processor.py       # 지식인 데이터 전용
├── default_processor.py   # 기본 프로세서
└── processor_factory.py   # 팩토리 및 선택 로직
```

## 🔄 변경된 코드

### `main_new.py`

**이전:**
```python
# 하드코딩된 로직
if concept.concept_id == 'doctor_genie' and source_type == 'kin':
    # kin_processor 사용
else:
    # 기본 프롬프트 사용
```

**이후:**
```python
# 팩토리 패턴 사용
processor = ScriptProcessorFactory.create_processor(
    concept=concept,
    content_data=content_data
)
script = processor.generate(...)
```

## 🎯 사용 방법

### 기본 사용 (자동 감지)

```python
from src.script_processors.processor_factory import ScriptProcessorFactory

processor = ScriptProcessorFactory.create_processor(
    concept=concept,
    content_data=content_data
)

script = processor.generate(
    content_data=content_data,
    concept=concept,
    episode_title="에피소드 제목"
)
```

### 소스 타입 명시

```python
processor = ScriptProcessorFactory.create_processor(
    concept=concept,
    content_data=content_data,
    source_type='kin'  # 명시적 지정
)
```

### 컨셉 JSON에서 프로세서 지정

```json
{
  "concept_id": "doctor_genie",
  "script_processor": "kin_processor",  // 명시적 설정
  ...
}
```

## 🔍 프로세서 선택 우선순위

1. **컨셉 JSON의 `script_processor` 필드** (최우선)
2. **규칙 기반 선택**: `(concept_id, source_type)` 매핑
3. **기본값**: `default` 프로세서

## 📊 현재 프로세서 매핑

| 컨셉 | 소스 타입 | 프로세서 |
|------|----------|---------|
| `doctor_genie` | `kin` | `kin_processor` |
| 기타 | 기타 | `default` |

## 🚀 확장 방법

### 새로운 프로세서 추가

1. **프로세서 클래스 생성**
```python
# src/script_processors/custom_processor.py
from src.script_processors.base_processor import BaseScriptProcessor

class CustomScriptProcessor(BaseScriptProcessor):
    def generate(self, content_data, concept, episode_title, **kwargs):
        # 커스텀 로직
        pass
    
    def get_processor_name(self):
        return "custom_processor"
```

2. **팩토리에 등록**
```python
# src/script_processors/processor_factory.py
if processor_name == 'custom_processor':
    return CustomScriptProcessor()
```

3. **규칙 추가**
```python
processor_rules = {
    ('custom_concept', 'custom_source'): 'custom_processor',
}
```

## ✅ 장점

1. **확장성**: 새로운 프로세서를 쉽게 추가 가능
2. **모듈화**: 각 프로세서가 독립적으로 관리됨
3. **자동 선택**: 소스 타입과 컨셉에 따라 자동으로 적절한 프로세서 선택
4. **설정 기반**: 컨셉 JSON에서 프로세서를 명시적으로 지정 가능
5. **테스트 용이**: 각 프로세서를 독립적으로 테스트 가능
6. **코드 중복 제거**: 하드코딩된 로직 제거

## 📝 다음 단계

1. 새로운 프로세서 추가 시 위의 확장 방법 참고
2. 컨셉별 특화 프로세서 개발
3. 프로세서 성능 최적화
