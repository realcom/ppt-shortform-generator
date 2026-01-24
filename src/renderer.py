"""
Video Renderer - 최종 영상 렌더링 모듈
생성된 자산(오디오, 이미지)을 합성하여 MP4 숏폼 영상으로 렌더링

핵심 기능:
- MoviePy를 사용한 오디오/이미지 합성
- Ken Burns Effect (서서히 줌인 효과)
- Scene별 자동 연결 및 트랜지션
- 1080x1920 세로 영상 출력 (30fps)
- 크로스페이드 전환 효과
- 한국어 자막 자동 생성 (가독성 높은 스타일)

출력 예시:
- assets/output/{pptx_name}_{date}/ep1_final.mp4
"""

import sys
import io
import json
import os
import re
import platform
from typing import Dict, List, Optional
from pathlib import Path
import moviepy as mp
from moviepy import *
import numpy as np
from PIL import Image
from src.config import config


def get_korean_font_path() -> str:
    """
    시스템에서 사용 가능한 한국어 폰트 경로를 찾습니다.
    
    Returns:
        str: 한국어 폰트 파일 경로
        
    Priority:
        1. config.FONT_PATH (사용자 지정)
        2. Windows: Malgun Gothic
        3. Mac: AppleGothic
        4. Linux: Noto Sans CJK KR
        5. 기본값: Arial (fallback)
    """
    # 사용자가 지정한 폰트 경로가 있으면 우선 사용
    if config.FONT_PATH and Path(config.FONT_PATH).exists():
        print(f"      ✅ 사용자 지정 폰트: {config.FONT_PATH}")
        return config.FONT_PATH
    
    system = platform.system()
    
    # Windows
    if system == "Windows":
        font_candidates = [
            "C:/Windows/Fonts/malgun.ttf",      # Malgun Gothic
            "C:/Windows/Fonts/malgunbd.ttf",    # Malgun Gothic Bold
            "C:/Windows/Fonts/gulim.ttc",       # Gulim
            "C:/Windows/Fonts/batang.ttc",      # Batang
        ]
        for font_path in font_candidates:
            if Path(font_path).exists():
                print(f"      ✅ 시스템 폰트: {font_path}")
                return font_path
    
    # macOS
    elif system == "Darwin":
        font_candidates = [
            "/System/Library/Fonts/AppleGothic.ttf",
            "/System/Library/Fonts/AppleSDGothicNeo.ttc",
            "/Library/Fonts/AppleGothic.ttf",
        ]
        for font_path in font_candidates:
            if Path(font_path).exists():
                print(f"      ✅ 시스템 폰트: {font_path}")
                return font_path
    
    # Linux
    else:
        font_candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        ]
        for font_path in font_candidates:
            if Path(font_path).exists():
                print(f"      ✅ 시스템 폰트: {font_path}")
                return font_path
    
    # 폰트를 찾지 못한 경우 기본 폰트 사용
    print(f"      ⚠️  한국어 폰트를 찾을 수 없습니다. 기본 폰트 사용 (자막이 깨질 수 있음)")
    return "Arial"  # MoviePy 기본 폰트


def clean_narration_text(narration: str) -> str:
    """
    narration 텍스트에서 화자 표시(A:, B:)를 제거하고 순수 대사만 추출합니다.
    
    Args:
        narration (str): 원본 narration 텍스트 ("A: 대사\nB: 대사" 형식)
        
    Returns:
        str: 정제된 대사 텍스트
        
    Example:
        >>> clean_narration_text("A: 박사님! 박사님!\nB: 또 무슨 일이에요?")
        "박사님! 박사님!\n또 무슨 일이에요?"
    """
    # 각 줄에서 "A:", "B:" 등의 화자 표시 제거
    lines = narration.split('\n')
    cleaned_lines = []
    
    for line in lines:
        # "A:", "B:" 같은 패턴 제거 (대소문자 구분 없이, 여러 문자 지원)
        cleaned_line = re.sub(r'^[A-Za-z]:\s*', '', line.strip())
        if cleaned_line:  # 빈 줄 제외
            cleaned_lines.append(cleaned_line)
    
    return '\n'.join(cleaned_lines)


