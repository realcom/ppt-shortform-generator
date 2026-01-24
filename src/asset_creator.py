"""
Asset Creator - 멀티미디어 자산 생성기
대본을 기반으로 실제 오디오(MP3)와 이미지(PNG) 파일을 자동 생성

핵심 기능:
- OpenAI TTS API를 통한 고품질 음성 생성 (shimmer/alloy voice)
- PPT 이미지 → 숏폼용 세로 이미지 변환 (블러 배경 + 중앙 배치)
- Gemini Nano Banana를 통한 AI 이미지 생성 (9:16 비율)
- 스타일 변환 및 Outpainting 지원 (PPT 이미지 참조)
- 멀티미디어 자산 경로 자동 관리 및 JSON 출력
- 실패 시 즉시 중단 및 에러 로깅

캐릭터 일관성:
- 고민녀(A): 20대 여성, 갈색 번 헤어, 오버핏 후드티
- 닥터 지니(B): 30대 남성 의사, 은테 안경, 푸른 수술복 + 가운

출력 형식:
- MP3: assets/temp/audio/scene_{seq}.mp3
- PNG: assets/temp/images/scene_{seq}.png (1080x1920)
- JSON: 자산 경로가 포함된 enriched script
"""

import sys
import io
import json
import os
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import requests
import base64
import subprocess
from openai import OpenAI
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from google import genai
from google.genai import types
from mutagen.mp3 import MP3
from src.config import config

# 출력 크기 (세로 영상: 1080x1920) - config에서 관리
OUTPUT_WIDTH = config.VIDEO_WIDTH
OUTPUT_HEIGHT = config.VIDEO_HEIGHT

# 캐릭터 마스터 이미지 경로 (캐릭터 일관성 유지를 위한 참조 이미지)
MASTER_GOMIN_NYEO = Path("assets/input/kin/gominyeo.png")
MASTER_DR_GENIE = Path("assets/input/kin/doctor_genie.jpg")

# 글로벌 스타일 가이드 (캐릭터 일관성 유지)
GLOBAL_STYLE_PROMPT = """
[STYLE GUIDE]
- Style: Consistent 2D Vector Illustration, Flat design, Soft pastel color palette.
- Background: Minimalist medical office or clinic, light blue and white tones.
- Camera: 9:16 vertical shorts format, clean and centered composition.
- NO TEXT should be rendered inside the image itself.
"""

# 캐릭터별 마스터 참조 프롬프트
CHARACTER_REFERENCE_PROMPT = """
[CRITICAL: CHARACTER CONSISTENCY]
The attached reference image(s) are the ABSOLUTE MASTER REFERENCE for character appearance.
You MUST replicate the following from the reference image(s) with 100% accuracy:
- Facial features: eyes, nose, mouth shape, and overall face structure
- Hairstyle: exact hair color, length, and style (e.g., messy bun, short hair)
- Accessories: glasses, hair ties, or any other items worn by the character
- Clothing: exact color, style, and design (e.g., pink oversized hoodie, white lab coat over blue scrubs)
- Art style: the 2D vector illustration style must match the reference perfectly

DO NOT deviate from these references. The character's appearance in this scene MUST be identical to the master reference.
"""


def check_master_images() -> Dict[str, bool]:
    """
    마스터 이미지 파일의 존재 여부를 확인합니다.
    
    Returns:
        Dict[str, bool]: 각 캐릭터의 마스터 이미지 존재 여부
        
    Example:
        >>> check_master_images()
        {'gominyeo': True, 'dr_genie': False}
    """
    return {
        'gominyeo': MASTER_GOMIN_NYEO.exists(),
        'dr_genie': MASTER_DR_GENIE.exists()
    }


