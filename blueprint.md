# 🏥 Medical Content to Shorts Converter - Project Blueprint

## 📋 프로젝트 개요

**목표:** 의료용 콘텐츠를 분석하여, 일반 대중이 이해하기 쉬운 60초 숏폼 영상 대본 및 자산(오디오/이미지)으로 자동 변환하는 Python 기반 시스템

**지원 소스:**
- 🎓 **PPT 파일** (.pptx): 의료 강의자료, 학술 발표 자료
- 🔍 **네이버 지식인**: 실제 환자 질문/답변 데이터

**핵심 가치:**
- ✅ 정확한 의료 정보 파싱
- ✅ AI 기반 자동 에피소드 분할
- ✅ Hallucination 없는 대본 생성
- ✅ 완전 자동화된 멀티미디어 자산 생성
- ✅ 자동화된 영상 렌더링 (MP4 출력)

## 🛠️ Tech Stack

### Core Technologies
- **Language:** Python 3.10+
- **PPT Parsing:** `python-pptx`
- **Web Scraping:** `requests`, `beautifulsoup4`
- **AI/LLM:** `google-generativeai` (Gemini 2.5 Pro), `google-genai` (Nano Banana)
- **TTS:** `openai` (OpenAI TTS API)
- **Image Processing:** `Pillow` (PIL)
- **Video Rendering:** `moviepy`

### Development Tools
- **Testing:** `pytest`
- **Environment:** `python-dotenv`
- **Virtual Environment:** `venv`

## 🏗️ System Architecture

### 📊 Pipeline A: PPT 기반 파이프라인 (main.py)

```mermaid
graph TD
    Input[PPTX File] --> Parser[slides_parser.py]
    Parser -->|Raw Slide Data| Analyzer[episode_analyzer.py]
    
    Analyzer -->|Gemini 2.5 Pro| Episodes[Episode Plan]
    Episodes --> Loop{For Each Episode}
    
    Loop --> Scripter[shorts_scripter.py]
    Scripter -->|Gemini 2.5 Pro| Script[Script JSON]
    
    Script --> Generator[asset_creator.py]
    Generator -->|OpenAI TTS| Audio[MP3 Files]
    Generator -->|Nano Banana| Images[PNG Files]
    
    Audio --> Renderer[renderer.py]
    Images --> Renderer
    Script --> Renderer
    Renderer --> Output[Final MP4 Video]
```

### 🔍 Pipeline B: 네이버 지식인 파이프라인 (main_kin.py)

```mermaid
graph TD
    Query[Search Query] --> Collector[kin_collector.py]
    Collector -->|Naver API| KinData[Questions/Answers]
    Collector -->|Web Scraping| KinData
    
    KinData --> Processor[kin_processor.py]
    Processor -->|Gemini 2.5 Pro| Script[Script JSON]
    
    Script --> Generator[asset_creator.py]
    Generator -->|OpenAI TTS| Audio[MP3 Files]
    Generator -->|Nano Banana| Images[PNG Files]
    
    Audio --> Renderer[renderer.py]
    Images --> Renderer
    Script --> Renderer
    Renderer --> Output[Final MP4 Video]
```

### Phase Summary

**Pipeline A (PPT):**
| Phase | Module | Status | API Usage |
|-------|--------|--------|-----------|
| 1 | slides_parser.py | ✅ 완료 | 없음 |
| 1.5 | episode_analyzer.py | ✅ 완료 | Gemini 2.5 Pro |
| 2 | shorts_scripter.py | ✅ 완료 | Gemini 2.5 Pro |
| 3 | asset_creator.py | ✅ 완료 | OpenAI TTS + Nano Banana |
| 4 | renderer.py | ✅ 완료 | 없음 (MoviePy) |

**Pipeline B (네이버 지식인):**
| Phase | Module | Status | API Usage |
|-------|--------|--------|-----------|
| 1-B | kin_collector.py | ✅ 완료 | Naver Search API + BeautifulSoup |
| 2-B | kin_processor.py | ✅ 완료 | Gemini 2.5 Pro |
| 3 | asset_creator.py | ✅ 완료 | OpenAI TTS + Nano Banana |
| 4 | renderer.py | ✅ 완료 | 없음 (MoviePy) |

## 📂 Directory Structure