def split_text_by_length(text: str, max_chars: int = 20) -> str:
    """
    긴 텍스트를 적절한 지점에서 줄바꿈합니다.
    
    Args:
        text (str): 원본 텍스트
        max_chars (int): 한 줄 최대 글자 수
        
    Returns:
        str: 줄바꿈이 적용된 텍스트
        
    Note:
        - 문장 부호(., !, ?, ,) 뒤에서 우선적으로 줄바꿈
        - 공백 위치에서 줄바꿈
        - 강제 줄바꿈이 필요한 경우 max_chars 기준으로 자름
    """
    # 이미 줄바꿈이 있는 경우 각 줄을 개별 처리
    if '\n' in text:
        lines = text.split('\n')
        processed_lines = []
        for line in lines:
            if len(line) <= max_chars:
                processed_lines.append(line)
            else:
                processed_lines.append(split_text_by_length(line, max_chars))
        return '\n'.join(processed_lines)
    
    # 텍스트가 짧으면 그대로 반환
    if len(text) <= max_chars:
        return text
    
    result = []
    current_line = ""
    
    # 문장 단위로 분리 (., !, ?, , 기준)
    sentences = re.split(r'([.!?,])', text)
    
    for i in range(0, len(sentences), 2):
        sentence = sentences[i]
        punctuation = sentences[i+1] if i+1 < len(sentences) else ""
        full_sentence = sentence + punctuation
        
        # 현재 줄에 추가했을 때 길이 체크
        if len(current_line) + len(full_sentence) <= max_chars:
            current_line += full_sentence
        else:
            # 현재 줄이 비어있지 않으면 결과에 추가
            if current_line:
                result.append(current_line.strip())
                current_line = full_sentence
            else:
                # 문장 자체가 max_chars보다 긴 경우 강제로 자름
                words = full_sentence.split()
                temp_line = ""
                for word in words:
                    if len(temp_line) + len(word) + 1 <= max_chars:
                        temp_line += (" " + word) if temp_line else word
                    else:
                        if temp_line:
                            result.append(temp_line.strip())
                        temp_line = word
                if temp_line:
                    current_line = temp_line
    
    # 마지막 줄 추가
    if current_line:
        result.append(current_line.strip())
    
    return '\n'.join(result)


def split_narration_into_segments(text: str, max_chars: int = 20) -> List[str]:
    """
    narration 텍스트를 여러 개의 자막 세그먼트로 분할합니다.
    
    Args:
        text (str): 원본 텍스트
        max_chars (int): 한 세그먼트 최대 글자 수
        
    Returns:
        List[str]: 자막 세그먼트 리스트
        
    Note:
        - 화자 표시(A:, B:)를 기준으로 1차 분할
        - 각 화자의 대사를 문장 부호 기준으로 2차 분할
        - 각 세그먼트는 max_chars를 초과하지 않도록 처리
    """
    # 텍스트 정제
    cleaned_text = clean_narration_text(text)
    
    if not cleaned_text:
        return []
    
    segments = []
    
    # 줄바꿈으로 대사 분리 (A와 B의 대사가 줄바꿈으로 구분됨)
    lines = [line.strip() for line in cleaned_text.split('\n') if line.strip()]
    
    for line in lines:
        # 문장 부호로 분리 (., !, ?, 기준)
        sentences = re.split(r'([.!?]+)', line)
        
        current_segment = ""
        for i in range(0, len(sentences), 2):
            sentence = sentences[i].strip()
            punctuation = sentences[i+1] if i+1 < len(sentences) else ""
            
            if not sentence:
                continue
            
            full_sentence = sentence + punctuation
            
            # 현재 세그먼트에 추가했을 때 길이 체크
            test_segment = (current_segment + " " + full_sentence).strip()
            
            if len(test_segment) <= max_chars:
                current_segment = test_segment
            else:
                # 현재 세그먼트가 비어있지 않으면 저장
                if current_segment:
                    segments.append(current_segment)
                
                # 문장 자체가 max_chars보다 긴 경우
                if len(full_sentence) > max_chars:
                    # 쉼표나 공백 기준으로 더 잘게 분할
                    words = full_sentence.replace(',', ', ').split()
                    temp = ""
                    for word in words:
                        if len(temp + " " + word) <= max_chars:
                            temp = (temp + " " + word).strip()
                        else:
                            if temp:
                                segments.append(temp)
                            temp = word
                    current_segment = temp
                else:
                    current_segment = full_sentence
        
        # 남은 세그먼트 저장
        if current_segment:
            segments.append(current_segment)
    
    return segments


