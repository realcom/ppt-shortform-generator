"""
Asset Creator - 멀티미디어 자산 생성기
대본을 기반으로 실제 오디오(MP3)와 이미지(PNG) 파일을 자동 생성

핵심 기능:
- OpenAI TTS API를 통한 고품질 음성 생성 (nova voice)
- PPT 이미지 → 숏폼용 세로 이미지 변환 (블러 배경 + 중앙 배치)
- Gemini Nano Banana를 통한 AI 이미지 생성 (9:16 비율)
- 스타일 변환 및 Outpainting 지원 (PPT 이미지 참조)
- 멀티미디어 자산 경로 자동 관리 및 JSON 출력
- 실패 시 즉시 중단 및 에러 로깅

출력 형식:
- MP3: assets/temp/audio/scene_{seq}.mp3
- PNG: assets/temp/images/scene_{seq}.png (1080x1920)
- JSON: 자산 경로가 포함된 enriched script
"""

import sys
import io
import json
import os
from typing import Dict, List, Optional
from pathlib import Path
import requests
import base64
from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from google import genai
from google.genai import types
from src.config import config

# 출력 크기 (세로 영상: 1080x1920) - config에서 관리
OUTPUT_WIDTH = config.VIDEO_WIDTH
OUTPUT_HEIGHT = config.VIDEO_HEIGHT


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


def configure_gemini(api_key: Optional[str] = None) -> genai.Client:
    """
    Gemini API를 설정합니다.
    
    Args:
        api_key (Optional[str]): Gemini API 키. None이면 환경변수에서 로드
        
    Returns:
        genai.Client: Gemini 클라이언트 객체
        
    Raises:
        ValueError: API 키를 찾을 수 없을 때
    """
    if api_key is None:
        api_key = os.getenv("GEMINI_API_KEY")
        
        if api_key is None:
            raise ValueError(
                "Gemini API 키를 찾을 수 없습니다. "
                "환경변수 GEMINI_API_KEY를 설정하거나 .env 파일을 생성하세요."
            )
    
    return genai.Client(api_key=api_key)


def generate_tts(
    client: OpenAI,
    text: str,
    output_path: Path,
    model: Optional[str] = None,
    voice: Optional[str] = None
) -> Path:
    """
    OpenAI TTS API를 사용하여 음성을 생성합니다.
    
    Args:
        client (OpenAI): OpenAI 클라이언트
        text (str): 변환할 텍스트
        output_path (Path): 출력 파일 경로
        model (str): TTS 모델 (tts-1 또는 tts-1-hd)
        voice (str): 목소리 (alloy, echo, fable, onyx, nova, shimmer)
        
    Returns:
        Path: 생성된 오디오 파일 경로
    """
    # 기본값 설정
    if model is None:
        model = config.MODEL_TTS
    if voice is None:
        voice = config.TTS_VOICE
    
    # 출력 디렉토리 생성
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"      📤 OpenAI TTS API 요청 (voice={voice}, {len(text)}자)")
    
    # TTS API 호출
    response = client.audio.speech.create(
        model=model,
        voice=voice,
        input=text
    )
    
    print(f"      📥 TTS 응답 수신")
    
    # 파일로 저장
    response.stream_to_file(str(output_path))
    
    return output_path


def load_ppt_image(image_path: str) -> Optional[Image.Image]:
    """
    PPT에서 추출한 이미지를 로드합니다.
    
    Args:
        image_path (str): 이미지 파일 경로
        
    Returns:
        Optional[Image.Image]: 로드된 이미지 또는 None
    """
    try:
        img_path = Path(image_path)
        if img_path.exists():
            return Image.open(img_path).convert("RGB")
        return None
    except Exception as e:
        print(f"⚠️  이미지 로드 실패 ({image_path}): {e}")
        return None


def create_blurred_background(
    original_img: Image.Image,
    target_size: tuple = (OUTPUT_WIDTH, OUTPUT_HEIGHT),
    blur_radius: int = 20
) -> Image.Image:
    """
    원본 이미지로부터 블러 처리된 배경을 생성합니다.
    
    Args:
        original_img (Image.Image): 원본 이미지
        target_size (tuple): 목표 크기 (width, height)
        blur_radius (int): 블러 강도
        
    Returns:
        Image.Image: 블러 처리된 배경 이미지
    """
    # 배경 이미지 생성 (원본을 확대하고 블러)
    background = original_img.copy()
    background = background.resize(target_size, Image.Resampling.LANCZOS)
    background = background.filter(ImageFilter.GaussianBlur(blur_radius))
    
    # 어둡게 처리 (오버레이 효과)
    enhancer = Image.new("RGBA", target_size, (0, 0, 0, 100))
    background = background.convert("RGBA")
    background = Image.alpha_composite(background, enhancer)
    
    return background.convert("RGB")


