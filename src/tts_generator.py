"""
TTS Generator - 특정 음성 프롬프트를 위한 TTS 생성기
OpenAI TTS API를 사용하여 캐릭터별 음성을 생성합니다.

주요 기능:
- 캐릭터별 음성 프로필 관리 (voice, pitch, style 등)
- 액션별 텍스트 + 음성 생성
- 배치 생성 지원
- 출력 폴더 자동 관리
"""

import sys
import io
import os
from typing import Dict, List, Optional
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv


# 포커 액션 음성 데이터 (시바견 캐릭터)
SHIBA_POKER_ACTIONS = {
    "check": {
        "text": "Check.",
        "description": "Short and casual tone, ends with a light dog-like huff. Low pitch.",
        "note": "루프를 최소 에너지로 유지하는 느낌",
        "speed": 0.62  # 0.56 * 1.1 (10% 빠르게)
    },
    "call": {
        "text": "Call.",
        "description": "Firm and affirmative. Sounds like a steady, short rhythmic bark. Medium pitch.",
        "note": "예측 가능한 루프를 안정적으로 이어가는 신호",
        "speed": 0.62  # 0.56 * 1.1
    },
    "raise": {
        "text": "Raise!",
        "description": "Excited and rising pitch. Starts with a tiny growl, sounding like an aggressive play-bark.",
        "note": "도파민 낙차를 유도하는 공격적인 자극 신호",
        "speed": 0.66  # 0.6 * 1.1
    },
    "fold": {
        "text": "Fold.",
        "description": "Deep sigh-like tone. Slightly whimpering and disappointed, falling pitch at the end.",
        "note": "해당 판의 루프를 깔끔하게 닫는 종결음",
        "speed": 0.57  # 0.52 * 1.1
    },
    "allin": {
        "text": "All in!",
        "description": "Very high-pitched, dramatic shout with extreme excitement. Rising pitch throughout. Mix of a triumphant shout and excited scream. Very high tone and confident.",
        "note": "최대 긴장감을 유도하는 하울링",
        "speed": 0.50  # 0.45 * 1.1, 가장 드라마틱
    }
}


# 캐릭터 음성 프로필
CHARACTER_VOICE_PROFILES = {
    "shiba_inu": {
        "voice": "shimmer",  # OpenAI TTS voice - 밝고 명랑한 여성 목소리
        "description": "Energetic and excited voice with clear English articulation. Very enthusiastic and playful - sounds like someone who LOVES playing poker! Prioritizing gameplay clarity.",
        "actions": SHIBA_POKER_ACTIONS
    }
}


def configure_openai(api_key: Optional[str] = None) -> OpenAI:
    """
    OpenAI API를 설정합니다.
    
    Args:
        api_key (Optional[str]): OpenAI API 키. None이면 환경변수에서 로드
        
    Returns:
        OpenAI: OpenAI 클라이언트 객체
        
    Raises:
        ValueError: API 키를 찾을 수 없을 때
    """
    if api_key is None:
        api_key = os.getenv("OPENAI_API_KEY")
        
        if api_key is None:
            raise ValueError(
                "OpenAI API 키를 찾을 수 없습니다. "
                "환경변수 OPENAI_API_KEY를 설정하거나 .env 파일을 생성하세요."
            )
    
    return OpenAI(api_key=api_key)


def generate_tts(
    client: OpenAI,
    text: str,
    output_path: Path,
    model: str = "tts-1-hd",
    voice: str = "nova",
    speed: float = 1.0
) -> Path:
    """
    OpenAI TTS API를 사용하여 음성을 생성합니다.
    
    Args:
        client (OpenAI): OpenAI 클라이언트
        text (str): 변환할 텍스트
        output_path (Path): 출력 파일 경로
        model (str): TTS 모델 (tts-1 또는 tts-1-hd)
        voice (str): 목소리 (alloy, echo, fable, onyx, nova, shimmer)
        speed (float): 재생 속도 (0.25 ~ 4.0)
        
    Returns:
        Path: 생성된 오디오 파일 경로
    """
    # 출력 디렉토리 생성
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"   📤 OpenAI TTS API 요청")
    print(f"      - 텍스트: '{text}'")
    print(f"      - 목소리: {voice}")
    print(f"      - 속도: {speed}x")
    
    # TTS API 호출
    response = client.audio.speech.create(
        model=model,
        voice=voice,
        input=text,
        speed=speed
    )
    
    # 파일로 저장
    response.stream_to_file(str(output_path))
    
    print(f"   ✅ TTS 생성 완료: {output_path.name}")
    
    return output_path