```
medical-shorts/
├── assets/
│   ├── input/                          # 업로드된 PPTX 파일
│   │   └── our_body.pptx
│   ├── temp/                           # 중간 생성물
│   │   ├── {pptx_name}_{YYYYMMDD}/    # Pipeline A (PPT)
│   │   │   ├── 01_parsing/
│   │   │   ├── 02_episodes/
│   │   │   ├── 03_scripts/
│   │   │   ├── 04_assets/
│   │   │   └── summary.json
│   │   └── kin_{query}_{YYYYMMDD}/    # Pipeline B (네이버 지식인)
│   │       ├── 01_collection/          # 수집된 질문/답변
│   │       ├── 02_scripts/             # 생성된 대본
│   │       ├── 03_assets/              # 오디오/이미지
│   │       └── summary.json
│   └── output/                         # 최종 렌더링된 MP4
│       ├── {pptx_name}_{YYYYMMDD}/
│       │   ├── ep1_final.mp4
│       │   └── ep2_final.mp4
│       └── kin_{query}_{YYYYMMDD}/
│           └── final.mp4
├── src/
│   ├── __init__.py
│   ├── config.py                       # ✅ 중앙 설정 관리
│   ├── slides_parser.py                # ✅ Phase 1 (PPT)
│   ├── episode_analyzer.py             # ✅ Phase 1.5 (PPT)
│   ├── shorts_scripter.py              # ✅ Phase 2 (PPT)
│   ├── kin_collector.py                # ✅ Phase 1-B (지식인)
│   ├── kin_processor.py                # ✅ Phase 2-B (지식인)
│   ├── asset_creator.py                # ✅ Phase 3 (공통)
│   └── renderer.py                     # ✅ Phase 4 (공통)
├── tests/
│   ├── __init__.py
│   ├── test_slides_parser.py
│   ├── test_episode_analyzer.py
│   ├── test_integration.py
│   └── README.md
├── main.py                             # ✅ Pipeline A (PPT)
├── main_kin.py                         # ✅ Pipeline B (지식인)
├── requirements.txt                    # ✅ 의존성
├── .env                                # ✅ API Keys + 설정값
├── .gitignore
├── blueprint.md                        # 📌 This File
└── CONFIG.md                           # ✅ 설정 가이드
```

## 🔧 Module Responsibilities

---

## 📦 Pipeline A: PPT 기반 파이프라인

### ✅ Phase 1: `slides_parser.py`

**역할:** PPTX 파일을 구조화된 데이터로 변환

**핵심 함수:**
- `extract_text_and_notes(pptx_path)` - 텍스트 및 발표자 노트 추출
- `extract_images(pptx_path, output_dir)` - 이미지 추출 및 저장
- `parse_pptx(pptx_path, extract_imgs, images_output_dir)` - 전체 파싱

**출력 형식:**
```json
[
  {
    "slide_id": 1,
    "text": "심근경색의 정의...",
    "notes": "발표자 메모: 환자들에게 설명할 땐...",
    "images": ["01_parsing/images/img_1_0.png"]
  }
]
```

**특징:**
- 슬라이드 순서대로 ID 부여 (1부터 시작)
- 발표자 노트 필수 추출 (의료 전문 정보)
- 이미지는 `img_{slide_id}_{image_num}.{ext}` 형식으로 저장

---

### ✅ Phase 1.5: `episode_analyzer.py`

**역할:** 전체 슬라이드를 논리적으로 완결된 에피소드 단위로 분할 (Gemini 2.5 Pro 기반)

**핵심 함수:**
- `segment_episodes(raw_data, api_key, model_name)` - 에피소드 분할
- `validate_episodes(episodes, raw_data)` - 에피소드 유효성 검증
- `build_segmentation_prompt(raw_data)` - Gemini 프롬프트 생성

**AI 분석 기준:**
1. 발표자 노트의 흐름을 보고 주제 전환 지점 포착
2. 논리적 완결성 (서론-본론-결론)
3. 짧은 구간(1-2장)은 인접 에피소드에 통합
4. 60초 숏폼 제작 가능 분량 (최소 5장 이상)

**출력 형식:**
```json
[
  {
    "episode_seq": 1,
    "title": "시리즈 1탄: 해부학, 그 놀라운 역사",
    "target_audience": "일반 대중",
    "start_slide_id": 1,
    "end_slide_id": 30,
    "reasoning": "1~30번까지는 인체 구조의 역사와 기초를 다루고 있으며..."
  }
]
```

**API 사용:**
- Model: `gemini-2.5-pro`
- Temperature: 0.3 (일관성 중시)
- Max Tokens: 8192

