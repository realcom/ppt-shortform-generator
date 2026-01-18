# ⚙️ 설정 가이드 (Configuration Guide)

## 📝 개요

이 프로젝트는 **중앙 설정 관리 시스템**을 사용합니다:
- `.env` 파일: 환경 변수 (API 키, 설정값)
- `src/config.py`: 설정 로더 및 검증기

## 🔧 초기 설정

### 1. `.env` 파일 생성

프로젝트 루트에 `.env` 파일을 생성하고 다음 내용을 추가하세요:

```env
# ========================================
# API Keys (필수)
# ========================================
GEMINI_API_KEY=your_gemini_api_key_here
OPENAI_API_KEY=your_openai_api_key_here

# ========================================
# AI 모델 설정 (버전 변경 시 여기서만 수정)
# ========================================
MODEL_TEXT=gemini-2.5-pro
MODEL_IMAGE=gemini-2.5-flash-image
MODEL_TTS=tts-1

# ========================================
# 영상 해상도 설정 (숏폼 세로 영상)
# ========================================
VIDEO_WIDTH=1080
VIDEO_HEIGHT=1920

# ========================================
# 처리 임계값
# ========================================
MIN_SLIDES_PER_EPISODE=5
MAX_DURATION_SECONDS=60

# ========================================
# Gemini 생성 파라미터
# ========================================
GEMINI_TEMPERATURE=0.3
GEMINI_MAX_OUTPUT_TOKENS=8192

# ========================================
# TTS 설정
# ========================================
TTS_VOICE=nova
TTS_SPEED=1.0

# ========================================
# 이미지 생성 설정
# ========================================
IMAGE_ASPECT_RATIO=9:16
USE_AI_IMAGE=true

# ========================================
# 디렉토리 설정
# ========================================
ASSETS_INPUT_DIR=assets/input
ASSETS_TEMP_DIR=assets/temp
ASSETS_OUTPUT_DIR=assets/output

# ========================================
# 디버그 모드
# ========================================
DEBUG=false
```

### 2. API 키 발급