def create_shorts_image_from_ppt(
    ppt_image_path: str,
    output_path: Path,
    target_size: tuple = (OUTPUT_WIDTH, OUTPUT_HEIGHT)
) -> Path:
    """
    PPT 이미지를 숏폼용 세로 이미지로 변환합니다.
    블러 처리된 배경에 원본 이미지를 중앙 배치합니다.
    
    Args:
        ppt_image_path (str): PPT 이미지 경로
        output_path (Path): 출력 파일 경로
        target_size (tuple): 목표 크기 (width, height)
        
    Returns:
        Path: 생성된 이미지 파일 경로
    """
    # 원본 이미지 로드
    original_img = load_ppt_image(ppt_image_path)
    
    if original_img is None:
        raise FileNotFoundError(f"이미지를 로드할 수 없습니다: {ppt_image_path}")
    
    width, height = target_size
    
    # 블러 배경 생성
    background = create_blurred_background(original_img, target_size)
    
    # 원본 이미지를 중앙에 배치 (최대 80% 크기)
    orig_width, orig_height = original_img.size
    max_width = int(width * 0.8)
    max_height = int(height * 0.8)
    
    # 비율 유지하며 리사이징
    ratio = min(max_width / orig_width, max_height / orig_height)
    new_width = int(orig_width * ratio)
    new_height = int(orig_height * ratio)
    
    resized_img = original_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    # 중앙 좌표 계산
    x = (width - new_width) // 2
    y = (height - new_height) // 2
    
    # 배경에 이미지 합성
    background.paste(resized_img, (x, y))
    
    # 저장
    output_path.parent.mkdir(parents=True, exist_ok=True)
    background.save(output_path, "PNG", quality=95)
    
    return output_path


def create_placeholder_image(
    text: str,
    output_path: Path,
    target_size: tuple = (OUTPUT_WIDTH, OUTPUT_HEIGHT)
) -> Path:
    """
    테스트용 플레이스홀더 이미지를 생성합니다.
    검은 배경에 텍스트만 표시합니다.
    
    Args:
        text (str): 표시할 텍스트
        output_path (Path): 출력 파일 경로
        target_size (tuple): 이미지 크기
        
    Returns:
        Path: 생성된 이미지 파일 경로
    """
    width, height = target_size
    
    # 검은 배경 생성
    img = Image.new("RGB", target_size, color=(20, 20, 20))
    draw = ImageDraw.Draw(img)
    
    # 텍스트 추가 (여러 줄로 자동 분할)
    try:
        # 폰트 로드 시도
        font = ImageFont.truetype("arial.ttf", 60)
    except:
        # 기본 폰트 사용
        font = ImageFont.load_default()
    
    # 텍스트를 여러 줄로 분할 (최대 너비: 900px)
    max_text_width = 900
    words = text.split()
    lines = []
    current_line = ""
    
    for word in words:
        test_line = current_line + " " + word if current_line else word
        bbox = draw.textbbox((0, 0), test_line, font=font)
        text_width = bbox[2] - bbox[0]
        
        if text_width <= max_text_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    
    if current_line:
        lines.append(current_line)
    
    # 텍스트 중앙 배치
    line_height = 80
    total_height = len(lines) * line_height
    y = (height - total_height) // 2
    
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        text_width = bbox[2] - bbox[0]
        x = (width - text_width) // 2
        draw.text((x, y), line, fill=(255, 255, 255), font=font)
        y += line_height
    
    # 저장
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, "PNG")
    
    return output_path