---

### ✅ Phase 2: `shorts_scripter.py`

**역할:** 에피소드별 슬라이드 데이터를 60초 숏폼 대본으로 변환 (Gemini 2.5 Pro 기반)

**핵심 함수:**
- `generate_script(raw_data, api_key, model_name, max_slides, auto_segment)` - 대본 생성
- `segment_topics(raw_data)` - 주제 세그먼트 분석
- `validate_script(script_data)` - 대본 유효성 검증

**시스템 프롬프트 (핵심):**
- **페르소나:** "100만 구독자 의학 전문 쇼츠 PD"
- **구조:** Hook(0-5초) → Body(5-45초) → Outro(45-60초)
- **톤앤매너:** 친한 의사 형/누나 (~해요, ~거든요 체)
- **Safety:** No Hallucination (원본 데이터만 사용)

**출력 형식:**
```json
[
  {
    "seq": 1,
    "duration": 5,
    "narration": "혹시 지금 가슴이 뻐근하신가요? 그냥 넘기면 큰일 납니다.",
    "visual_prompt": "가슴을 움켜쥐고 고통스러워하는 중년 남성, 경고 아이콘, 빨간 배경",
    "ref_slide_id": 1
  }
]
```

**특징:**
- 전문 용어를 초등학생도 이해할 수 있는 비유로 대체 (예: '혈전' → '피떡')
- 실생활 적용 팁 제공
- 시리즈물 기획 가능

---

### ✅ Phase 3: `asset_creator.py`

**역할:** 대본을 바탕으로 실제 멀티미디어 자산(오디오 + 이미지) 생성

**핵심 함수:**
- `generate_assets(script_data, parsed_data, output_dir, use_ai_image, tts_voice)` - 자산 생성
- `generate_tts(client, text, output_path, voice)` - OpenAI TTS
- `generate_nanobanana_image(gemini_client, prompt, output_path, reference_image_path)` - Nano Banana
- `create_shorts_image_from_ppt(ppt_image_path, output_path)` - PPT 이미지 처리

**오디오 생성 (OpenAI TTS):**
- Model: `tts-1`
- Voice: `nova` (기본값)
- Format: MP3
- 출력: `04_assets/ep{N}/audio/scene_{seq}.mp3`

**이미지 생성 (Gemini Nano Banana):**
- Model: `gemini-2.5-flash-image`
- Aspect Ratio: `9:16` (숏폼 세로 형식)
- Resolution: 1080x1920
- 출력: `04_assets/ep{N}/images/scene_{seq}.png`

**이미지 생성 로직:**
```
IF PPT 이미지 존재 AND visual_prompt 존재:
    → Nano Banana 스타일 변환/아웃페인팅 (PPT 이미지 참조)
ELSE IF visual_prompt만 존재:
    → Nano Banana 텍스트→이미지 생성
ELSE IF PPT 이미지만 존재:
    → PPT 이미지 블러 배경 처리 (1080x1920)
ELSE:
    → 에러 (자산 생성 실패)
```

**중요 특징:**
- 실패 시 즉시 중단 (Fail Fast)
- 에러 로그 자동 저장
- 프롬프트에 "NO TEXT" 지시 (이미지에 텍스트 제거)

---

### ✅ Phase 4: `renderer.py`

**역할:** 자산들을 타임라인에 배치하여 최종 MP4 영상 출력

**핵심 함수:**
- `create_ken_burns_effect(image_path, duration, size)` - Ken Burns Effect 적용
- `create_simple_clip(image_path, duration, size)` - 단순 이미지 클립
- `create_video_clip(scene_data, target_width, target_height, enable_ken_burns)` - 씬 클립 생성
- `render_episode(assets_data, output_path, ...)` - 최종 영상 렌더링

**구현된 기능:**
- [x] Scene별 오디오 + 이미지 동기화
- [x] Ken Burns Effect (서서히 줌인, 1.0x → 1.05x)
- [x] MP4 출력 (1080x1920, 30fps)
- [x] 자동 크롭 및 리사이즈
- [ ] 자막(Subtitle) 오버레이 (TODO)
- [ ] 배경음악(BGM) 삽입 (TODO)

**출력 형식:**
```
assets/output/{pptx_name}_{date}/
├── ep1_final.mp4
├── ep2_final.mp4
└── ...
```

