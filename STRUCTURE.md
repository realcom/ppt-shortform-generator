# 🏗️ 새로운 프로젝트 구조

## 📋 개요

프로젝트가 **파서 기반 구조**로 재설계되었습니다. 입력 소스는 전처리된 JSON 파일을 받고, 파서는 범용적으로 사용 가능하되 특수한 경우(예: 지식인)는 고정된 파싱 방식을 사용합니다.

## 🔄 새로운 워크플로우

```
[사용자 입력]
    ↓
[파서 선택 및 실행] → JSON 파일 생성
    ↓
[JSON 파일 로드] (InputSource)
    ↓
[컨셉 선택]
    ↓
[대본 생성] → [자산 생성] → [렌더링]
    ↓
[최종 MP4 출력]
```

## 📂 디렉토리 구조

```
ppt-shortform-generator/
├── src/
│   ├── parsers/              # 파서 모듈
│   │   ├── __init__.py
│   │   ├── base_parser.py   # 추상 기본 클래스
│   │   ├── pptx_parser.py   # PPTX 파서
│   │   ├── pdf_parser.py    # PDF 파서 (미구현)
│   │   ├── web_parser.py    # 웹 파서 (추상 클래스)
│   │   ├── kin_parser.py    # 지식인 전용 파서 (WebParser 상속)
│   │   └── parser_factory.py # 파서 팩토리
│   ├── input_sources.py      # JSON 파일 로더
│   ├── concept.py            # 컨셉 관리
│   ├── kin_collector.py     # 기존 지식인 수집기 (유지)
│   ├── kin_processor.py     # 기존 지식인 처리기 (유지)
│   └── ...
├── assets/
│   ├── concepts/             # 컨셉 정의 파일
│   ├── temp/
│   │   └── parsed/           # 파싱된 JSON 파일 저장
│   └── ...
└── main_new.py               # 통합 메인 인터페이스
```

## 🔧 파서 시스템

### 상속 구조

```
BaseParser (추상 클래스)
  ├─ PPTXParser
  ├─ PDFParser
  └─ WebParser (추상 클래스)
      └─ KinParser (구체 구현)
```

### BaseParser (추상 클래스)

모든 파서는 `BaseParser`를 상속받습니다:

```python
class BaseParser(ABC):
    def parse(self) -> List[Dict[str, Any]]:
        """표준 형식으로 변환"""
        pass
    
    def get_parser_type(self) -> str:
        """파서 타입 반환"""
        pass
    
    def get_source_name(self) -> str:
        """소스 이름 반환"""
        pass
```

### WebParser (추상 클래스)

웹 파싱의 공통 기능을 제공하는 추상 클래스:

```python
class WebParser(BaseParser, ABC):
    def _is_url(self, source: str) -> bool:
        """URL인지 확인"""
        pass
    
    def _extract_domain(self) -> Optional[str]:
        """도메인 추출"""
        pass
```

### KinParser (구체 구현)

`WebParser`를 상속받아 지식인 전용 파싱을 구현:

```python
class KinParser(WebParser):
    def parse(self) -> List[Dict[str, Any]]:
        """지식인 데이터 수집 및 변환"""
        # kin_collector 사용
        pass
```

### 표준 데이터 형식

모든 파서는 다음 형식으로 변환합니다:

```python
[
    {
        "slide_id": 1,
        "text": "본문 텍스트",
        "notes": "발표자 노트",
        "images": ["path/to/image.png"]
    }
]
```

### 파서 종류

1. **PPTXParser**: PPTX 파일 파싱
2. **PDFParser**: PDF 파일 파싱 (미구현)
3. **WebParser**: 웹 파싱 추상 클래스
4. **KinParser**: 네이버 지식인 전용 파서 (WebParser 상속)

### Parser Factory의 URL 패턴 매칭

`parser_factory.py`의 `_detect_web_parser_type()` 함수가 URL 패턴에 따라 적절한 파서를 선택합니다:

```python
WEB_PARSER_PATTERNS = {
    'kin.naver.com': 'kin',
    'm.kin.naver.com': 'kin',
    # 추가 패턴 등록 가능
}
```

특정 URL이 패턴에 매칭되면 해당 전용 파서(예: `KinParser`)를 사용합니다.