def generate_nanobanana_image(
    gemini_client: genai.Client,
    prompt: str,
    output_path: Path,
    reference_image_path: Optional[str] = None,
    model_name: Optional[str] = None
) -> Path:
    """
    Gemini Nano Banana를 사용하여 이미지를 생성합니다.
    
    Args:
        gemini_client (genai.Client): Gemini 클라이언트
        prompt (str): 이미지 생성 프롬프트
        output_path (Path): 출력 파일 경로
        reference_image_path (Optional[str]): 참조 이미지 경로 (스타일 변환용)
        model_name (str): 사용할 모델 (gemini-2.5-flash-image)
        
    Returns:
        Path: 생성된 이미지 파일 경로
    """
    # 기본값 설정
    if model_name is None:
        model_name = config.MODEL_IMAGE
    
    print(f"      🎨 Gemini Nano Banana 이미지 생성 시작")
    
    # 프롬프트 개선
    enhanced_prompt = f"""Create a professional, clean, and modern medical illustration in vertical format (9:16).
Style: Clean, professional medical illustration with soft colors and clear visuals.
Content: {prompt}
Requirements:
- Vertical smartphone format (1080x1920)
- Professional medical aesthetic
- Clear and easy to understand
- Suitable for social media shorts
- NO TEXT, NO WORDS, NO LETTERS, NO CHARACTERS (visual only, pure illustration)"""
    
    try:
        # 참조 이미지가 있는 경우 (스타일 변환/배경 확장)
        if reference_image_path and Path(reference_image_path).exists():
            print(f"      📸 참조 이미지: {Path(reference_image_path).name}")
            
            # 이미지를 bytes로 로드
            with open(reference_image_path, 'rb') as img_file:
                image_bytes = img_file.read()
            
            # 이미지 MIME 타입 결정
            image_ext = Path(reference_image_path).suffix.lower()
            if image_ext in ['.jpg', '.jpeg']:
                mime_type = 'image/jpeg'
            elif image_ext == '.png':
                mime_type = 'image/png'
            else:
                mime_type = 'image/jpeg'  # 기본값
            
            # Gemini에 이미지와 텍스트 함께 전송
            enhanced_prompt = f"""Transform this medical image into a professional vertical format (9:16 aspect ratio) illustration.
Style: Clean, modern medical illustration with enhanced clarity
Instructions: {prompt}
- Extend or stylize the background to fit vertical smartphone format
- Maintain medical accuracy
- Enhance visual appeal for social media
- Keep the main subject centered and clear
- NO TEXT, NO WORDS, NO LETTERS, NO CHARACTERS (remove any text, visual only)"""
            
            print(f"      📤 Nano Banana API 요청 (참조 이미지 포함, {len(image_bytes)} bytes)")
            
            response = gemini_client.models.generate_content(
                model=model_name,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    enhanced_prompt
                ],
                config=types.GenerateContentConfig(
                    response_modalities=["image"],
                    image_config=types.ImageConfig(
                        aspect_ratio="9:16"
                    )
                )
            )
            
            print(f"      📥 Nano Banana 응답 수신")
        else:
            print(f"      📤 Nano Banana API 요청 (텍스트 프롬프트만)")
            
            # 텍스트만으로 이미지 생성
            response = gemini_client.models.generate_content(
                model=model_name,
                contents=[enhanced_prompt],
                config=types.GenerateContentConfig(
                    response_modalities=["image"],
                    image_config=types.ImageConfig(
                        aspect_ratio="9:16"
                    )
                )
            )
            
            print(f"      📥 Nano Banana 응답 수신")
        
        # 응답 확인
        if not response or not hasattr(response, 'parts') or response.parts is None:
            raise ValueError(f"Nano Banana가 유효한 응답을 반환하지 않았습니다. Response: {response}")
        
        # 응답 디버깅
        print(f"      🔍 Nano Banana 응답 확인: {len(response.parts)}개 part")
        
        # 응답에서 이미지 추출
        for idx, part in enumerate(response.parts):
            print(f"      🔍 Part {idx}: text={part.text is not None}, inline_data={part.inline_data is not None}")
            
            if part.inline_data is not None:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
                try:
                    # inline_data에서 데이터 가져오기
                    if hasattr(part.inline_data, 'data'):
                        data = part.inline_data.data
                        print(f"      🔍 inline_data.data 타입: {type(data)}")
                        print(f"      🔍 inline_data.mime_type: {getattr(part.inline_data, 'mime_type', 'N/A')}")
                        
                        # bytes인지 str(base64)인지 확인
                        if isinstance(data, bytes):
                            # 이미 bytes면 그대로 사용
                            image_data = data
                            print(f"      🔍 Bytes 데이터 크기: {len(image_data)} bytes")
                        else:
                            # str이면 base64 디코딩
                            image_data = base64.b64decode(data)
                            print(f"      🔍 Base64 디코딩된 데이터 크기: {len(image_data)} bytes")
                    else:
                        # 직접 bytes 데이터
                        image_data = part.inline_data
                        print(f"      🔍 직접 bytes 데이터 크기: {len(image_data)} bytes")
                    
                    # PIL Image로 변환
                    pil_image = Image.open(io.BytesIO(image_data))
                    
                    # 1080x1920으로 리사이즈
                    pil_image = pil_image.resize((OUTPUT_WIDTH, OUTPUT_HEIGHT), Image.Resampling.LANCZOS)
                    pil_image.save(output_path, "PNG")
                    
                    print(f"      ✅ Nano Banana 이미지 생성 성공")
                    return output_path
                    
                except Exception as img_err:
                    print(f"      ⚠️  이미지 변환 실패: {img_err}")
                    import traceback
                    traceback.print_exc()
        
        # 텍스트 응답 확인
        text_parts = [part.text for part in response.parts if part.text is not None]
        if text_parts:
            print(f"      🔍 텍스트 응답: {text_parts[0][:200]}")
        
        # 이미지가 없으면 에러
        raise ValueError(
            f"Nano Banana 응답에 이미지가 없습니다. "
            f"응답 parts 수: {len(response.parts)}, "
            f"모델: {model_name}"
        )
        
    except Exception as e:
        # Nano Banana 실패 시 예외 발생 (플레이스홀더로 대체하지 않음)
        raise RuntimeError(f"Nano Banana 이미지 생성 실패: {e}") from e