**기술 스택:**
- `moviepy` 2.x - Python 기반 비디오 편집
- `Pillow` - 이미지 처리 및 크롭
- `numpy` - 프레임 데이터 처리
- `ffmpeg` - 비디오 인코딩 (MoviePy 내부 사용)

**특징:**
- Ken Burns Effect로 정적 이미지에 생동감 부여
- 자동 비율 조정 및 중앙 크롭
- 씬별 독립 처리로 에러 격리
- 상세한 진행 상황 로깅

---

## 📦 Pipeline B: 네이버 지식인 파이프라인

### ✅ Phase 1-B: `kin_collector.py`

**역할:** 네이버 지식인 검색 API + 웹 크롤링으로 질문/답변 데이터 수집

**핵심 클래스/함수:**
- `KinCollector` - 수집기 클래스
  - `search_kin(query, display, start)` - 네이버 검색 API 호출
  - `fetch_kin_content(url)` - 웹 페이지에서 본문/답변 크롤링
  - `collect(query, max_items)` - 전체 수집 프로세스
- `collect_kin_data(query, max_results, output_path)` - 편의 함수

**API 사용:**
- **Naver Search API** (`/v1/search/kin.json`)
  - Client ID/Secret 필요 (.env에서 로드)
  - 한 번에 최대 100개, 전체 최대 1000개
  - 정렬: `sim`(정확도), `date`(날짜), `point`(평점)
- **웹 크롤링** (`requests` + `BeautifulSoup`)
  - 질문 본문: `.c-heading__content`
  - 채택 답변: `._endContents` or `.answer-content__list-item`

**출력 형식:**
```json
[
  {
    "title": "무릎 통증, 어떻게 치료하나요?",
    "question": "무릎이 아파서 병원을 가려고 하는데...",
    "answer": "무릎 통증의 원인은 여러 가지가 있습니다...",
    "link": "https://kin.naver.com/qna/detail.naver?d1id=..."
  }
]
```

**특징:**
- API 호출 제한 대응 (딜레이 0.5초)
- 중복 제거 (URL 기준)
- 유효성 검증 (질문+답변 모두 있는 것만)
- 서버 부하 방지 (User-Agent 헤더 포함)

**설정 (.env):**
```bash
NAVER_CLIENT_ID=your_client_id
NAVER_CLIENT_SECRET=your_client_secret
KIN_MAX_RESULTS=1000
KIN_REQUEST_DELAY=0.5
KIN_SORT_MODE=sim
```

---

### ✅ Phase 2-B: `kin_processor.py`

**역할:** 수집된 네이버 지식인 데이터를 60초 숏폼 대본으로 변환 (Gemini 2.5 Pro 기반)

**핵심 함수:**
- `generate_kin_script(kin_items, episode_title, ...)` - 대본 생성
- `process_kin_to_script(kin_data_path, episode_title, ...)` - 파일 기반 처리

**시스템 프롬프트 (핵심):**
- **페르소나:** "의료 전문 숏폼 콘텐츠 PD"
- **구조:** 
  - Hook (첫 3초): 시청자 호기심 유발
  - Core (중간 50초): 지식인 답변 기반 3-5가지 핵심 정보
  - CTA (마지막 7초): 행동 유도
- **입력:** 상위 10개 질문/답변 (요약본)
- **출력:** 5개 씬, 총 60초 분량

**PPT 파이프라인과의 차이점:**
| 항목 | PPT 파이프라인 | 지식인 파이프라인 |
|------|---------------|-----------------|
| 소스 | PPT 슬라이드 + 발표자 노트 | 네이버 지식인 질문/답변 |
| 에피소드 분할 | ✅ (episode_analyzer) | ❌ (단일 에피소드) |
| 참조 이미지 | PPT에서 추출된 이미지 | 없음 (AI 생성만) |
| 대본 스타일 | 학술적 → 대중적 | 실제 질문 기반, 현장감 |

**출력 형식:**
```json
{
  "episode_title": "무릎 통증, 이것만은 피하세요!",
  "total_duration": 60,
  "scenes": [
    {
      "scene_id": 1,
      "narration": "무릎이 아플 때 절대 하면 안 되는 것?",
      "visual_prompt": "무릎을 잡고 아파하는 중년 여성, 의료 일러스트",
      "duration": 8
    },
    ...
  ]
}
```

**API 사용:**
- Model: `gemini-2.5-pro`
- Temperature: 0.3
- Max Tokens: 8192
- Safety: `BLOCK_MEDIUM_AND_ABOVE` (의료 정보)

