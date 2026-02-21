# 🏗️ 프로젝트 아키텍처

## 📋 개요

이 프로젝트는 **다양한 입력 소스**와 **다양한 컨셉**을 선택하여 60초 숏폼 영상을 자동 생성하는 시스템입니다.

## 🎯 핵심 설계 원칙

### 1. **입력 소스 추상화**
- 다양한 입력 소스(PPT, 웹, 텍스트)를 통일된 인터페이스로 처리
- 새로운 입력 소스 추가가 쉬움

### 2. **컨셉 시스템**
- 컨셉을 JSON 파일로 관리
- 캐릭터, 톤, 비주얼 스타일, 프롬프트 템플릿을 컨셉별로 정의
- 새로운 컨셉 추가가 쉬움

### 3. **모듈화된 파이프라인**
- 파싱 → 에피소드 분할 → 대본 생성 → 자산 생성 → 렌더링
- 각 단계가 독립적으로 작동

## 📂 디렉토리 구조

```
ppt-shortform-generator/
├── assets/
│   ├── concepts/          # 컨셉 정의 파일 (JSON)
│   │   ├── doctor_genie.json
│   │   ├── forensic_csi.json
│   │   ├── discovery_doc.json
│   │   └── future_archivist.json
│   ├── input/             # 입력 파일
│   ├── temp/              # 중간 결과물
│   └── output/            # 최종 영상
├── src/
│   ├── input_sources.py   # 입력 소스 추상화
│   ├── concept.py         # 컨셉 관리
│   ├── slides_parser.py  # PPT 파서
│   ├── episode_analyzer.py
│   ├── shorts_scripter.py
│   ├── asset_creator.py
│   └── renderer.py
├── main_new.py            # 통합 메인 인터페이스
└── main.py                # 기존 PPT 파이프라인
```

## 🔄 파이프라인 흐름

```
[사용자 선택]
    ↓
[입력 소스 선택] → [컨셉 선택]
    ↓
[입력 소스 파싱] → 표준 형식 데이터
    ↓
[에피소드 분할] (PPT의 경우)
    ↓
[대본 생성] (컨셉 프롬프트 사용)
    ↓
[자산 생성] (TTS + 이미지, 컨셉 설정 적용)
    ↓
[영상 렌더링]
    ↓
[최종 MP4 출력]
```

## 📝 입력 소스 타입

### 1. PPTX (`pptx`)
- 의료 강의자료, 학술 발표 자료
- 슬라이드 텍스트, 노트, 이미지 추출

### 2. 웹 크롤링 (`web`)
- 네이버 지식인 등
- 검색어 기반 데이터 수집

### 3. 텍스트 파일 (`text`)
- 논문, 일반 텍스트
- 청크 단위로 분할

## 🎨 컨셉 시스템

### 컨셉 정의 구조

각 컨셉은 JSON 파일로 정의됩니다:

```json
{
  "concept_id": "forensic_csi",
  "name": "고병리학 수사대",
  "description": "...",
  "characters": [...],
  "tone": "...",
  "visual_style": "...",
  "script_template": "...",
  "tts_settings": {...},
  "image_style_prompt": "...",
  "master_images": {...}
}
```

### 현재 지원 컨셉

1. **닥터 지니 시리즈** (`doctor_genie`)
   - 고민녀 + 닥터 지니의 30초 상황극

2. **고병리학 수사대** (`forensic_csi`)
   - 감식반 컨셉, 차갑고 분석적인 톤

3. **인류 생존 다큐** (`discovery_doc`)
   - 내셔널 지오그래픽 스타일

4. **2050년 AI 아키비스트** (`future_archivist`)
   - 사이버펑크 스타일, AI 내레이션

## 🔧 새로운 입력 소스 추가하기

1. `src/input_sources.py`에 새로운 클래스 추가:

```python
class NewInputSource(InputSource):
    def parse(self) -> List[Dict[str, Any]]:
        # 파싱 로직
        pass
    
    def get_source_type(self) -> str:
        return "new_type"
    
    def get_source_name(self) -> str:
        return "source_name"
```

2. `create_input_source()` 함수에 등록

## 🎨 새로운 컨셉 추가하기

1. `assets/concepts/` 폴더에 JSON 파일 생성
2. 컨셉 정보 작성:
   - 캐릭터 정의
   - 톤앤매너
   - 비주얼 스타일
   - 대본 프롬프트 템플릿
   - TTS 설정
   - 이미지 스타일 프롬프트

3. 마스터 이미지 추가 (필요시)

## 📊 데이터 흐름

### 표준 데이터 형식

모든 입력 소스는 다음 형식으로 변환됩니다:

```python
[
    {
        "slide_id": 1,
        "text": "슬라이드 본문",
        "notes": "발표자 노트",
        "images": ["path/to/image.png"]
    }
]
```

### 대본 형식

```python
[
    {
        "seq": 1,
        "duration": 5,
        "narration": "대사 텍스트",
        "visual_prompt": "비주얼 설명",
        "ref_slide_id": 1
    }
]
```

### 자산이 추가된 대본

```python
[
    {
        "seq": 1,
        "duration": 5,
        "narration": "...",
        "visual_prompt": "...",
        "ref_slide_id": 1,
        "audio_path": "path/to/audio.mp3",
        "image_path": "path/to/image.png",
        "actual_duration": 5.2
    }
]
```

## 🚀 사용 방법

### 통합 인터페이스 사용

```bash
python main_new.py
```

1. 입력 소스 선택 (PPT/웹/텍스트)
2. 컨셉 선택
3. 자동 처리

### 기존 파이프라인 사용

```bash
# PPT 파이프라인
python main.py assets/input/medical.pptx

# 네이버 지식인 파이프라인
python main_kin.py
```

## 🔮 향후 확장 가능성

- **더 많은 입력 소스**: YouTube 자막, 블로그, PDF 등
- **더 많은 컨셉**: 뉴스 앵커, 코미디언, 애니메이션 등
- **멀티 컨셉**: 하나의 영상에 여러 컨셉 혼합
- **컨셉 프리셋**: 자주 사용하는 조합 저장