def detect_speakers_in_narration(narration: str) -> List[str]:
    """
    narration 텍스트에서 등장하는 화자(A, B)를 판별합니다.
    
    Args:
        narration (str): 대사 텍스트 ("A: 대사\nB: 대사" 형식)
        
    Returns:
        List[str]: 등장하는 화자 리스트 ['A', 'B'] 또는 ['A'] 또는 ['B']
        
    Example:
        >>> detect_speakers_in_narration("A: 안녕하세요!\nB: 반갑습니다.")
        ['A', 'B']
        >>> detect_speakers_in_narration("A: 혼자 말하는 중입니다.")
        ['A']
    """
    import re
    
    speakers = set()
    
    # "A:", "B:" 패턴 찾기
    lines = narration.split('\n')
    for line in lines:
        # 대소문자 구분 없이 A: 또는 B: 패턴 찾기
        match = re.match(r'^([A-Za-z]):\s*', line.strip())
        if match:
            speaker = match.group(1).upper()
            if speaker in ['A', 'B']:
                speakers.add(speaker)
    
    # 정렬하여 반환 (A가 먼저)
    return sorted(list(speakers))


def get_character_master_images(speakers: List[str]) -> List[Tuple[Path, str]]:
    """
    화자 리스트에 해당하는 마스터 이미지 경로를 반환합니다.
    
    Args:
        speakers (List[str]): 화자 리스트 (예: ['A', 'B'])
        
    Returns:
        List[Tuple[Path, str]]: (이미지 경로, 캐릭터 이름) 튜플 리스트
        
    Example:
        >>> get_character_master_images(['A', 'B'])
        [(Path('assets/input/gominyeo.jpg'), 'Gomin-nyeo'),
         (Path('assets/input/docter_genie.jpg'), 'Dr. Genie')]
    """
    master_images = []
    
    for speaker in speakers:
        if speaker == 'A' and MASTER_GOMIN_NYEO.exists():
            master_images.append((MASTER_GOMIN_NYEO, 'Gomin-nyeo (고민녀)'))
        elif speaker == 'B' and MASTER_DR_GENIE.exists():
            master_images.append((MASTER_DR_GENIE, 'Dr. Genie (닥터 지니)'))
    
    return master_images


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


def parse_dialogue(text: str) -> List[Tuple[str, str]]:
    """
    대본 텍스트에서 화자와 대사를 파싱합니다.
    
    Args:
        text (str): 파싱할 텍스트 ("A: 대사\\nB: 대사" 형식)
        
    Returns:
        List[Tuple[str, str]]: [(speaker, line), ...] 형식의 리스트
        
    Example:
        >>> parse_dialogue("A: 안녕하세요!\\nB: 반갑습니다.")
        [('A', '안녕하세요!'), ('B', '반갑습니다.')]
    """
    lines = text.strip().split('\n')
    dialogue = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # "A:" 또는 "B:" 같은 화자 표시 감지
        if ':' in line:
            parts = line.split(':', 1)
            speaker = parts[0].strip()
            text_content = parts[1].strip()
            
            # A, B, C 등 단일 문자 화자 또는 "고민남", "닥터" 등 감지
            if speaker and text_content:
                dialogue.append((speaker, text_content))
        else:
            # 화자 표시가 없으면 기본 화자로
            dialogue.append(('default', line))
    
    return dialogue


def get_voice_for_speaker(speaker: str) -> str:
    """
    화자에 따라 적절한 음성을 반환합니다.
    
    Args:
        speaker (str): 화자 이름 (A, B, default 등)
        
    Returns:
        str: OpenAI TTS 음성 이름
        
    Voice Options:
        - alloy: 중립적인 목소리 (톤업된 젊은 의사)
        - echo: 남성, 차분함
        - fable: 영국식 남성
        - onyx: 남성, 깊고 신뢰감
        - nova: 여성, 밝고 활기차고 통통 튐
        - shimmer: 여성, 부드럽고 밝은 톤
        
    Character Mapping:
        - A (고민녀): shimmer (20대 여성, 부드럽고 밝은 톤)
        - B (닥터 지니): alloy (톤업된 젊은 남성 의사)
    """
    # 화자별 음성 매핑
    voice_map = {
        'A': 'shimmer',    # 고민녀: 20대 여성, 부드럽고 밝은 톤
        'B': 'alloy',      # 닥터 지니: 톤업된 젊은 남성 의사
        'default': 'alloy'  # 기본값
    }
    
    return voice_map.get(speaker, 'alloy')