**특징:**
- 실제 환자 질문 기반 → 현장감 UP
- Hallucination 방지 (지식인 답변 내용만 사용)
- 의학적 정확성 검증
- JSON 응답 파싱 (코드 블록 제거)

---

## 🔄 Main Pipelines

### `main.py` - PPT 기반 파이프라인

**실행 흐름:**
```python
1. PPTX 파일 입력
   ↓
2. 프로젝트 폴더 생성 ({pptx_name}_{date})
   ↓
3. Phase 1: PPT 파싱 → slides_data.json
   ↓
4. Phase 1.5: 에피소드 분할 → episodes_plan.json
   ↓
5. For Each Episode:
   ├─ Phase 2: 대본 생성 → ep{N}/script.json
   ├─ Phase 3: 자산 생성 → ep{N}/audio/, images/, assets.json
   └─ Phase 4: 영상 렌더링 → ep{N}_final.mp4
   ↓
6. 전체 결과 요약 → summary.json
```

### `main_kin.py` - 네이버 지식인 파이프라인

**실행 흐름:**
```python
1. 검색어 입력 (예: "무릎 통증")
   ↓
2. 프로젝트 폴더 생성 (kin_{query}_{date})
   ↓
3. Phase 1-B: 네이버 지식인 수집 → kin_raw.json
   ↓
4. Phase 2-B: 대본 생성 → script.json
   ↓
5. Phase 3: 자산 생성 → audio/, images/, assets.json
   ↓
6. Phase 4: 영상 렌더링 → final.mp4
   ↓
7. 결과 요약 → summary.json
```

**주요 차이점:**
- 에피소드 분할 없음 (단일 에피소드)
- PPT 이미지 없음 (AI 이미지 생성만)
- 대화형 입력 (검색어, 제목)

---

## 🔄 Main Pipeline: `main.py`

**역할:** 전체 워크플로우 오케스트레이션

**실행 흐름:**
```python
1. PPTX 파일 입력
   ↓
2. 프로젝트 폴더 생성 ({pptx_name}_{date})
   ↓
3. Phase 1: PPT 파싱 → slides_data.json
   ↓
4. Phase 1.5: 에피소드 분할 → episodes_plan.json
   ↓
5. For Each Episode:
   ├─ Phase 2: 대본 생성 → ep{N}/script.json
   ├─ Phase 3: 자산 생성 → ep{N}/audio/, images/, assets.json
   └─ (TODO) Phase 4: 영상 렌더링 → ep{N}_final.mp4
   ↓
6. 전체 결과 요약 → summary.json
```

**주요 함수:**
- `create_project_structure(pptx_name, base_dir)` - 폴더 구조 생성
- `process_episode(episode, raw_data, folders)` - 단일 에피소드 처리
- `get_pptx_path()` - 입력 파일 경로 처리

**에러 처리:**
- 각 에피소드는 독립적으로 처리 (에러 격리)
- 실패한 에피소드는 `summary.json`에 기록
- 중간 결과물은 모두 보존

---

## 🧪 Testing

### Test Structure

| 테스트 파일 | 대상 | API 호출 | 예상 시간 |
|-----------|------|---------|----------|
| test_slides_parser.py | slides_parser.py | 없음 | ~3초 |
| test_episode_analyzer.py | episode_analyzer.py | Gemini | ~5분 |
| test_integration.py | 전체 파이프라인 | Gemini + OpenAI | ~5분 |

### 테스트 커버리지
- ✅ PPT 파싱: 6개 테스트 (모두 통과)
- ✅ 에피소드 분할: 8개 테스트
- ✅ 통합 테스트: 5개 테스트

**실행:**
```bash
# 전체 테스트
pytest tests/ -v -s

# 빠른 테스트만 (API 호출 없음)
pytest tests/test_slides_parser.py -v -s
```

---

## ⚙️ Configuration System

### 중앙 설정 관리 (`src/config.py`)

모든 설정값은 `.env` 파일에서 관리되며, `src/config.py`를 통해 애플리케이션 전체에서 일관되게 사용됩니다.

**주요 설정 항목:**
- **AI 모델:** `MODEL_TEXT`, `MODEL_IMAGE`, `MODEL_TTS`
- **해상도:** `VIDEO_WIDTH`, `VIDEO_HEIGHT`
- **임계값:** `MIN_SLIDES_PER_EPISODE`, `MAX_DURATION_SECONDS`
- **Gemini 파라미터:** `GEMINI_TEMPERATURE`, `GEMINI_MAX_OUTPUT_TOKENS`
- **TTS 설정:** `TTS_VOICE`, `TTS_SPEED`