def generate_character_actions(
    character_name: str,
    output_dir: Optional[Path] = None,
    model: str = "tts-1-hd",
    api_key: Optional[str] = None
) -> Dict[str, Path]:
    """
    캐릭터의 모든 액션 음성을 생성합니다.
    
    Args:
        character_name (str): 캐릭터 이름 (예: "shiba_inu")
        output_dir (Optional[Path]): 출력 디렉토리 (기본: assets/tts/{character_name})
        model (str): TTS 모델 (tts-1 또는 tts-1-hd)
        api_key (Optional[str]): OpenAI API 키
        
    Returns:
        Dict[str, Path]: 액션명 -> 오디오 파일 경로 매핑
    """
    # 캐릭터 프로필 확인
    if character_name not in CHARACTER_VOICE_PROFILES:
        raise ValueError(
            f"알 수 없는 캐릭터: {character_name}\n"
            f"사용 가능한 캐릭터: {', '.join(CHARACTER_VOICE_PROFILES.keys())}"
        )
    
    profile = CHARACTER_VOICE_PROFILES[character_name]
    actions = profile["actions"]
    voice = profile["voice"]
    
    # 출력 디렉토리 설정
    if output_dir is None:
        output_dir = Path("assets/tts") / character_name
    else:
        output_dir = Path(output_dir)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # OpenAI 클라이언트 설정
    client = configure_openai(api_key)
    
    print("\n" + "=" * 70)
    print(f"🎤 {character_name.replace('_', ' ').title()} 음성 생성")
    print("=" * 70)
    print(f"📝 캐릭터 설명: {profile['description']}")
    print(f"🔊 목소리: {voice}")
    print(f"🎬 액션 수: {len(actions)}개")
    print(f"📂 출력 폴더: {output_dir}")
    print("=" * 70 + "\n")
    
    result_paths = {}
    
    for idx, (action_name, action_data) in enumerate(actions.items(), 1):
        print(f"[{idx}/{len(actions)}] {action_name.upper()} 처리 중...")
        print(f"   📝 텍스트: {action_data['text']}")
        print(f"   📋 설명: {action_data['description']}")
        print(f"   💡 특징: {action_data['note']}")
        
        # 출력 파일 경로 (fx_ 접두사 추가)
        output_path = output_dir / f"fx_{action_name}.mp3"
        
        # 액션별 속도 설정 (기본값: 1.0)
        action_speed = action_data.get("speed", 1.0)
        
        try:
            # TTS 생성
            audio_path = generate_tts(
                client=client,
                text=action_data["text"],
                output_path=output_path,
                model=model,
                voice=voice,
                speed=action_speed
            )
            
            result_paths[action_name] = audio_path
            print()
            
        except Exception as e:
            print(f"   ❌ 생성 실패: {e}\n")
            raise
    
    print("=" * 70)
    print("✅ 모든 음성 생성 완료!")
    print("=" * 70)
    print(f"📁 출력 위치: {output_dir}")
    print(f"📊 생성된 파일: {len(result_paths)}개")
    for action_name, path in result_paths.items():
        print(f"   - {action_name}: {path.name}")
    print("=" * 70 + "\n")
    
    return result_paths


def generate_custom_tts(
    text: str,
    output_path: Path,
    voice: str = "nova",
    model: str = "tts-1-hd",
    speed: float = 1.0,
    api_key: Optional[str] = None
) -> Path:
    """
    커스텀 텍스트로 TTS를 생성합니다.
    
    Args:
        text (str): 변환할 텍스트
        output_path (Path): 출력 파일 경로
        voice (str): 목소리 (alloy, echo, fable, onyx, nova, shimmer)
        model (str): TTS 모델 (tts-1 또는 tts-1-hd)
        speed (float): 재생 속도 (0.25 ~ 4.0)
        api_key (Optional[str]): OpenAI API 키
        
    Returns:
        Path: 생성된 오디오 파일 경로
    """
    client = configure_openai(api_key)
    
    print("\n" + "=" * 70)
    print("🎤 커스텀 TTS 생성")
    print("=" * 70)
    print(f"📝 텍스트: {text}")
    print(f"🔊 목소리: {voice}")
    print(f"⚡ 속도: {speed}x")
    print(f"📂 출력: {output_path}")
    print("=" * 70 + "\n")
    
    result = generate_tts(
        client=client,
        text=text,
        output_path=output_path,
        model=model,
        voice=voice,
        speed=speed
    )
    
    print("\n" + "=" * 70)
    print("✅ TTS 생성 완료!")
    print("=" * 70 + "\n")
    
    return result