def generate_tts(
    client: OpenAI,
    text: str,
    output_path: Path,
    model: Optional[str] = None,
    voice: Optional[str] = None
) -> Tuple[Path, float]:
    """
    OpenAI TTS API를 사용하여 음성을 생성합니다.
    멀티 보이스 대화(Dialogue) 지원: "A:"와 "B:" 같은 화자 표시를 인식하여
    각 화자별로 다른 목소리를 적용하고, 하나의 오디오 파일로 병합합니다.
    
    Args:
        client (OpenAI): OpenAI 클라이언트
        text (str): 변환할 텍스트 ("A: 대사\\nB: 대사" 형식 지원)
        output_path (Path): 출력 파일 경로
        model (str): TTS 모델 (tts-1 또는 tts-1-hd)
        voice (str): 기본 목소리 (대화가 아닌 경우 사용)
        
    Returns:
        Tuple[Path, float]: (생성된 오디오 파일 경로, 실제 길이(초))
        
    Example:
        >>> generate_tts(client, "A: 안녕!\\nB: 반가워!", Path("scene_1.mp3"))
        (Path("scene_1.mp3"), 3.5)
    """
    # 기본값 설정
    if model is None:
        model = config.MODEL_TTS
    if voice is None:
        voice = config.TTS_VOICE
    
    # 출력 디렉토리 생성
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 대화 파싱
    dialogue = parse_dialogue(text)
    
    if not dialogue:
        print(f"      ⚠️  텍스트가 비어있습니다.")
        # 빈 오디오 파일 생성 (0.1초 무음)
        response = client.audio.speech.create(
            model=model,
            voice=voice,
            input="."
        )
        response.stream_to_file(str(output_path))
        return output_path, 0.1
    
    # 멀티 보이스 대화 처리
    if len(dialogue) > 1 or (len(dialogue) == 1 and dialogue[0][0] != 'default'):
        print(f"      🎭 멀티 보이스 대화 감지: {len(dialogue)}개 대사")
        
        temp_files = []
        
        for idx, (speaker, line) in enumerate(dialogue, 1):
            speaker_voice = get_voice_for_speaker(speaker)
            
            print(f"         [{idx}/{len(dialogue)}] {speaker}: {line[:30]}... (voice={speaker_voice})")
            
            # 임시 파일로 각 대사 생성
            temp_path = output_path.parent / f"temp_{output_path.stem}_{idx}.mp3"
            
            try:
                # TTS API 호출
                response = client.audio.speech.create(
                    model=model,
                    voice=speaker_voice,
                    input=line
                )
                
                # 임시 파일로 저장
                response.stream_to_file(str(temp_path))
                temp_files.append(temp_path)
                
            except Exception as e:
                print(f"         ❌ TTS 생성 실패: {e}")
                # 임시 파일 정리
                for temp_file in temp_files:
                    if temp_file.exists():
                        temp_file.unlink()
                raise
        
        # 오디오 병합 (ffmpeg 또는 간단한 파일 연결)
        print(f"      🔗 오디오 병합 중... ({len(temp_files)}개 파일)")
        
        try:
            # Method 1: ffmpeg 사용 시도 (가장 정확)
            # concat demuxer 방식으로 병합
            concat_list = output_path.parent / f"concat_{output_path.stem}.txt"
            with open(concat_list, 'w', encoding='utf-8') as f:
                for temp_file in temp_files:
                    f.write(f"file '{temp_file.name}'\n")
            
            cmd = [
                'ffmpeg', '-y', '-f', 'concat', '-safe', '0',
                '-i', str(concat_list),
                '-c', 'copy',
                str(output_path)
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            
            if result.returncode == 0:
                print(f"      ✅ ffmpeg로 병합 완료")
            else:
                raise RuntimeError("ffmpeg 실행 실패")
            
            # 임시 파일 정리
            for temp_file in temp_files:
                if temp_file.exists():
                    temp_file.unlink()
            if concat_list.exists():
                concat_list.unlink()
            
        except (FileNotFoundError, RuntimeError):
            # Method 2: ffmpeg 없으면 단순 바이트 연결
            print(f"      ⚠️  ffmpeg 없음, 단순 연결 방식 사용")
            
            with open(output_path, 'wb') as outfile:
                for i, temp_file in enumerate(temp_files):
                    # 각 MP3 파일 읽어서 연결
                    with open(temp_file, 'rb') as infile:
                        outfile.write(infile.read())
                    
                    # 임시 파일 삭제
                    if temp_file.exists():
                        temp_file.unlink()
            
            print(f"      ✅ 단순 연결 방식으로 병합 완료")
        
        print(f"      ✅ 멀티 보이스 오디오 생성 완료")
        
    else:
        # 단일 보이스 처리 (기존 로직)
        speaker, line = dialogue[0]
        print(f"      📤 OpenAI TTS API 요청 (voice={voice}, {len(line)}자)")
        
        response = client.audio.speech.create(
            model=model,
            voice=voice,
            input=line
        )
        
        print(f"      📥 TTS 응답 수신")
        response.stream_to_file(str(output_path))
    
    # 실제 오디오 길이 측정
    try:
        audio = MP3(str(output_path))
        actual_duration = audio.info.length
        print(f"      ⏱️  실제 오디오 길이: {actual_duration:.2f}초")
    except Exception as e:
        print(f"      ⚠️  오디오 길이 측정 실패: {e}")
        # 파일 크기 기반 추정 (매우 대략적)
        file_size = output_path.stat().st_size
        actual_duration = file_size / 16000  # 대략적인 추정
        print(f"      ⏱️  추정 오디오 길이: {actual_duration:.2f}초")
    
    return output_path, actual_duration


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
    character_master_images: Optional[List[Tuple[Path, str]]] = None,
    model_name: Optional[str] = None
) -> Path:
    """
    Gemini Nano Banana를 사용하여 이미지를 생성합니다.
    
    Args:
        gemini_client (genai.Client): Gemini 클라이언트
        prompt (str): 이미지 생성 프롬프트
        output_path (Path): 출력 파일 경로
        reference_image_path (Optional[str]): PPT 참조 이미지 경로 (배경용)
        character_master_images (Optional[List[Tuple[Path, str]]]): 캐릭터 마스터 이미지 리스트
        model_name (str): 사용할 모델 (gemini-2.5-flash-image)
        
    Returns:
        Path: 생성된 이미지 파일 경로
    """
    # 기본값 설정
    if model_name is None:
        model_name = config.MODEL_IMAGE
    
    print(f"      🎨 Gemini Nano Banana 이미지 생성 시작")
    
    # API 요청에 포함할 contents 리스트
    contents = []
    
    # 1. 캐릭터 마스터 이미지 추가 (최우선 순위)
    if character_master_images:
        for master_path, char_name in character_master_images:
            try:
                with open(master_path, 'rb') as img_file:
                    image_bytes = img_file.read()
                
                # MIME 타입 결정
                image_ext = master_path.suffix.lower()
                mime_type = 'image/jpeg' if image_ext in ['.jpg', '.jpeg'] else 'image/png'
                
                contents.append(types.Part.from_bytes(data=image_bytes, mime_type=mime_type))
                print(f"      👤 캐릭터 마스터: {char_name} ({master_path.name}, {len(image_bytes)} bytes)")
            except Exception as e:
                print(f"      ⚠️  캐릭터 마스터 이미지 로드 실패 ({char_name}): {e}")
    
    # 2. PPT 참조 이미지 추가 (배경 참조용, 캐릭터보다 낮은 우선순위)
    if reference_image_path and Path(reference_image_path).exists():
        try:
            with open(reference_image_path, 'rb') as img_file:
                image_bytes = img_file.read()
            
            image_ext = Path(reference_image_path).suffix.lower()
            mime_type = 'image/jpeg' if image_ext in ['.jpg', '.jpeg'] else 'image/png'
            
            contents.append(types.Part.from_bytes(data=image_bytes, mime_type=mime_type))
            print(f"      📸 배경 참조 이미지: {Path(reference_image_path).name} ({len(image_bytes)} bytes)")
        except Exception as e:
            print(f"      ⚠️  배경 참조 이미지 로드 실패: {e}")
    
    # 3. 프롬프트 구성
    if character_master_images and not reference_image_path:
        # 캐릭터 마스터만 있는 경우 (순수 AI 생성 + 캐릭터 일관성)
        enhanced_prompt = f"""{CHARACTER_REFERENCE_PROMPT}

{GLOBAL_STYLE_PROMPT}

[Scene Description]
{prompt}

[Technical Requirements]
- Vertical smartphone format (1080x1920, 9:16 aspect ratio)
- Use the character reference image(s) as the ABSOLUTE visual guide for character appearance
- Generate a new scene with these exact characters in a medical office setting
- Maintain 100% consistency with the reference character designs
- Apply soft pastel color palette for the background
- NO TEXT, NO WORDS, NO LETTERS, NO CHARACTERS (visual only, pure illustration)"""
    
    elif character_master_images and reference_image_path:
        # 캐릭터 마스터 + PPT 배경 참조 모두 있는 경우
        enhanced_prompt = f"""{CHARACTER_REFERENCE_PROMPT}

{GLOBAL_STYLE_PROMPT}

[Scene Description]
{prompt}

[Instructions]
PRIORITY 1: Character appearance MUST match the character reference image(s) provided first.
PRIORITY 2: Use the background/medical image as environmental reference only.
- Transform the background image into the 2D vector illustration style
- Extend or stylize the background to fit vertical smartphone format (9:16)
- Keep the main medical concept from the background image
- Apply soft pastel color palette
- NO TEXT, NO WORDS, NO LETTERS, NO CHARACTERS (remove any text, visual only)"""
    
    elif reference_image_path:
        # PPT 참조만 있는 경우 (기존 로직)
        enhanced_prompt = f"""{GLOBAL_STYLE_PROMPT}

[Scene Description]
{prompt}

[Instructions]
- Transform this medical image into the consistent character style (2D vector illustration)
- Extend or stylize the background to fit vertical smartphone format (9:16)
- Maintain medical accuracy while applying the flat design aesthetic
- Keep the main subject centered and clear
- Apply soft pastel color palette
- NO TEXT, NO WORDS, NO LETTERS, NO CHARACTERS (remove any text, visual only)"""
    
    else:
        # 참조 이미지 없는 경우 (텍스트만)
        enhanced_prompt = f"""{GLOBAL_STYLE_PROMPT}

[Scene Description]
{prompt}

[Technical Requirements]
- Vertical smartphone format (1080x1920, 9:16 aspect ratio)
- Consistent character designs across all scenes
- Professional medical aesthetic with soft pastel colors
- Clear and easy to understand visual storytelling
- Suitable for social media shorts
- NO TEXT, NO WORDS, NO LETTERS, NO CHARACTERS (visual only, pure illustration)"""
    
    # 프롬프트 추가
    contents.append(enhanced_prompt)
    
    # 4. API 호출
    try:
        image_count = len([c for c in contents if isinstance(c, types.Part)])
        print(f"      📤 Nano Banana API 요청 ({image_count}개 이미지 + 프롬프트)")
        
        response = gemini_client.models.generate_content(
            model=model_name,
            contents=contents,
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
    parsed_data: Optional[List[Dict]],
    output_dir: Path,
    gemini_client: Optional[genai.Client] = None,
    use_ai_image: Optional[bool] = None
) -> Path:
    """
    씬에 맞는 비주얼 이미지를 생성합니다.
    
    Args:
        scene (Dict): 씬 정보 (narration 포함)
        parsed_data (Optional[List[Dict]]): 파싱된 PPT 데이터 (None 가능)
        output_dir (Path): 출력 디렉토리
        gemini_client (Optional[genai.Client]): Gemini 클라이언트
        use_ai_image (bool): AI 이미지 생성 사용 여부
        
    Returns:
        Path: 생성된 이미지 파일 경로
    """
    # 기본값 설정
    if use_ai_image is None:
        use_ai_image = config.USE_AI_IMAGE
    
    # scene_seq (Kin) 또는 seq (PPT) 모두 지원
    seq = scene.get("scene_seq", scene.get("seq", 1))
    ref_slide_id = scene.get("ref_slide_id", 1)
    visual_prompt = scene.get("visual_prompt", "")
    narration = scene.get("narration", "")
    
    output_path = output_dir / f"scene_{seq}.png"
    
    # 해당 슬라이드에서 이미지 찾기 (parsed_data가 있을 때만)
    ppt_images = []
    reference_image = None
    
    if parsed_data:
        for slide in parsed_data:
            if slide.get("slide_id") == ref_slide_id:
                ppt_images = slide.get("images", [])
                break
        
        # PPT 이미지 경로
        reference_image = ppt_images[0] if ppt_images and len(ppt_images) > 0 else None
    
    # Case A: AI 이미지 생성 활성화 (Nano Banana 사용)
    if use_ai_image and visual_prompt and gemini_client:
        print(f"   🎨 Nano Banana로 이미지 생성")
        
        # 캐릭터 마스터 이미지 판별 (narration 분석)
        character_masters = []
        if narration:
            speakers = detect_speakers_in_narration(narration)
            character_masters = get_character_master_images(speakers)
            
            if character_masters:
                char_names = ", ".join([name for _, name in character_masters])
                print(f"      👤 등장 캐릭터: {char_names}")
        
        # PPT 이미지가 있으면 배경 참조로 사용
        if reference_image:
            print(f"      📸 PPT 이미지를 배경 참조로 사용: {reference_image}")
        
        # Nano Banana 실패 시 예외 발생 (폴백하지 않음)
        return generate_nanobanana_image(
            gemini_client,
            visual_prompt,
            output_path,
            reference_image_path=reference_image,
            character_master_images=character_masters if character_masters else None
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
    
    # 캐릭터 마스터 이미지 확인
    master_check = check_master_images()
    print(f"👤 캐릭터 마스터 이미지:")
    print(f"   - 고민녀(A): {'✅ 준비됨' if master_check['gominyeo'] else '❌ 없음'} ({MASTER_GOMIN_NYEO})")
    print(f"   - 닥터 지니(B): {'✅ 준비됨' if master_check['dr_genie'] else '❌ 없음'} ({MASTER_DR_GENIE})")
    
    if use_ai_image and not any(master_check.values()):
        print("   ⚠️  경고: 마스터 이미지가 없습니다. 캐릭터 일관성이 저하될 수 있습니다.")
    
    print("=" * 70 + "\n")
    
    enriched_script = []
    
    for idx, scene in enumerate(script_data, 1):
        # scene_seq (Kin) 또는 seq (PPT) 모두 지원
        seq = scene.get("scene_seq", scene.get("seq", idx))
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
            audio_path, actual_duration = generate_tts(openai_client, narration, audio_path, voice=tts_voice)
            print(f"   ✅ 오디오 생성 완료: {audio_path}")
            print(f"   ⏱️  실제 길이: {actual_duration:.2f}초")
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
        
        # 3. 경로 및 실제 길이 추가
        enriched_scene = scene.copy()
        enriched_scene["audio_path"] = str(audio_path)
        enriched_scene["image_path"] = str(image_path)
        enriched_scene["actual_duration"] = actual_duration  # 실제 오디오 길이 기록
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