**사용 예시:**
```python
from src.config import config

# 설정값 사용
model = config.MODEL_TEXT
width = config.VIDEO_WIDTH

# 설정 검증
if not config.validate():
    print("설정 오류!")
    exit(1)

# 설정 출력 (디버깅)
config.print_config()
```

**설정 검증:**
```bash
python src/config.py
```

**자세한 내용:** [`CONFIG.md`](CONFIG.md) 참고

---

## 🔑 API Keys & Environment

### Required API Keys
```env
# .env 파일
GEMINI_API_KEY=your_gemini_api_key_here
OPENAI_API_KEY=your_openai_api_key_here

# 추가 설정 (선택적 - 기본값 있음)
MODEL_TEXT=gemini-2.5-pro
MODEL_IMAGE=gemini-2.5-flash-image
MODEL_TTS=tts-1
VIDEO_WIDTH=1080
VIDEO_HEIGHT=1920
# ... (CONFIG.md 참고)
```

### API Usage Summary

| API | 용도 | 호출 빈도 | 비용 |
|-----|------|----------|------|
| Gemini 2.5 Pro | 에피소드 분할 | 1회/PPTX | 중간 |
| Gemini 2.5 Pro | 대본 생성 | 1회/에피소드 | 중간 |
| OpenAI TTS | 음성 생성 | 1회/씬 | 낮음 |
| Nano Banana | 이미지 생성 | 1회/씬 | 낮음 |

**예상 비용 (our_body.pptx 기준):**
- 슬라이드: 57개
- 에피소드: 6개
- 총 씬: ~30개
- API 호출: Gemini 7회, OpenAI 30회, Nano Banana 30회
- 예상 비용: ~$2-5

---

## 📊 Output Examples

### 1. Parsed Data (`01_parsing/slides_data.json`)
```json
[
  {
    "slide_id": 1,
    "text": "1주 1강\n우리 몸의 구조",
    "notes": "해부학의 기초를 설명합니다...",
    "images": ["01_parsing/images/img_1_0.png"]
  }
]
```

### 2. Episodes Plan (`02_episodes/episodes_plan.json`)
```json
[
  {
    "episode_seq": 1,
    "title": "1편: 인체 탐험의 시작, 해부학의 놀라운 역사",
    "target_audience": "의학 상식과 역사에 관심 있는 일반 대중",
    "start_slide_id": 3,
    "end_slide_id": 13,
    "reasoning": "3~9번 슬라이드에서 유명인을 통해 흥미를 유발하고..."
  }
]
```

### 3. Script (`03_scripts/ep1/script.json`)
```json
[
  {
    "seq": 1,
    "duration": 5,
    "narration": "여러분, 우리 몸속을 들여다본 최초의 사람이 누군지 아세요?",
    "visual_prompt": "고대 해부학 그림, 다빈치의 인체 스케치, 신비로운 분위기",
    "ref_slide_id": 10
  }
]
```

### 4. Assets (`04_assets/ep1/assets.json`)
```json
[
  {
    "seq": 1,
    "duration": 5,
    "narration": "여러분, 우리 몸속을 들여다본...",
    "visual_prompt": "고대 해부학 그림...",
    "ref_slide_id": 10,
    "audio_path": "04_assets/ep1/audio/scene_1.mp3",
    "image_path": "04_assets/ep1/images/scene_1.png"
  }
]
```

---

## 🚀 Getting Started

### 1. 환경 설정
```bash
# 가상 환경 생성
python -m venv venv

# 가상 환경 활성화
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

# 의존성 설치
pip install -r requirements.txt
```

### 2. API 키 및 설정
`.env` 파일 생성 (프로젝트 루트):
```env
# 필수 API 키
GEMINI_API_KEY=your_gemini_key_here
OPENAI_API_KEY=your_openai_key_here

# 선택적 설정 (기본값이 있으므로 생략 가능)
MODEL_TEXT=gemini-2.5-pro
VIDEO_WIDTH=1080
VIDEO_HEIGHT=1920
# ...
```

**📖 상세 설정 가이드:** [`CONFIG.md`](CONFIG.md)

**설정 검증:**
```bash
python src/config.py
```

