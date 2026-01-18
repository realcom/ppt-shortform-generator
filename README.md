# 🏥 Medical PPT to Shorts Converter

의료용 PPT 파일을 60초 숏폼 영상으로 자동 변환하는 Python 기반 시스템

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![MoviePy](https://img.shields.io/badge/MoviePy-2.x-green.svg)](https://zulko.github.io/moviepy/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## ✨ 주요 기능

- ✅ **PPT 자동 파싱** - 텍스트, 발표자 노트, 이미지 추출
- ✅ **AI 기반 에피소드 분할** - Gemini 2.5 Pro로 논리적 에피소드 구성
- ✅ **대본 자동 생성** - 의학 전문 용어를 쉬운 표현으로 변환
- ✅ **멀티미디어 자산 생성** - OpenAI TTS + Gemini Nano Banana
- ✅ **영상 자동 렌더링** - Ken Burns Effect, 1080x1920 MP4 출력

## 🚀 빠른 시작

### 1. 환경 설정

```bash
# 가상 환경 생성 및 활성화
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

# 의존성 설치
pip install -r requirements.txt
```

### 2. API 키 설정

`.env` 파일 생성:

```env
GEMINI_API_KEY=your_gemini_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
```

**API 키 발급:**
- [Gemini API](https://aistudio.google.com/)
- [OpenAI API](https://platform.openai.com/)

**설정 검증:**
```bash
python src/config.py
```

### 3. 실행

```bash
# PPTX 파일을 assets/input/ 폴더에 복사
cp your_medical.pptx assets/input/

# 전체 파이프라인 실행
python main.py assets/input/your_medical.pptx
```

## 📂 출력 구조

```
assets/
├── temp/{pptx_name}_{date}/
│   ├── 01_parsing/
│   │   ├── slides_data.json
│   │   └── images/
│   ├── 02_episodes/
│   │   └── episodes_plan.json
│   ├── 03_scripts/
│   │   ├── ep1/script.json
│   │   └── ep2/script.json
│   ├── 04_assets/
│   │   ├── ep1/
│   │   │   ├── audio/
│   │   │   └── images/
│   │   └── ep2/
│   └── summary.json
└── output/{pptx_name}_{date}/
    ├── ep1_final.mp4  ← 최종 영상!
    └── ep2_final.mp4
```

## 🎬 처리 과정

```mermaid
graph LR
    A[PPTX 파일] --> B[Phase 1: 파싱]
    B --> C[Phase 1.5: 에피소드 분할]
    C --> D[Phase 2: 대본 생성]
    D --> E[Phase 3: 자산 생성]
    E --> F[Phase 4: 영상 렌더링]
    F --> G[MP4 출력]
```

### Phase 1: PPT 파싱 (~10초)
- 텍스트, 발표자 노트, 이미지 추출
- `slides_data.json` 생성

### Phase 1.5: 에피소드 분할 (~30초)
- Gemini 2.5 Pro로 논리적 에피소드 구성
- `episodes_plan.json` 생성

### Phase 2: 대본 생성 (~1분/에피소드)
- 60초 숏폼 대본 자동 작성
- Hook-Body-Outro 구조

### Phase 3: 자산 생성 (~2-5분/에피소드)
- OpenAI TTS로 음성 생성
- Gemini Nano Banana로 이미지 생성

### Phase 4: 영상 렌더링 (~1-3분/에피소드)
- Ken Burns Effect 적용
- 1080x1920 MP4 출력

## ⚙️ 설정

자세한 설정 방법은 [`CONFIG.md`](CONFIG.md)를 참고하세요.

**주요 설정 항목:**
- AI 모델 (Gemini, OpenAI)
- 영상 해상도 (기본: 1080x1920)
- TTS 목소리 (기본: nova)
- Ken Burns Effect 활성화

## 📊 예상 비용

**예시: 57장 슬라이드 PPT**
- 에피소드: 6개
- 총 씬: ~30개
- API 호출: Gemini 7회, OpenAI 30회, Nano Banana 30회
- **예상 비용: $2-5**

## 🧪 테스트

```bash
# 전체 테스트
pytest tests/ -v -s

# 빠른 테스트 (API 호출 없음)
pytest tests/test_slides_parser.py -v -s

# 렌더링 테스트
python -m src.renderer
```

## 📚 문서

- [`blueprint.md`](blueprint.md) - 프로젝트 전체 구조
- [`CONFIG.md`](CONFIG.md) - 설정 가이드
- [`tests/README.md`](tests/README.md) - 테스트 가이드

## 🐛 알려진 이슈

1. **Nano Banana 불안정성**
   - 일부 프롬프트에서 `NO_IMAGE` 응답
   - 해결: 프롬프트 개선 또는 재시도

2. **렌더링 시간**
   - 에피소드당 1-3분 소요
   - 해결: 병렬 처리 (향후 구현)

## 🔮 향후 계획

- [ ] 자막 자동 생성 및 오버레이
- [ ] BGM 삽입 기능
- [ ] 웹 인터페이스 (Streamlit)
- [ ] 배치 처리 지원
- [ ] 렌더링 속도 최적화

## 📄 라이선스

MIT License

## 👥 기여

이슈 및 PR 환영합니다!

---

**Version:** 2.0  
**Last Updated:** 2026-01-19  
**Status:** ✅ Production Ready
