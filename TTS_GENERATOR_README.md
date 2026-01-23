# 🎤 TTS Generator - 캐릭터 음성 생성기

OpenAI TTS API를 사용하여 캐릭터별 음성을 자동 생성하는 도구입니다.

## 📋 주요 기능

- ✅ **캐릭터 프로필 관리**: 캐릭터별 음성 스타일 정의
- ✅ **배치 생성**: 모든 액션 음성을 한 번에 생성
- ✅ **커스텀 TTS**: 임의의 텍스트로 음성 생성
- ✅ **다양한 음성 옵션**: 6가지 목소리, 속도 조절 가능

## 🎮 현재 지원 캐릭터

### 1. Shiba Inu (포커 플레이어)

**캐릭터 설명:**
> Energetic and excited voice with clear English articulation. Very enthusiastic and playful - sounds like someone who LOVES playing poker! Prioritizing gameplay clarity.

**지원 액션:**

| 액션 | 텍스트 | 설명 | 속도 | 특징 |
|------|--------|------|------|------|
| **Check** | "Check." | Short and casual tone, ends with a light dog-like huff. Low pitch. | 0.62x | 루프를 최소 에너지로 유지하는 느낌 |
| **Call** | "Call." | Firm and affirmative. Sounds like a steady, short rhythmic bark. Medium pitch. | 0.62x | 예측 가능한 루프를 안정적으로 이어가는 신호 |
| **Raise** | "Raise!" | Excited and rising pitch. Starts with a tiny growl, sounding like an aggressive play-bark. | 0.66x | 도파민 낙차를 유도하는 공격적인 자극 신호 |
| **Fold** | "Fold." | Deep sigh-like tone. Slightly whimpering and disappointed, falling pitch at the end. | 0.57x | 해당 판의 루프를 깔끔하게 닫는 종결음 |
| **All-in** | "All in!" | Very high-pitched, dramatic shout with extreme excitement. Rising pitch throughout. Mix of a triumphant shout and excited scream. Very high tone and confident. | 0.50x | 최대 긴장감을 유도하는 하울링 (가장 느리고 드라마틱) |

**사용 목소리:** `shimmer` (OpenAI TTS - 밝고 명랑한 여성 목소리)

## 🚀 사용 방법

### 방법 1: 대화형 실행 (추천)

```bash
# 가상환경 활성화
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

# TTS Generator 실행
python src/tts_generator.py
```

실행하면 다음과 같은 메뉴가 나타납니다:

```
🎤 TTS Generator - 캐릭터 음성 생성기
======================================================================
📌 OpenAI TTS API를 사용하여 캐릭터별 음성을 생성합니다.
======================================================================

💡 사용 가능한 캐릭터:
   1. Shiba Inu
      - 목소리: shimmer
      - 액션 수: 5개

모드를 선택하세요:
   0. 빠른 생성 ⚡ (기본값으로 바로 생성 - shiba_inu, tts-1-hd)
   1. 캐릭터 액션 생성 (전체 액션 배치 생성)
   2. 커스텀 TTS 생성 (단일 텍스트 입력)

모드 번호 (0, 1 또는 2, 기본값 0):
```

#### 모드 0: 빠른 생성 ⚡

아무것도 입력하지 않고 Enter만 누르면 기본 설정으로 바로 생성됩니다!

**기본 설정:**
- 캐릭터: Shiba Inu
- 모델: tts-1-hd (고품질)
- 출력: `assets/tts/shiba_inu/`

**사용법:**
```bash
python src/tts_generator.py
# Enter 키만 누르면 바로 생성 시작!
```

#### 모드 1: 캐릭터 액션 생성

캐릭터의 모든 액션 음성을 자동으로 생성합니다.

**예시:**
1. 모드 `1` 선택
2. 캐릭터 `1` (Shiba Inu) 선택
3. 출력 디렉토리 입력 (Enter = 기본값)
4. 모델 `1` (tts-1) 또는 `2` (tts-1-hd) 선택

**출력:**
```
assets/tts/shiba_inu/
├── fx_check.mp3
├── fx_call.mp3
├── fx_raise.mp3
├── fx_fold.mp3
└── fx_allin.mp3
```

#### 모드 2: 커스텀 TTS 생성

임의의 텍스트로 음성을 생성합니다.