### 3. PPTX 파일 준비
```bash
# assets/input/ 폴더에 PPTX 파일 복사
cp your_medical.pptx assets/input/
```

### 4. 실행
```bash
# 전체 파이프라인
python main.py assets/input/your_medical.pptx

# 또는 대화형 모드
python main.py
```

---

## 📈 Development Phases

### ✅ Phase 1: Core Implementation (완료)
- [x] PPT 파싱 (`slides_parser.py`)
- [x] 에피소드 분할 (`episode_analyzer.py`)
- [x] 대본 생성 (`shorts_scripter.py`)
- [x] 자산 생성 (`asset_creator.py`)
- [x] 메인 파이프라인 (`main.py`)

### ✅ Phase 2: Testing & Quality (완료)
- [x] 유닛 테스트 작성
- [x] 통합 테스트 작성
- [x] 에러 처리 강화
- [x] 로깅 시스템 개선

### ✅ Phase 3: Structure & Docs (완료)
- [x] 폴더 구조 리팩토링 (날짜 기반)
- [x] 파일명 개선 (역할 명확화)
- [x] 테스트 문서 작성
- [x] Blueprint 업데이트

### ✅ Phase 4: Video Rendering (완료)
- [x] `renderer.py` 구현
- [x] Scene별 타임라인 생성
- [x] Ken Burns Effect 적용
- [x] MP4 출력 (1080x1920, 30fps)
- [x] 렌더링 테스트 검증
- [ ] 자막 오버레이 (향후 개선)
- [ ] BGM 삽입 (향후 개선)

### 🔲 Phase 6: Advanced Features (미래)
- [ ] Gemini API 비용 최적화
- [ ] 병렬 처리 (멀티스레딩)
- [ ] 캐싱 시스템
- [ ] 웹 인터페이스
- [ ] 배치 처리 지원

---

## 🐛 Known Issues & Limitations

### 현재 알려진 이슈:
1. **Nano Banana 불안정성**
   - 일부 프롬프트에서 `NO_IMAGE` 응답 반환
   - 해결: 프롬프트 개선 또는 fallback 로직 추가

2. **슬라이드 54 이미지 추출 실패**
   - `our_body.pptx`의 특정 이미지 포맷 문제
   - 해결: 이미지 포맷 검증 로직 추가

3. **대본 생성 시 후반부 편향**
   - Gemini가 가끔 슬라이드 후반부만 참조
   - 해결: `episode_analyzer`로 선행 분할 (이미 해결됨)

### 제한사항:
- **PPT 형식:** .pptx만 지원 (.ppt 미지원)
- **언어:** 한국어 의료 콘텐츠에 최적화
- **영상 출력:** 아직 미구현 (Phase 4)
- **실시간 처리:** 1개 에피소드당 3-5분 소요

---

## 📚 References

### 주요 라이브러리 문서:
- [python-pptx](https://python-pptx.readthedocs.io/)
- [Google Generative AI](https://ai.google.dev/docs)
- [OpenAI API](https://platform.openai.com/docs/)
- [Pillow (PIL)](https://pillow.readthedocs.io/)
- [pytest](https://docs.pytest.org/)

### 관련 기술:
- [Gemini 2.5 Pro Model Card](https://ai.google.dev/models/gemini)
- [OpenAI TTS Guide](https://platform.openai.com/docs/guides/text-to-speech)
- [MoviePy Documentation](https://zulko.github.io/moviepy/) (TODO 참고용)

---

## 👥 Contributors

- **AI Assistant** - Core Implementation
- **User (Jin)** - Product Direction & Testing

---

## 📄 License

This project is intended for medical education purposes.

---

## 🎯 Next Steps

1. **Immediate (개선):**
   - [ ] 자막 자동 생성 및 오버레이
   - [ ] BGM 삽입 기능
   - [ ] 렌더링 속도 최적화

2. **Short Term:**
   - [ ] 웹 인터페이스 (Streamlit/Gradio)
   - [ ] 배치 처리 지원
   - [ ] 렌더링 프리셋 관리

3. **Long Term:**
   - [ ] 클라우드 배포
   - [ ] 다국어 지원
   - [ ] 실시간 미리보기

---

**Last Updated:** 2026-01-19  
**Version:** 2.0 (All Core Features Complete)  
**Status:** ✅ Production Ready (Phase 1-4 완료) | 🔲 Advanced Features (자막, BGM 등)