#### Gemini API Key
1. [Google AI Studio](https://aistudio.google.com/) 방문
2. "Get API key" 클릭
3. API 키 복사
4. `.env` 파일의 `GEMINI_API_KEY`에 붙여넣기

#### OpenAI API Key
1. [OpenAI Platform](https://platform.openai.com/) 방문
2. API Keys 메뉴로 이동
3. "Create new secret key" 클릭
4. API 키 복사
5. `.env` 파일의 `OPENAI_API_KEY`에 붙여넣기

### 3. 설정 검증

다음 명령어로 설정이 올바른지 확인하세요:

```bash
python src/config.py
```

**예상 출력:**
```
============================================================
📋 현재 설정
============================================================
AI 모델:
  - 텍스트: gemini-2.5-pro
  - 이미지: gemini-2.5-flash-image
  - TTS: tts-1

영상 설정:
  - 해상도: 1080x1920
  - 최대 길이: 60초

에피소드 설정:
  - 최소 슬라이드 수: 5장

Gemini 파라미터:
  - Temperature: 0.3
  - Max Tokens: 8192

TTS 설정:
  - Voice: nova
  - Speed: 1.0

API 키:
  - Gemini: ✅ 설정됨
  - OpenAI: ✅ 설정됨
============================================================

✅ 모든 설정이 유효합니다!
```

## 📚 설정 항목 상세 설명

### AI 모델 설정

| 변수 | 설명 | 기본값 | 변경 가능 값 |
|------|------|--------|-------------|
| `MODEL_TEXT` | 텍스트 생성 모델 (에피소드 분할, 대본 생성) | `gemini-2.5-pro` | `gemini-2.5-flash`, `gemini-pro-latest` |
| `MODEL_IMAGE` | 이미지 생성 모델 (Nano Banana) | `gemini-2.5-flash-image` | - |
| `MODEL_TTS` | TTS 모델 | `tts-1` | `tts-1-hd` |

**변경 예시:**
- 빠른 처리가 필요하면 `MODEL_TEXT=gemini-2.5-flash` (저렴하지만 품질 낮음)
- 고품질 음성이 필요하면 `MODEL_TTS=tts-1-hd` (비용 2배)

### 영상 해상도 설정

| 변수 | 설명 | 기본값 | 권장값 |
|------|------|--------|--------|
| `VIDEO_WIDTH` | 영상 가로 크기 (px) | `1080` | 1080 (Full HD) |
| `VIDEO_HEIGHT` | 영상 세로 크기 (px) | `1920` | 1920 (9:16 비율) |

**일반적인 비율:**
- 세로형 숏폼 (Instagram Reels, TikTok): `1080x1920` (9:16)
- 가로형 영상 (YouTube): `1920x1080` (16:9)
- 정사각형 (Instagram Post): `1080x1080` (1:1)

### 처리 임계값

| 변수 | 설명 | 기본값 | 권장 범위 |
|------|------|--------|----------|
| `MIN_SLIDES_PER_EPISODE` | 에피소드당 최소 슬라이드 수 | `5` | 5-10 |
| `MAX_DURATION_SECONDS` | 최대 영상 길이 (초) | `60` | 30-90 |

**팁:**
- `MIN_SLIDES_PER_EPISODE`가 너무 낮으면 내용이 부족한 에피소드 생성
- `MAX_DURATION_SECONDS`는 플랫폼에 맞게 조정:
  - TikTok: 최대 60초
  - Instagram Reels: 최대 90초
  - YouTube Shorts: 최대 60초

### Gemini 생성 파라미터

| 변수 | 설명 | 기본값 | 권장 범위 |
|------|------|--------|----------|
| `GEMINI_TEMPERATURE` | 창의성 수준 | `0.3` | 0.0-1.0 |
| `GEMINI_MAX_OUTPUT_TOKENS` | 최대 출력 토큰 수 | `8192` | 2048-8192 |

**Temperature 가이드:**
- `0.0-0.3`: 일관성 중시 (의학 정보 정확성 우선) ✅ 권장
- `0.4-0.7`: 균형 (창의적이지만 안정적)
- `0.8-1.0`: 창의성 중시 (실험적, 예측 불가)

### TTS 설정

| 변수 | 설명 | 기본값 | 선택 가능 값 |
|------|------|--------|-------------|
| `TTS_VOICE` | 목소리 | `nova` | `alloy`, `echo`, `fable`, `onyx`, `nova`, `shimmer` |
| `TTS_SPEED` | 재생 속도 | `1.0` | 0.25-4.0 |

**목소리 특징:**
- `alloy`: 중성적, 전문적
- `echo`: 남성, 차분함
- `fable`: 여성, 따뜻함
- `onyx`: 남성, 깊고 권위 있음
- `nova`: 여성, 활기참, 친근함 ✅ 권장
- `shimmer`: 여성, 부드럽고 세련됨

### 이미지 생성 설정

| 변수 | 설명 | 기본값 |
|------|------|--------|
| `IMAGE_ASPECT_RATIO` | 이미지 비율 | `9:16` |
| `USE_AI_IMAGE` | AI 이미지 생성 사용 | `true` |

**`USE_AI_IMAGE` 설정:**
- `true`: Gemini Nano Banana로 AI 이미지 생성 (고품질, 비용 발생)
- `false`: PPT 이미지만 사용 (블러 배경 처리, 무료)

## 🔒 보안 주의사항

1. **절대로 `.env` 파일을 Git에 커밋하지 마세요!**
   - `.gitignore`에 이미 추가되어 있음
   - API 키가 유출되면 금전적 손실 발생 가능

2. **API 키 재발급:**
   - 실수로 커밋한 경우 즉시 API 키 재발급
   - [Gemini API Keys](https://aistudio.google.com/)
   - [OpenAI API Keys](https://platform.openai.com/api-keys)

3. **환경별 설정 분리:**
   - 개발 환경: `.env`
   - 프로덕션 환경: 별도 `.env.production`

## 🛠️ 코드에서 설정 사용하기

### 기본 사용법

```python
from src.config import config

# API 키
gemini_key = config.GEMINI_API_KEY
openai_key = config.OPENAI_API_KEY

# 모델 설정
text_model = config.MODEL_TEXT
image_model = config.MODEL_IMAGE

# 해상도
width = config.VIDEO_WIDTH
height = config.VIDEO_HEIGHT
```

### 설정 검증

```python
from src.config import config

if not config.validate():
    print("설정이 올바르지 않습니다!")
    exit(1)

# 설정 출력 (디버깅용)
config.print_config()
```

## 🚀 고급 설정

### 디버그 모드

`DEBUG=true`로 설정하면 상세한 로그 출력:

```env
DEBUG=true
```

### 커스텀 디렉토리

출력 폴더를 변경하려면:

```env
ASSETS_INPUT_DIR=my_custom_input
ASSETS_TEMP_DIR=my_custom_temp
ASSETS_OUTPUT_DIR=my_custom_output
```

## ❓ FAQ

### Q1: API 키가 없으면 어떻게 되나요?
A: `main.py` 실행 시 자동으로 검증되며, API 키가 없으면 에러 메시지와 함께 종료됩니다.

### Q2: 설정을 변경하면 기존 프로젝트에 영향을 주나요?
A: 네. 설정은 전역으로 적용됩니다. 기존 프로젝트를 다시 처리하려면 새로운 설정으로 다시 실행해야 합니다.

### Q3: Gemini 모델 버전이 업데이트되면?
A: `.env` 파일의 `MODEL_TEXT`만 수정하면 모든 코드에 자동 반영됩니다.

```env
MODEL_TEXT=gemini-3.0-pro  # 새 버전
```

### Q4: 설정 파일이 손상되었어요!
A: 이 문서의 "초기 설정" 섹션을 참고해서 `.env` 파일을 다시 만들고, `python src/config.py`로 검증하세요.

## 📞 문제 해결

설정 관련 문제가 발생하면:

1. **설정 검증 실행:**
   ```bash
   python src/config.py
   ```

2. **에러 메시지 확인:**
   - "API 키가 설정되지 않았습니다" → `.env` 파일에 API 키 추가
   - "잘못된 해상도" → `VIDEO_WIDTH`와 `VIDEO_HEIGHT` 확인

3. **`.env` 파일 위치 확인:**
   - 프로젝트 루트에 있어야 함 (main.py와 같은 폴더)

4. **환경 변수 리로드:**
   - 터미널을 재시작하거나 가상환경을 다시 활성화

---

**Last Updated:** 2026-01-19  
**Version:** 1.0