def generate_visual(
    scene: Dict,
    parsed_data: List[Dict],
    output_dir: Path,
    gemini_client: Optional[genai.Client] = None,
    use_ai_image: Optional[bool] = None
) -> Path:
    """
    씬에 맞는 비주얼 이미지를 생성합니다.
    
    Args:
        scene (Dict): 씬 정보
        parsed_data (List[Dict]): 파싱된 PPT 데이터
        output_dir (Path): 출력 디렉토리
        gemini_client (Optional[genai.Client]): Gemini 클라이언트
        use_ai_image (bool): AI 이미지 생성 사용 여부
        
    Returns:
        Path: 생성된 이미지 파일 경로
    """
    # 기본값 설정
    if use_ai_image is None:
        use_ai_image = config.USE_AI_IMAGE
    
    seq = scene.get("seq", 1)
    ref_slide_id = scene.get("ref_slide_id", 1)
    visual_prompt = scene.get("visual_prompt", "")
    
    output_path = output_dir / f"scene_{seq}.png"
    
    # 해당 슬라이드에서 이미지 찾기
    ppt_images = []
    for slide in parsed_data:
        if slide.get("slide_id") == ref_slide_id:
            ppt_images = slide.get("images", [])
            break
    
    # PPT 이미지 경로
    reference_image = ppt_images[0] if ppt_images and len(ppt_images) > 0 else None
    
    # Case A: AI 이미지 생성 활성화 (Nano Banana 사용)
    if use_ai_image and visual_prompt and gemini_client:
        print(f"   🎨 Nano Banana로 이미지 생성")
        # PPT 이미지가 있으면 참조 이미지로 사용 (스타일 변환)
        if reference_image:
            print(f"      📸 PPT 이미지를 참조로 사용: {reference_image}")
        
        # Nano Banana 실패 시 예외 발생 (폴백하지 않음)
        return generate_nanobanana_image(
            gemini_client,
            visual_prompt,
            output_path,
            reference_image_path=reference_image
        )
    
    # Case B: AI 이미지 생성 비활성화 + PPT 이미지가 있는 경우 (블러 배경 처리)
    if reference_image:
        print(f"   📸 PPT 이미지 블러 배경 처리: {reference_image}")
        return create_shorts_image_from_ppt(reference_image, output_path)
    
    # Case C: PPT 이미지도 없고 AI도 비활성화 - 에러 발생
    raise RuntimeError(
        f"이미지를 생성할 수 없습니다: "
        f"AI 이미지 생성={'활성화' if use_ai_image else '비활성화'}, "
        f"PPT 이미지={'있음' if reference_image else '없음'}"
    )


