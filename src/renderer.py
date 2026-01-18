"""
Video Renderer - 최종 영상 렌더링 모듈
생성된 자산(오디오, 이미지)을 합성하여 MP4 숏폼 영상으로 렌더링

핵심 기능:
- MoviePy를 사용한 오디오/이미지 합성
- Ken Burns Effect (서서히 줌인 효과)
- Scene별 자동 연결 및 트랜지션
- 1080x1920 세로 영상 출력 (30fps)
- 크로스페이드 전환 효과

출력 예시:
- assets/output/{pptx_name}_{date}/ep1_final.mp4
"""

import sys
import io
import json
import os
from typing import Dict, List, Optional
from pathlib import Path
import moviepy as mp
from moviepy import *
import numpy as np
from PIL import Image
from src.config import config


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
    enable_ken_burns: bool = True
) -> VideoClip:
    """
    단일 씬의 비디오 클립을 생성합니다 (오디오 + 이미지).
    
    Args:
        scene_data (Dict): 씬 데이터
        target_width (int): 목표 가로 크기
        target_height (int): 목표 세로 크기
        enable_ken_burns (bool): Ken Burns Effect 활성화 여부
        
    Returns:
        VideoClip: 합성된 비디오 클립
    """
    audio_path = Path(scene_data["audio_path"])
    image_path = Path(scene_data["image_path"])
    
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
    print(f"🌊 트랜지션: {'ON' if enable_transitions else 'OFF'} ({transition_duration}초)")
    print(f"{'='*70}\n")
    
    # 씬별 클립 생성
    clips = []
    total_duration = 0
    
    for i, scene in enumerate(assets_data, 1):
        seq = scene.get("seq", i)
        print(f"   🎞️  씬 {seq} 처리 중...")
        
        try:
            # 클립 생성
            clip = create_video_clip(
                scene,
                target_width=width,
                target_height=height,
                enable_ken_burns=enable_ken_burns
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
    
    final_clip.write_videofile(
        str(output_path),
        fps=fps,
        codec='libx264',
        audio_codec='aac',
        preset='medium',
        threads=4
    )
    
    # 메모리 정리
    final_clip.close()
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