def create_sequential_subtitle_clips(
    text: str,
    duration: float,
    video_width: int,
    video_height: int,
    font_path: Optional[str] = None
) -> List[TextClip]:
    """
    순차적으로 표시되는 자막 클립 리스트를 생성합니다.
    
    Args:
        text (str): 자막 텍스트
        duration (float): 전체 자막 표시 시간 (초)
        video_width (int): 영상 가로 크기
        video_height (int): 영상 세로 크기
        font_path (Optional[str]): 폰트 파일 경로
        
    Returns:
        List[TextClip]: 시간차를 둔 자막 클립 리스트
        
    Note:
        - 각 자막의 표시 시간은 전체 duration을 세그먼트 개수로 나눈 값
        - 각 자막은 이전 자막이 끝나는 시점에 시작
    """
    # 텍스트를 세그먼트로 분할
    segments = split_narration_into_segments(
        text, 
        max_chars=config.SUBTITLE_MAX_CHARS_PER_LINE
    )
    
    if not segments:
        return []
    
    # 폰트 경로 결정
    if font_path is None:
        font_path = get_korean_font_path()
    
    # 폰트 크기
    font_size = config.SUBTITLE_FONT_SIZE
    
    # 각 세그먼트의 표시 시간 계산
    # 전체 문자 수 대비 각 세그먼트 문자 수 비율로 시간 할당
    total_chars = sum(len(seg) for seg in segments)
    segment_durations = []
    
    for seg in segments:
        # 최소 0.5초, 문자 비율에 따라 시간 할당
        seg_duration = max(0.5, (len(seg) / total_chars) * duration)
        segment_durations.append(seg_duration)
    
    # 총 시간이 duration을 초과하지 않도록 정규화
    total_seg_duration = sum(segment_durations)
    if total_seg_duration > duration:
        segment_durations = [(d / total_seg_duration) * duration for d in segment_durations]
    
    # 자막 클립 생성
    subtitle_clips = []
    current_start_time = 0
    
    for i, (segment, seg_duration) in enumerate(zip(segments, segment_durations)):
        try:
            txt_clip = TextClip(
                text=segment,
                font=font_path,
                font_size=font_size,
                color=config.SUBTITLE_COLOR,
                stroke_color=config.SUBTITLE_STROKE_COLOR,
                stroke_width=config.SUBTITLE_STROKE_WIDTH,
                method='caption',
                size=(int(video_width * 0.9), None),
                text_align='center'
            )
            
            # 위치 설정: 화면 하단에서 고정된 픽셀로 위치 지정 (더 안전)
            # 1920px 화면 기준 하단 150px 위치 → 자막이 완전히 보이도록
            fixed_bottom_margin = 150  # 하단에서 150px 위
            y_position = video_height - fixed_bottom_margin - font_size * 2  # 폰트 크기의 2배 추가 여유
            
            # 디버깅 로그 (첫 번째 자막만 출력)
            if i == 0:
                actual_height = txt_clip.h if txt_clip.h is not None else "unknown"
                print(f"      🔍 자막 위치: y={int(y_position)}px (화면={video_height}px, 여백={fixed_bottom_margin}px, 자막높이={actual_height})")
            
            # 위치 및 시간 설정
            txt_clip = txt_clip.with_position(('center', int(y_position)))
            txt_clip = txt_clip.with_duration(seg_duration)
            txt_clip = txt_clip.with_start(current_start_time)
            
            subtitle_clips.append(txt_clip)
            current_start_time += seg_duration
            
        except Exception as e:
            print(f"      ⚠️  자막 세그먼트 {i+1} 생성 실패: {e}")
            continue
    
    return subtitle_clips