if __name__ == "__main__":
    # Windows 콘솔 UTF-8 출력 설정
    if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    
    # .env 파일 로드
    load_dotenv()
    
    # 배너 출력
    print("\n" + "=" * 70)
    print("🎤 TTS Generator - 캐릭터 음성 생성기")
    print("=" * 70)
    print("📌 OpenAI TTS API를 사용하여 캐릭터별 음성을 생성합니다.")
    print("=" * 70 + "\n")
    
    # 사용 가능한 캐릭터 표시
    print("💡 사용 가능한 캐릭터:")
    for idx, (char_name, profile) in enumerate(CHARACTER_VOICE_PROFILES.items(), 1):
        print(f"   {idx}. {char_name.replace('_', ' ').title()}")
        print(f"      - 목소리: {profile['voice']}")
        print(f"      - 액션 수: {len(profile['actions'])}개")
    print()
    
    # 모드 선택
    print("모드를 선택하세요:")
    print("   0. 빠른 생성 ⚡ (기본값으로 바로 생성 - shiba_inu, tts-1-hd)")
    print("   1. 캐릭터 액션 생성 (전체 액션 배치 생성)")
    print("   2. 커스텀 TTS 생성 (단일 텍스트 입력)")
    print()
    
    mode = input("모드 번호 (0, 1 또는 2, 기본값 0): ").strip() or "0"
    
    try:
        if mode == "0":
            # 빠른 생성 - 기본값으로 바로 실행
            print("\n⚡ 빠른 생성 모드")
            print("=" * 70)
            print("📋 기본 설정:")
            print("   - 캐릭터: Shiba Inu")
            print("   - 모델: tts-1-hd (고품질)")
            print("   - 출력: assets/tts/shiba_inu/")
            print("=" * 70)
            print()
            
            # 기본값으로 바로 생성
            generate_character_actions(
                character_name="shiba_inu",
                output_dir=None,  # 기본 경로 사용
                model="tts-1-hd"
            )
            
        elif mode == "1":
            # 캐릭터 선택
            print("\n캐릭터를 선택하세요:")
            char_list = list(CHARACTER_VOICE_PROFILES.keys())
            for idx, char_name in enumerate(char_list, 1):
                print(f"   {idx}. {char_name.replace('_', ' ').title()}")
            
            char_idx = input("\n캐릭터 번호: ").strip()
            
            try:
                selected_char = char_list[int(char_idx) - 1]
            except (ValueError, IndexError):
                print("❌ 잘못된 선택입니다.")
                sys.exit(1)
            
            # 출력 디렉토리 설정 (선택적)
            output_dir_input = input("\n출력 디렉토리 (Enter = 기본값 assets/tts/{캐릭터명}): ").strip()
            output_dir = Path(output_dir_input) if output_dir_input else None
            
            # 모델 선택
            print("\nTTS 모델을 선택하세요:")
            print("   1. tts-1 (빠름, 저렴)")
            print("   2. tts-1-hd (고품질, 선명) ⭐ 추천")
            model_choice = input("모델 번호 (기본값 2): ").strip() or "2"
            model = "tts-1-hd" if model_choice == "2" else "tts-1"
            
            # 생성 실행
            generate_character_actions(
                character_name=selected_char,
                output_dir=output_dir,
                model=model
            )
            
        elif mode == "2":
            # 커스텀 TTS
            text = input("\n변환할 텍스트: ").strip()
            
            if not text:
                print("❌ 텍스트를 입력해주세요.")
                sys.exit(1)
            
            # 출력 경로
            output_path_input = input("출력 파일 경로 (예: output.mp3): ").strip()
            if not output_path_input:
                print("❌ 출력 경로를 입력해주세요.")
                sys.exit(1)
            
            output_path = Path(output_path_input)
            
            # 목소리 선택
            print("\n목소리를 선택하세요:")
            voices = ["alloy", "echo", "fable", "onyx", "nova", "shimmer"]
            for idx, v in enumerate(voices, 1):
                print(f"   {idx}. {v}")
            
            voice_choice = input("목소리 번호 (기본값 5=nova): ").strip() or "5"
            try:
                voice = voices[int(voice_choice) - 1]
            except (ValueError, IndexError):
                voice = "nova"
            
            # 속도
            speed_input = input("재생 속도 (0.25~4.0, 기본값 1.0): ").strip() or "1.0"
            try:
                speed = float(speed_input)
                speed = max(0.25, min(4.0, speed))
            except ValueError:
                speed = 1.0
            
            # 모델
            print("\nTTS 모델을 선택하세요:")
            print("   1. tts-1 (빠름, 저렴)")
            print("   2. tts-1-hd (고품질, 선명) ⭐ 추천")
            model_choice = input("모델 번호 (기본값 2): ").strip() or "2"
            model = "tts-1-hd" if model_choice == "2" else "tts-1"
            
            # 생성 실행
            generate_custom_tts(
                text=text,
                output_path=output_path,
                voice=voice,
                model=model,
                speed=speed
            )
            
        else:
            print("❌ 잘못된 모드 선택입니다.")
            sys.exit(1)
        
        print("🎉 작업이 완료되었습니다!")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  사용자에 의해 중단되었습니다.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