def generate_assets(
    script_data: List[Dict[str, any]],
    parsed_data: List[Dict[str, any]],
    output_dir: Optional[Path] = None,
    openai_api_key: Optional[str] = None,
    gemini_api_key: Optional[str] = None,
    use_ai_image: Optional[bool] = None,
    tts_voice: Optional[str] = None
) -> List[Dict[str, any]]:
    """
    대본을 바탕으로 오디오와 이미지 자산을 생성합니다.
    
    Args:
        script_data (List[Dict]): planner.py에서 생성한 대본 데이터
        parsed_data (List[Dict]): parser.py에서 생성한 슬라이드 데이터
        output_dir (Optional[Path]): 출력 디렉토리 (기본: assets/temp)
        openai_api_key (Optional[str]): OpenAI API 키 (TTS용)
        gemini_api_key (Optional[str]): Gemini API 키 (이미지 생성용)
        use_ai_image (bool): Gemini Nano Banana 이미지 생성 사용 여부
        tts_voice (str): TTS 목소리 (alloy, echo, fable, onyx, nova, shimmer)
        
    Returns:
        List[Dict]: 자산 경로가 추가된 대본 데이터
        [
            {
                "seq": 1,
                "duration": 5,
                "narration": "...",
                "visual_prompt": "...",
                "ref_slide_id": 1,
                "audio_path": "04_assets/ep1/audio/scene_1.mp3",
                "image_path": "04_assets/ep1/images/scene_1.png"
            }
        ]
    """
    # 기본값 설정
    if use_ai_image is None:
        use_ai_image = config.USE_AI_IMAGE
    if tts_voice is None:
        tts_voice = config.TTS_VOICE
    
    # OpenAI 클라이언트 설정 (TTS용)
    openai_client = configure_openai(openai_api_key)
    
    # Gemini 클라이언트 설정 (이미지 생성용)
    gemini_client = None
    if use_ai_image:
        gemini_client = configure_gemini(gemini_api_key)
    
    # 출력 디렉토리 설정
    if output_dir is None:
        output_dir = Path("assets/temp")
    else:
        output_dir = Path(output_dir)
    
    audio_dir = output_dir / "audio"
    image_dir = output_dir / "images"
    
    audio_dir.mkdir(parents=True, exist_ok=True)
    image_dir.mkdir(parents=True, exist_ok=True)
    
    print("\n" + "=" * 70)
    print("🎬 멀티미디어 자산 생성")
    print("=" * 70)
    print(f"📊 총 {len(script_data)}개 씬 처리")
    print(f"🎤 TTS 목소리: {tts_voice}")
    print(f"🎨 AI 이미지 생성: {'Gemini Nano Banana' if use_ai_image else '비활성화 (플레이스홀더 사용)'}")
    print("=" * 70 + "\n")
    
    enriched_script = []
    
    for idx, scene in enumerate(script_data, 1):
        seq = scene.get("seq", idx)
        narration = scene.get("narration", "")
        
        print("\n" + "-" * 70)
        print(f"[씬 {seq}/{len(script_data)}] 처리 중 ({idx}/{len(script_data)})")
        print("-" * 70)
        print(f"📝 대사: {narration[:50]}{'...' if len(narration) > 50 else ''}")
        print("-" * 70)
        
        # 1. TTS 생성 (실패 시 중단)
        audio_path = audio_dir / f"scene_{seq}.mp3"
        print(f"   🎤 TTS 생성 중...")
        try:
            generate_tts(openai_client, narration, audio_path, voice=tts_voice)
            print(f"   ✅ 오디오 생성 완료: {audio_path}")
        except Exception as e:
            error_msg = f"씬 {seq}의 TTS 생성 실패: {e}"
            print(f"   ❌ {error_msg}")
            print("\n" + "=" * 70)
            print("⚠️  오디오 생성 중 오류 발생으로 프로세스를 중단합니다.")
            print("=" * 70)
            raise RuntimeError(error_msg) from e
        
        # 2. 이미지 생성 (실패 시 중단)
        print(f"   🖼️  이미지 생성 중...")
        try:
            image_path = generate_visual(
                scene, 
                parsed_data, 
                image_dir, 
                gemini_client,
                use_ai_image
            )
            print(f"   ✅ 이미지 생성 완료: {image_path}")
        except Exception as e:
            error_msg = f"씬 {seq}의 이미지 생성 실패: {e}"
            print(f"   ❌ {error_msg}")
            print("\n" + "=" * 70)
            print("⚠️  이미지 생성 중 오류 발생으로 프로세스를 중단합니다.")
            print("=" * 70)
            raise RuntimeError(error_msg) from e
        
        # 3. 경로 추가
        enriched_scene = scene.copy()
        enriched_scene["audio_path"] = str(audio_path)
        enriched_scene["image_path"] = str(image_path)
        enriched_script.append(enriched_scene)
        
        print()
    
    print("=" * 70)
    print("✅ 모든 자산 생성 완료!")
    print("=" * 70 + "\n")
    
    return enriched_script