def create_subtitle_clip(
    text: str,
    duration: float,
    video_width: int,
    video_height: int,
    font_path: Optional[str] = None
) -> TextClip:
    """
    자막 클립을 생성합니다. (단일 자막, 하위 호환성 유지)
    
    Args:
        text (str): 자막 텍스트
        duration (float): 자막 표시 시간 (초)
        video_width (int): 영상 가로 크기
        video_height (int): 영상 세로 크기
        font_path (Optional[str]): 폰트 파일 경로
        
    Returns:
        TextClip: 생성된 자막 클립
        
    Note:
        이 함수는 하위 호환성을 위해 유지되며,
        실제로는 create_sequential_subtitle_clips 사용을 권장합니다.
    """
    # 텍스트 정제 (화자 표시 제거)
    cleaned_text = clean_narration_text(text)
    
    # 긴 텍스트 줄바꿈 처리
    formatted_text = split_text_by_length(
        cleaned_text, 
        max_chars=config.SUBTITLE_MAX_CHARS_PER_LINE
    )
    
    # 폰트 경로 결정
    if font_path is None:
        font_path = get_korean_font_path()
    
    # 폰트 크기 결정 (영상 너비의 약 6.5%)
    font_size = config.SUBTITLE_FONT_SIZE
    
    # TextClip 생성 (흰색 텍스트)
    txt_clip = TextClip(
        text=formatted_text,
        font=font_path,
        font_size=font_size,
        color=config.SUBTITLE_COLOR,
        stroke_color=config.SUBTITLE_STROKE_COLOR,
        stroke_width=config.SUBTITLE_STROKE_WIDTH,
        method='caption',
        size=(int(video_width * 0.9), None),  # 영상 너비의 90%
        text_align='center'
    )
    
    # 위치 설정: 화면 하단에서 고정된 픽셀로 위치 지정 (더 안전)
    # 1920px 화면 기준 하단 150px 위치 → 자막이 완전히 보이도록
    fixed_bottom_margin = 150  # 하단에서 150px 위
    y_position = video_height - fixed_bottom_margin - font_size * 2  # 폰트 크기의 2배 추가 여유
    
    txt_clip = txt_clip.with_position(('center', int(y_position)))
    
    # 시간 설정
    txt_clip = txt_clip.with_duration(duration)
    
    return txt_clip


def create_ken_burns_effect(image_path: Path, duration: float, size: tuple) -> VideoClip:
    """
    Ken Burns Effect (줌인 효과)가 적용된 비디오 클립을 생성합니다.
    
    Args:
        image_path (Path): 이미지 파일 경로
        duration (float): 클립 길이 (초)
        size (tuple): 목표 크기 (width, height)
        
    Returns:
        VideoClip: Ken Burns Effect가 적용된 비디오 클립
    """
    target_w, target_h = size
    
    # PIL로 이미지 로드
    img = Image.open(image_path)
    orig_w, orig_h = img.size
    
    # 세로 영상을 가득 채우기 위한 초기 크기 계산
    scale = max(target_w / orig_w, target_h / orig_h)
    new_w = int(orig_w * scale * 1.1)  # 10% 여유 (줌인 효과용)
    new_h = int(orig_h * scale * 1.1)
    
    # 리사이즈
    img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    img_array = np.array(img_resized)
    
    def make_frame(t):
        """시간 t에 따라 줌인 효과를 적용한 프레임 생성"""
        # 줌 비율 계산 (1.0 -> 1.05)
        zoom = 1.0 + 0.05 * (t / duration)
        
        # 현재 줌 레벨에서의 크기
        current_w = int(new_w / zoom)
        current_h = int(new_h / zoom)
        
        # 중앙 크롭 위치 계산
        x_start = (new_w - current_w) // 2
        y_start = (new_h - current_h) // 2
        
        # 크롭
        cropped = img_array[y_start:y_start+current_h, x_start:x_start+current_w]
        
        # 목표 크기로 리사이즈
        frame_img = Image.fromarray(cropped)
        frame_img = frame_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
        
        return np.array(frame_img)
    
    # VideoClip 생성
    video_clip = VideoClip(make_frame, duration=duration)
    video_clip = video_clip.with_fps(30)
    
    return video_clip


