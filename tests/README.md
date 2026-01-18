# 🧪 Unit Tests

`our_body.pptx`를 사용한 유닛 테스트 및 통합 테스트

## 📋 테스트 구성

### 1. `test_slides_parser.py`
**슬라이드 파서 테스트**
- 텍스트 및 노트 추출
- 이미지 추출
- 전체 파싱 (이미지 포함/제외)
- 슬라이드 ID 순차성
- JSON 직렬화

### 2. `test_episode_analyzer.py`
**에피소드 분석기 테스트 (Gemini API 호출)**
- 기본 에피소드 분할
- 에피소드 유효성 검증
- 시퀀스 번호, 슬라이드 범위, 제목, 타겟 오디언스, 근거
- JSON 직렬화

### 3. `test_integration.py`
**전체 파이프라인 통합 테스트 (Gemini + OpenAI API 호출)**
- Phase 1: PPT 파싱
- Phase 2: 에피소드 분할
- Phase 3: 대본 생성 (첫 번째 에피소드만)
- Phase 4: 자산 생성 (첫 번째 씬만)
- 전체 파이프라인 요약

## 🚀 실행 방법

### 1. 의존성 설치
```bash
pip install pytest
# 또는 전체 requirements 재설치
pip install -r requirements.txt
```

### 2. 환경 변수 설정
`.env` 파일에 API 키 설정:
```
GEMINI_API_KEY=your_gemini_api_key
OPENAI_API_KEY=your_openai_api_key
```

### 3. 테스트 파일 준비
`assets/input/our_body.pptx` 파일이 있는지 확인

### 4. 테스트 실행

#### 전체 테스트 실행
```bash
pytest tests/ -v -s
```

#### 개별 테스트 실행
```bash
# 슬라이드 파서만 (API 호출 없음, 빠름)
pytest tests/test_slides_parser.py -v -s

# 에피소드 분석기 (Gemini API 호출, 느림)
pytest tests/test_episode_analyzer.py -v -s

# 통합 테스트 (Gemini + OpenAI API 호출, 매우 느림)
pytest tests/test_integration.py -v -s
```

#### 특정 테스트만 실행
```bash
# 슬라이드 파싱 중 전체 파싱만
pytest tests/test_slides_parser.py::TestSlidesParser::test_parse_pptx_with_images -v -s

# 에피소드 분할 중 기본 테스트만
pytest tests/test_episode_analyzer.py::TestEpisodeAnalyzer::test_segment_episodes_basic -v -s
```

## ⚠️ 주의사항

### API 비용
- `test_episode_analyzer.py`: Gemini API 호출 (각 테스트마다 1회씩, 총 7회)
- `test_integration.py`: Gemini API (2회) + OpenAI TTS (1회) + Nano Banana (1회)
- **통합 테스트는 API 비용이 발생하므로 주의!**

### 실행 시간
- `test_slides_parser.py`: ~10초 (API 호출 없음)
- `test_episode_analyzer.py`: ~5~7분 (Gemini 호출 7회)
- `test_integration.py`: ~3~5분 (Gemini 2회 + OpenAI 1회)

### 테스트 격리
- 각 테스트는 `assets/temp/test_*` 폴더에 결과를 저장
- 메인 파이프라인 결과와 분리됨

### Nano Banana 불안정성
- `test_integration.py`의 자산 생성 테스트는 Nano Banana 실패 시 스킵됨
- 이는 정상적인 동작입니다 (Nano Banana가 NO_IMAGE 응답을 반환할 수 있음)

## 📊 예상 결과

### test_slides_parser.py
```
✅ 6개 테스트 모두 통과
📊 our_body.pptx: 57개 슬라이드, 70개 이미지
```

### test_episode_analyzer.py
```
✅ 8개 테스트 모두 통과 (단, Gemini API 필요)
📊 5~7개 에피소드 생성 예상
```

### test_integration.py
```
✅ 4~5개 테스트 통과 (자산 생성은 스킵 가능)
📊 전체 파이프라인 검증 완료
```

## 🐛 문제 해결

### ModuleNotFoundError
```bash
# 프로젝트 루트에서 실행하세요
cd C:\Projects\ppt_shortform_generator
pytest tests/ -v -s
```

### API 키 에러
```bash
# .env 파일 확인
cat .env

# 또는 환경 변수로 직접 설정
export GEMINI_API_KEY=...
export OPENAI_API_KEY=...
```

### 파일 없음 에러
```bash
# our_body.pptx 파일 확인
ls assets/input/our_body.pptx
```

## 📝 테스트 결과 파일

테스트 실행 후 생성되는 파일:
```
assets/temp/
├── test_parsing/              # test_slides_parser 결과
│   └── images/
├── test_integration/          # test_integration 결과
│   └── test_YYYYMMDD/
│       ├── 01_parsing/
│       ├── 02_episodes/
│       ├── 03_scripts/
│       └── 04_assets/
```

## 🔄 지속적 통합 (CI)

GitHub Actions 등에서 자동 테스트를 실행하려면:
- API 키를 Secrets에 등록
- API 호출 테스트는 선택적으로 실행 (비용 주의)
- `test_slides_parser.py`만 CI에서 실행 권장