**예시:**
1. 모드 `2` 선택
2. 텍스트 입력: `"Good game, my friend!"`
3. 출력 경로: `assets/tts/custom_voice.mp3`
4. 목소리 선택: `5` (nova)
5. 속도: `1.0` (기본값)
6. 모델: `1` (tts-1)

### 방법 2: Python 코드에서 직접 호출

```python
from src.tts_generator import generate_character_actions, generate_custom_tts
from pathlib import Path

# 1. 캐릭터 액션 생성
result_paths = generate_character_actions(
    character_name="shiba_inu",
    output_dir=Path("assets/tts/shiba_inu"),
    model="tts-1-hd"  # 고품질 (기본값)
)

print(f"생성된 파일: {len(result_paths)}개")
for action, path in result_paths.items():
    print(f"  - {action}: {path}")

# 2. 커스텀 TTS 생성
generate_custom_tts(
    text="Hello, I'm a Shiba Inu!",
    output_path=Path("assets/tts/custom.mp3"),
    voice="nova",
    speed=1.0
)
```

## 🔧 설정

### API 키 설정

`.env` 파일에 OpenAI API 키를 추가하세요:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

### 사용 가능한 목소리

OpenAI TTS는 6가지 목소리를 지원합니다:

| 목소리 | 특징 |
|--------|------|
| `alloy` | 중성적, 균형 잡힌 톤 |
| `echo` | 남성적, 부드러움 |
| `fable` | 영국 악센트, 여성적 |
| `onyx` | 깊고 권위 있는 남성 목소리 |
| `nova` | 활기차고 에너제틱 ⭐ (시바견 추천) |
| `shimmer` | 밝고 명랑한 여성 목소리 |

### TTS 모델

| 모델 | 품질 | 속도 | 가격 |
|------|------|------|------|
| `tts-1` | 표준 | 빠름 | $0.015/1K chars |
| `tts-1-hd` | 고품질, 선명 ⭐ 추천 | 느림 | $0.030/1K chars |

## 📂 출력 구조

```
assets/tts/
└── shiba_inu/
    ├── fx_check.mp3   # "Check." (0.62x)
    ├── fx_call.mp3    # "Call." (0.62x)
    ├── fx_raise.mp3   # "Raise!" (0.66x)
    ├── fx_fold.mp3    # "Fold." (0.57x)
    └── fx_allin.mp3   # "All in!" (0.50x)
```

## 🎨 새 캐릭터 추가하기

`src/tts_generator.py`의 `CHARACTER_VOICE_PROFILES`에 새 캐릭터를 추가하세요:

```python
CHARACTER_VOICE_PROFILES = {
    "new_character": {
        "voice": "onyx",  # OpenAI TTS voice
        "description": "캐릭터 음성 설명...",
        "actions": {
            "action1": {
                "text": "Action one!",
                "description": "목소리 스타일 설명",
                "note": "특징"
            },
            # ... 더 많은 액션
        }
    }
}
```

## 💰 예상 비용

**Shiba Inu 전체 액션 생성 (5개):**
- 총 텍스트: 약 30자
- 모델: tts-1-hd (고품질, 선명)
- 속도: 0.50x ~ 0.66x (액션별 차등 적용, 느림)
- 예상 비용: ~$0.001 (1센트 미만)

**참고:** 실제 비용은 OpenAI 요금제에 따라 다를 수 있습니다.

## 🐛 문제 해결

### 1. API 키 오류
```
ValueError: OpenAI API 키를 찾을 수 없습니다.
```
**해결:** `.env` 파일에 `OPENAI_API_KEY`를 추가하세요.

### 2. 출력 디렉토리 권한 오류
```
PermissionError: [Errno 13] Permission denied
```
**해결:** 출력 디렉토리에 쓰기 권한이 있는지 확인하세요.

### 3. 네트워크 오류
```
openai.APIConnectionError: Connection error
```
**해결:** 인터넷 연결과 방화벽 설정을 확인하세요.

## 📚 참고 자료

- [OpenAI TTS API 문서](https://platform.openai.com/docs/guides/text-to-speech)
- [OpenAI API 요금](https://openai.com/pricing)

## 📄 라이선스

이 프로젝트는 교육 목적으로 제작되었습니다.

---

**Last Updated:** 2026-01-21  
**Version:** 1.0  
**Status:** ✅ Production Ready