def create_simple_clip(image_path: Path, duration: float, size: tuple) -> VideoClip:
    """
    단순 이미지 클립을 생성합니다 (효과 없음).
    
    Args:
        image_path (Path): 이미지 파일 경로
        duration (float): 클립 길이 (초)
        size (tuple): 목표 크기 (width, height)
        
    Returns:
        VideoClip: 이미지 클립
    """
    target_w, target_h = size
    
    # PIL로 이미지 로드 및 리사이즈
    img = Image.open(image_path)
    orig_w, orig_h = img.size
    
    # 비율 유지하며 리사이즈
    scale = max(target_w / orig_w, target_h / orig_h)
    new_w = int(orig_w * scale)
    new_h = int(orig_h * scale)
    
    img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    
    # 중앙 크롭
    x_start = (new_w - target_w) // 2
    y_start = (new_h - target_h) // 2
    img_cropped = img_resized.crop((x_start, y_start, x_start + target_w, y_start + target_h))
    
    # NumPy 배열로 변환
    img_array = np.array(img_cropped)
    
    # ImageClip 생성
    clip = ImageClip(img_array, duration=duration)
    clip = clip.with_fps(30)
    
    return clip


def create_video_clip(
    scene_data: Dict,
    target_width: int,
    target_height: int,
    enable_ken_burns: bool = True,
    enable_subtitles: bool = True,
    sequential_subtitles: bool = True
) -> VideoClip:
    """
    단일 씬의 비디오 클립을 생성합니다 (오디오 + 이미지 + 자막).
    
    Args:
        scene_data (Dict): 씬 데이터
        target_width (int): 목표 가로 크기
        target_height (int): 목표 세로 크기
        enable_ken_burns (bool): Ken Burns Effect 활성화 여부
        enable_subtitles (bool): 자막 활성화 여부
        sequential_subtitles (bool): 순차 자막 활성화 (True: 순차 표시, False: 한번에 표시)
        
    Returns:
        VideoClip: 합성된 비디오 클립 (자막 포함)
    """
    audio_path = Path(scene_data["audio_path"])
    image_path = Path(scene_data["image_path"])
    narration = scene_data.get("narration", "")
    
    # 1. 오디오 로드
    audio_clip = AudioFileClip(str(audio_path))
    audio_duration = audio_clip.duration
    
    # 2. 이미지 클립 생성
    size = (target_width, target_height)
    
    if enable_ken_burns:
        video_clip = create_ken_burns_effect(image_path, audio_duration, size)
    else:
        video_clip = create_simple_clip(image_path, audio_duration, size)
    
    # 3. 오디오 결합
    video_clip = video_clip.with_audio(audio_clip)
    
    # 4. 자막 추가 (활성화되어 있고, narration이 있는 경우)
    if enable_subtitles and config.SUBTITLE_ENABLED and narration:
        try:
            if sequential_subtitles:
                # 순차 자막: 여러 개의 자막이 시간차를 두고 표시
                subtitle_clips = create_sequential_subtitle_clips(
                    text=narration,
                    duration=audio_duration,
                    video_width=target_width,
                    video_height=target_height
                )
                
                if subtitle_clips:
                    # 비디오 클립과 모든 자막 클립을 합성
                    all_clips = [video_clip] + subtitle_clips
                    video_clip = CompositeVideoClip(all_clips)
                    print(f"      💬 순차 자막: {len(subtitle_clips)}개 세그먼트")
            else:
                # 기존 방식: 전체 자막을 한번에 표시
                subtitle_clip = create_subtitle_clip(
                    text=narration,
                    duration=audio_duration,
                    video_width=target_width,
                    video_height=target_height
                )
                
                # 자막을 비디오 위에 합성
                video_clip = CompositeVideoClip([video_clip, subtitle_clip])
                print(f"      💬 자막: 전체 표시")
                
        except Exception as e:
            print(f"      ⚠️  자막 생성 실패: {e}")
            print(f"      ℹ️  자막 없이 진행합니다.")
    
    return video_clip