if __name__ == "__main__":
    # Windows 콘솔 UTF-8 출력 설정
    if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    
    # 테스트 코드
    from dotenv import load_dotenv
    
    # .env 파일 로드
    load_dotenv()
    
    # 대본 파일 경로
    if len(sys.argv) > 1:
        script_json_path = sys.argv[1]
    else:
        print("=" * 70)
        print("🎬 Generator - 멀티미디어 자산 생성")
        print("=" * 70)
        
        # assets/temp의 script JSON 파일 목록 표시
        temp_dir = Path("assets/temp")
        if temp_dir.exists():
            script_files = list(temp_dir.glob("*_script.json"))
            if script_files:
                print(f"\n💡 assets/temp/ 폴더의 대본 JSON 파일:")
                for idx, file in enumerate(script_files, 1):
                    print(f"   {idx}. {file.name}")
                print()
        
        script_json_path = input("대본 JSON 파일명을 입력하세요: ").strip()
        script_json_path = script_json_path.strip('"').strip("'")
    
    # 경로 처리
    script_path = Path(script_json_path)
    if not script_path.is_absolute() and not script_path.exists():
        script_path = Path("assets/temp") / script_json_path
    
    # 대응하는 parsed 파일 찾기
    parsed_path = script_path.parent / script_path.name.replace("_script", "_parsed")
    
    try:
        # 대본 로드
        with open(script_path, "r", encoding="utf-8") as f:
            script_data = json.load(f)
        print(f"\n📄 로드된 대본: {len(script_data)}개 씬")
        
        # 파싱 데이터 로드
        parsed_data = []
        if parsed_path.exists():
            with open(parsed_path, "r", encoding="utf-8") as f:
                parsed_data = json.load(f)
            print(f"📄 로드된 슬라이드 데이터: {len(parsed_data)}개")
        else:
            print(f"⚠️  파싱 데이터를 찾을 수 없습니다: {parsed_path}")
            print("   이미지 없이 진행합니다.")
        
        # 자산 생성
        enriched_script = generate_assets(
            script_data, 
            parsed_data,
            use_ai_image=config.USE_AI_IMAGE
        )
        
        # 결과 저장
        output_path = script_path.parent / script_path.name.replace("_script", "_assets")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(enriched_script, f, ensure_ascii=False, indent=2)
        
        print(f"💾 자산 정보가 저장되었습니다: {output_path}")
        
        # 통계 출력
        audio_count = sum(1 for s in enriched_script if s.get("audio_path"))
        image_count = sum(1 for s in enriched_script if s.get("image_path"))
        
        print(f"\n📊 생성 통계:")
        print(f"   🎤 오디오: {audio_count}/{len(enriched_script)}개")
        print(f"   🖼️  이미지: {image_count}/{len(enriched_script)}개")
        
    except FileNotFoundError as e:
        print(f"❌ 파일을 찾을 수 없습니다: {e}")
        sys.exit(1)
    except RuntimeError as e:
        # 오디오/이미지 생성 실패
        print(f"\n❌ 자산 생성 중 오류 발생: {e}")
        
        # 에러 로그 저장
        from datetime import datetime
        error_log_path = script_path.parent / f"{script_path.stem}_error.log"
        with open(error_log_path, "w", encoding="utf-8") as log_file:
            log_file.write(f"자산 생성 실패\n")
            log_file.write(f"시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            log_file.write(f"오류: {e}\n")
            
            import traceback
            log_file.write("\n상세 에러:\n")
            traceback.print_exc(file=log_file)
        
        print(f"📝 에러 로그가 저장되었습니다: {error_log_path}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 예상치 못한 오류 발생: {e}")
        
        # 에러 로그 저장
        from datetime import datetime
        error_log_path = script_path.parent / f"{script_path.stem}_error.log"
        with open(error_log_path, "w", encoding="utf-8") as log_file:
            log_file.write(f"예상치 못한 오류\n")
            log_file.write(f"시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            log_file.write(f"오류: {e}\n")
            
            import traceback
            log_file.write("\n상세 에러:\n")
            traceback.print_exc(file=log_file)
        
        print(f"📝 에러 로그가 저장되었습니다: {error_log_path}")
        
        import traceback
        traceback.print_exc()
        sys.exit(1)