## 📥 InputSource 시스템

### JSON 파일만 받음

`InputSource`는 이제 **전처리된 JSON 파일**만 받습니다:

```python
class JSONInputSource:
    def load(self) -> List[Dict[str, Any]]:
        """JSON 파일을 로드하여 표준 형식으로 변환"""
        pass
```

### 사용 흐름

1. 파서가 소스를 파싱 → JSON 파일 생성
2. `JSONInputSource`가 JSON 파일 로드
3. 표준 형식 데이터로 변환

## 🔗 기존 코드와의 연동

### kin_collector.py

기존 `kin_collector.py`는 그대로 유지되며, `KinParser`에서 사용됩니다:

```python
# KinParser에서
from src.kin_collector import collect_kin_data

kin_data = collect_kin_data(query=query, max_results=max_results)
```

### kin_processor.py

기존 `kin_processor.py`는 대본 생성 단계에서 필요시 사용할 수 있습니다.

## 🚀 사용 방법

### 1. 파서 실행 및 JSON 생성

```python
from src.parsers.parser_factory import create_parser

# PPTX 파싱
parser = create_parser('pptx', 'assets/input/medical.pptx')
data = parser.parse()

# JSON 저장
import json
with open('assets/temp/parsed/medical_parsed.json', 'w') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
```

### 2. JSON 파일 로드

```python
from src.input_sources import create_input_source

source = create_input_source('assets/temp/parsed/medical_parsed.json')
data = source.load()
```

### 3. 통합 인터페이스 사용

```bash
python main_new.py
```

1. 입력 소스 선택 (PPTX/PDF/웹/JSON)
2. 파서 실행 → JSON 생성
3. 컨셉 선택
4. 자동 처리

## 🔮 확장 방법

### 새로운 웹 파서 추가

1. `src/parsers/`에 새 파서 클래스 생성 (WebParser 상속):

```python
from src.parsers.web_parser import WebParser

class BlogParser(WebParser):
    def parse(self) -> List[Dict[str, Any]]:
        # 파싱 로직
        pass
    
    def get_parser_type(self) -> str:
        return "blog"
```

2. `parser_factory.py`에 등록:

```python
parser_map = {
    'blog': BlogParser,
    # ...
}

WEB_PARSER_PATTERNS = {
    'blog.naver.com': 'blog',  # 추가
}
```

### 새로운 파일 형식 파서 추가

1. `BaseParser` 상속하여 새 파서 생성
2. `parser_factory.py`에 등록

## 📊 데이터 흐름 예시

### 지식인 파싱 예시

```
1. 사용자 입력: "무릎 통증" (검색어)
   ↓
2. parser_factory가 'kin' 타입 감지
   ↓
3. KinParser 인스턴스 생성
   ↓
4. kin_collector.collect_kin_data() 호출
   ↓
5. 표준 형식 데이터 생성
   ↓
6. JSON 파일 저장: assets/temp/parsed/kin_무릎통증_parsed.json
   ↓
7. JSONInputSource로 로드
   ↓
8. 대본 생성 → 자산 생성 → 렌더링
```

### PPTX 파싱 예시

```
1. 사용자 입력: "assets/input/medical.pptx"
   ↓
2. PPTXParser 인스턴스 생성
   ↓
3. slides_parser.parse_pptx() 호출
   ↓
4. 표준 형식 데이터 생성
   ↓
5. JSON 파일 저장: assets/temp/parsed/medical_parsed.json
   ↓
6. JSONInputSource로 로드
   ↓
7. 대본 생성 → 자산 생성 → 렌더링
```

## ✅ 장점

1. **명확한 상속 구조**: WebParser → KinParser로 웹 파싱 공통 기능 공유
2. **파서와 InputSource 분리**: 파싱 로직과 데이터 로드 로직이 명확히 분리됨
3. **JSON 중간 저장**: 파싱 결과를 재사용 가능
4. **범용 파서 + 특수 파서**: 일반적인 경우는 범용 파서, 특수한 경우는 전용 파서
5. **기존 코드 재사용**: kin_collector, kin_processor 그대로 활용
6. **확장 용이**: 새로운 웹 파서는 WebParser를 상속받아 쉽게 추가 가능