def render_episode(
    assets_data: List[Dict],
    output_path: Path,
    episode_name: str = "episode",
    width: Optional[int] = None,
    height: Optional[int] = None,
    fps: int = 30,
    enable_ken_burns: bool = True,
    enable_transitions: bool = True,
    enable_subtitles: bool = True,
    sequential_subtitles: bool = True,
    transition_duration: float = 0.5
) -> Path:
    """
    에피소드의 모든 씬을 렌더링하여 최종 MP4 파일을 생성합니다.
    
    Args:
        assets_data (List[Dict]): 자산 데이터 리스트
        output_path (Path): 출력 파일 경로
        episode_name (str): 에피소드 이름 (로깅용)
        width (Optional[int]): 영상 가로 크기
        height (Optional[int]): 영상 세로 크기
        fps (int): 프레임레이트
        enable_ken_burns (bool): Ken Burns Effect 활성화
        enable_transitions (bool): 씬 전환 효과 활성화
        enable_subtitles (bool): 자막 활성화
        sequential_subtitles (bool): 순차 자막 활성화
        transition_duration (float): 전환 효과 길이 (초)
        
    Returns:
        Path: 생성된 비디오 파일 경로
    """
    # 기본값 설정
    if width is None:
        width = config.VIDEO_WIDTH
    if height is None:
        height = config.VIDEO_HEIGHT
    
    print(f"\n{'='*70}")
    print(f"🎬 영상 렌더링 시작: {episode_name}")
    print(f"{'='*70}")
    print(f"📹 해상도: {width}x{height} @ {fps}fps")
    print(f"🎞️  총 씬 수: {len(assets_data)}개")
    print(f"✨ Ken Burns Effect: {'ON' if enable_ken_burns else 'OFF'}")
    subtitle_mode = "OFF"
    if enable_subtitles and config.SUBTITLE_ENABLED:
        subtitle_mode = "순차 표시" if sequential_subtitles else "전체 표시"
    print(f"💬 자막: {subtitle_mode}")
    print(f"🌊 트랜지션: {'ON' if enable_transitions else 'OFF'} ({transition_duration}초)")
    print(f"{'='*70}\n")
    
    # 씬별 클립 생성
    clips = []
    total_duration = 0
    
    for i, scene in enumerate(assets_data, 1):
        seq = scene.get("seq", i)
        print(f"   🎞️  씬 {seq} 처리 중...")
        
        try:
            # 클립 생성 (자막 포함)
            clip = create_video_clip(
                scene,
                target_width=width,
                target_height=height,
                enable_ken_burns=enable_ken_burns,
                enable_subtitles=enable_subtitles,
                sequential_subtitles=sequential_subtitles
            )
            
            # 트랜지션 효과 추가 (MoviePy 2.x에서는 별도 처리 필요)
            # TODO: MoviePy 2.x의 fade 효과 구현
            # if enable_transitions:
            #     if i == 1:
            #         clip = clip.fadein(transition_duration)
            #     elif i == len(assets_data):
            #         clip = clip.fadeout(transition_duration)
            
            clips.append(clip)
            total_duration += clip.duration
            print(f"      ✅ 완료 ({clip.duration:.1f}초)")
            
        except Exception as e:
            print(f"      ❌ 실패: {e}")
            raise RuntimeError(f"씬 {seq} 클립 생성 실패: {e}")
    
    print(f"\n   🔗 총 {len(clips)}개 씬 연결 중...")
    
    # 모든 클립 연결
    final_clip = concatenate_videoclips(clips, method="compose")
    
    print(f"   ✅ 연결 완료 (총 길이: {total_duration:.1f}초)")
    
    # 출력 디렉토리 생성
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 비디오 파일 출력
    print(f"\n   💾 비디오 파일 생성 중...")
    print(f"      출력 경로: {output_path}")
    print(f"      예상 시간: 1-3분 (영상 길이에 비례)\n")
    
    # 임시 파일 경로 지정 (삭제 오류 방지)
    temp_audiofile = str(output_path.parent / f"{output_path.stem}_temp_audio.mp4")
    
    try:
        final_clip.write_videofile(
            str(output_path),
            fps=fps,
            codec='libx264',
            audio_codec='aac',
            preset='medium',
            threads=4,
            temp_audiofile=temp_audiofile,
            remove_temp=True,
            logger=None  # 진행률 표시 간소화
        )
    except PermissionError as e:
        # Windows에서 임시 파일 삭제 실패 시 경고만 출력하고 계속 진행
        print(f"      ⚠️ 임시 파일 삭제 경고 (무시 가능): {e}")
        # 비디오 파일 자체는 정상적으로 생성되었으므로 계속 진행
        pass
    
    # 메모리 정리
    final_clip.close()
    
    # 임시 파일 수동 정리 시도 (실패해도 무시)
    try:
        import time
        time.sleep(0.5)  # 파일 핸들 해제 대기
        if Path(temp_audiofile).exists():
            Path(temp_audiofile).unlink()
    except:
        pass  # 무시
    for clip in clips:
        clip.close()
    
    # 파일 크기 확인
    file_size_mb = output_path.stat().st_size / (1024 * 1024)
    
    print(f"\n{'='*70}")
    print(f"✅ 렌더링 완료!")
    print(f"{'='*70}")
    print(f"📁 파일: {output_path.name}")
    print(f"📊 크기: {file_size_mb:.2f} MB")
    print(f"⏱️  길이: {total_duration:.1f}초")
    print(f"{'='*70}\n")
    
    return output_path


