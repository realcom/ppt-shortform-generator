# Script Processor 아키텍처

## 📋 개요

대본 생성 로직을 모듈화하여 컨셉과 소스 타입에 따라 적절한 프로세서를 자동으로 선택할 수 있도록 설계되었습니다.

## 🏗️ 구조

```
BaseScriptProcessor (추상 클래스)
  ├─ KinScriptProcessor (지식인 데이터 전용)
  └─ DefaultScriptProcessor (기본 컨셉 프롬프트)

ScriptProcessorFactory
  └─ 프로세서 선택 및 생성
```

## 🔧 주요 컴포넌트

### 1. BaseScriptProcessor
모든 프로세서의 추상 기본 클래스

```python
class BaseScriptProcessor(ABC):
    @abstractmethod
    def generate(content_data, concept, episode_title) -> List[Dict]
    @abstractmethod
    def get_processor_name() -> str
    def normalize_script(script_data) -> List[Dict]
```

### 2. KinScriptProcessor
지식인 데이터 전용 프로세서

- **사용 시점**: 닥터지니 컨셉 + 지식인 데이터
- **기능**: `kin_processor`를 사용하여 30초 초압축 대본 생성
- **특징**: 시그니처 오프닝 포함

### 3. DefaultScriptProcessor
기본 대본 생성 프로세서

- **사용 시점**: 일반적인 경우
- **기능**: 컨셉의 프롬프트 템플릿을 사용하여 Gemini API로 대본 생성

### 4. ScriptProcessorFactory
프로세서 선택 및 생성 팩토리

- **소스 타입 자동 감지**: `detect_source_type()`
- **프로세서 선택 규칙**: `get_processor_for_concept()`
- **프로세서 생성**: `create_processor()`

## 🔄 처리 흐름

```
[generate_script_with_concept 호출]
    ↓
[ScriptProcessorFactory.create_processor()]
    ↓
[소스 타입 감지 (detect_source_type)]
    ↓
[프로세서 선택 규칙 적용]
    ↓
[프로세서 인스턴스 생성/반환]
    ↓
[processor.generate() 실행]
    ↓
[표준 형식으로 정규화]
    ↓
[대본 반환]
```

## 📝 프로세서 선택 규칙

### 현재 규칙

```python
processor_rules = {
    ('doctor_genie', 'kin'): 'kin_processor',
    # 기본값: 'default'
}
```

### 확장 방법

1. **규칙 추가**: `processor_factory.py`의 `processor_rules`에 추가
2. **컨셉 JSON 설정**: 컨셉 JSON에 `script_processor` 필드 추가

```json
{
  "concept_id": "doctor_genie",
  "script_processor": "kin_processor",  // 명시적 설정
  ...
}
```

## 🎯 사용 예시

### 기본 사용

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
    source_type='kin'  # 명시적으로 지정
)
```

## 🔍 소스 타입 감지

### 감지 규칙

1. **지식인 데이터 (`kin`)**
   - `notes` 필드에 "질문:"과 "답변:"이 포함된 경우

2. **PPTX 데이터 (`pptx`)**
   - `images` 필드가 있는 경우

3. **기타**
   - `None` 반환 (기본 프로세서 사용)

### 커스텀 감지 로직 추가

`processor_factory.py`의 `detect_source_type()` 함수를 수정:

```python
def detect_source_type(content_data: List[Dict]) -> Optional[str]:
    # 기존 로직
    if ...:
        return 'kin'
    
    # 새로운 감지 로직 추가
    if custom_condition:
        return 'custom_type'
    
    return None
```

## 🚀 새로운 프로세서 추가

### 1. 프로세서 클래스 생성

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

### 2. 팩토리에 등록

```python
# src/script_processors/processor_factory.py
from src.script_processors.custom_processor import CustomScriptProcessor

class ScriptProcessorFactory:
    @classmethod
    def _create_processor_instance(cls, processor_name: str):
        if processor_name == 'custom_processor':
            return CustomScriptProcessor()
        # ...
```

### 3. 규칙 추가

```python
processor_rules = {
    ('custom_concept', 'custom_source'): 'custom_processor',
    # ...
}
```

## ✅ 장점

1. **확장성**: 새로운 프로세서를 쉽게 추가 가능
2. **모듈화**: 각 프로세서가 독립적으로 관리됨
3. **자동 선택**: 소스 타입과 컨셉에 따라 자동으로 적절한 프로세서 선택
4. **테스트 용이**: 각 프로세서를 독립적으로 테스트 가능
5. **설정 기반**: 컨셉 JSON에서 프로세서를 명시적으로 지정 가능

## 📊 프로세서 비교

| 프로세서 | 사용 시점 | 특징 |
|---------|---------|------|
| `kin_processor` | 닥터지니 + 지식인 | 30초 초압축, 시그니처 오프닝 |
| `default` | 일반적인 경우 | 컨셉 프롬프트 템플릿 사용 |

## 🔮 향후 확장 가능성

1. **PPTX 전용 프로세서**: PPTX 데이터에 최적화된 대본 생성
2. **PDF 전용 프로세서**: 논문/PDF 데이터 처리
3. **멀티모달 프로세서**: 이미지와 텍스트를 함께 활용
4. **컨셉별 커스텀 프로세서**: 각 컨셉마다 특화된 프로세서