if __name__ == "__main__":
    # Windows 콘솔 UTF-8 출력 설정
    if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    
    # 테스트 코드
    print("="*70)
    print("🎬 Video Renderer Test")
    print("="*70)
    
    # 테스트용 assets 데이터
    test_assets = [
        {
            "seq": 1,
            "audio_path": "assets/temp/our_body_20260119/04_assets/ep1/audio/scene_1.mp3",
            "image_path": "assets/temp/our_body_20260119/04_assets/ep1/images/scene_1.png"
        },
        {
            "seq": 2,
            "audio_path": "assets/temp/our_body_20260119/04_assets/ep1/audio/scene_2.mp3",
            "image_path": "assets/temp/our_body_20260119/04_assets/ep1/images/scene_2.png"
        }
    ]
    
    # 출력 경로
    output_path = Path("assets/output/test_render.mp4")
    
    try:
        # 파일 존재 확인
        for asset in test_assets:
            if not Path(asset["audio_path"]).exists():
                print(f"❌ 오디오 파일 없음: {asset['audio_path']}")
                sys.exit(1)
            if not Path(asset["image_path"]).exists():
                print(f"❌ 이미지 파일 없음: {asset['image_path']}")
                sys.exit(1)
        
        # 렌더링 실행
        result = render_episode(
            test_assets,
            output_path,
            episode_name="Test Episode"
        )
        
        print(f"\n✅ 테스트 성공! 파일: {result}")
        
    except Exception as e:
        print(f"\n❌ 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
