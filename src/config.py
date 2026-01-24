"""
config.py - 중앙 설정 관리 모듈

프로젝트의 모든 설정값(환경 변수, 상수)을 한 곳에서 로드하고 관리합니다.

Usage:
    from src.config import config
    
    # API 키
    gemini_key = config.GEMINI_API_KEY
    
    # 모델 설정
    model = config.MODEL_TEXT
    
    # 해상도
    width = config.VIDEO_WIDTH
"""

import sys
import io
import os
from pathlib import Path
from dotenv import load_dotenv

# .env 파일 로드
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class Config:
    """프로젝트 설정 클래스"""
    
    # ========================================
    # API Keys (필수)
    # ========================================
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    
    # 네이버 지식인 API (Phase 1-B)
    NAVER_CLIENT_ID: str = os.getenv("NAVER_CLIENT_ID", "")
    NAVER_CLIENT_SECRET: str = os.getenv("NAVER_CLIENT_SECRET", "")
    
    # ========================================
    # AI 모델 설정 (버전 변경 시 여기서만 수정)
    # ========================================
    MODEL_TEXT: str = os.getenv("MODEL_TEXT", "gemini-2.5-pro")
    MODEL_IMAGE: str = os.getenv("MODEL_IMAGE", "gemini-2.5-flash-image")
    MODEL_TTS: str = os.getenv("MODEL_TTS", "tts-1")
    
    # ========================================
    # 영상 해상도 설정
    # ========================================
    VIDEO_WIDTH: int = int(os.getenv("VIDEO_WIDTH", "1080"))
    VIDEO_HEIGHT: int = int(os.getenv("VIDEO_HEIGHT", "1920"))
    
    # ========================================
    # 처리 임계값
    # ========================================
    MIN_SLIDES_PER_EPISODE: int = int(os.getenv("MIN_SLIDES_PER_EPISODE", "5"))
    MAX_DURATION_SECONDS: int = int(os.getenv("MAX_DURATION_SECONDS", "60"))
    
    # ========================================
    # Gemini 생성 파라미터
    # ========================================
    GEMINI_TEMPERATURE: float = float(os.getenv("GEMINI_TEMPERATURE", "0.3"))
    GEMINI_MAX_OUTPUT_TOKENS: int = int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "8192"))
    
    # ========================================
    # TTS 설정 (닥터 지니 시리즈)
    # ========================================
    TTS_VOICE: str = os.getenv("TTS_VOICE", "shimmer")  # 기본값 (고민녀 A)
    TTS_SPEED: float = float(os.getenv("TTS_SPEED", "1.0"))
    
    # ========================================
    # 이미지 생성 설정
    # ========================================
    IMAGE_ASPECT_RATIO: str = os.getenv("IMAGE_ASPECT_RATIO", "9:16")
    USE_AI_IMAGE: bool = os.getenv("USE_AI_IMAGE", "true").lower() == "true"
    
    # ========================================
    # 자막 설정 (Subtitle)
    # ========================================
    SUBTITLE_ENABLED: bool = os.getenv("SUBTITLE_ENABLED", "true").lower() == "true"
    SUBTITLE_FONT_SIZE: int = int(os.getenv("SUBTITLE_FONT_SIZE", "70"))
    SUBTITLE_COLOR: str = os.getenv("SUBTITLE_COLOR", "white")
    SUBTITLE_STROKE_COLOR: str = os.getenv("SUBTITLE_STROKE_COLOR", "black")
    SUBTITLE_STROKE_WIDTH: int = int(os.getenv("SUBTITLE_STROKE_WIDTH", "3"))
    SUBTITLE_POSITION_Y_OFFSET: float = float(os.getenv("SUBTITLE_POSITION_Y_OFFSET", "0.20"))  # 하단에서 20% 위치 (더 안전한 여백)
    SUBTITLE_MAX_CHARS_PER_LINE: int = int(os.getenv("SUBTITLE_MAX_CHARS_PER_LINE", "20"))
    FONT_PATH: str = os.getenv("FONT_PATH", "")  # 빈 문자열이면 자동 감지
    
    # ========================================
    # 디렉토리 설정
    # ========================================
    ASSETS_INPUT_DIR: str = os.getenv("ASSETS_INPUT_DIR", "assets/input")
    ASSETS_TEMP_DIR: str = os.getenv("ASSETS_TEMP_DIR", "assets/temp")
    ASSETS_OUTPUT_DIR: str = os.getenv("ASSETS_OUTPUT_DIR", "assets/output")
    
    # ========================================
    # 네이버 지식인 크롤링 설정 (Phase 1-B)
    # ========================================
    KIN_MAX_RESULTS: int = int(os.getenv("KIN_MAX_RESULTS", "1000"))
    KIN_REQUEST_DELAY: float = float(os.getenv("KIN_REQUEST_DELAY", "0.5"))
    KIN_SORT_MODE: str = os.getenv("KIN_SORT_MODE", "sim")  # sim(정확도), date(날짜), point(평점)
    
    # ========================================
    # 디버그 모드
    # ========================================
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    
    @classmethod
    def validate(cls) -> bool:
        """필수 설정값 검증"""
        errors = []
        
        if not cls.GEMINI_API_KEY:
            errors.append("GEMINI_API_KEY가 설정되지 않았습니다.")
        
        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY가 설정되지 않았습니다.")
        
        # 네이버 API 키는 선택사항 (Phase 1-B 사용 시에만 필수)
        # if not cls.NAVER_CLIENT_ID or not cls.NAVER_CLIENT_SECRET:
        #     errors.append("NAVER_CLIENT_ID 또는 NAVER_CLIENT_SECRET이 설정되지 않았습니다.")
        
        if cls.VIDEO_WIDTH <= 0 or cls.VIDEO_HEIGHT <= 0:
            errors.append(f"잘못된 해상도: {cls.VIDEO_WIDTH}x{cls.VIDEO_HEIGHT}")
        
        if cls.MIN_SLIDES_PER_EPISODE < 1:
            errors.append(f"MIN_SLIDES_PER_EPISODE는 1 이상이어야 합니다: {cls.MIN_SLIDES_PER_EPISODE}")
        
        if cls.MAX_DURATION_SECONDS < 10:
            errors.append(f"MAX_DURATION_SECONDS는 10 이상이어야 합니다: {cls.MAX_DURATION_SECONDS}")
        
        if errors:
            print("\n❌ 설정 검증 실패:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        return True
    
    @classmethod
    def print_config(cls):
        """현재 설정 출력 (디버그용)"""
        print("\n" + "="*60)
        print("📋 현재 설정")
        print("="*60)
        print(f"AI 모델:")
        print(f"  - 텍스트: {cls.MODEL_TEXT}")
        print(f"  - 이미지: {cls.MODEL_IMAGE}")
        print(f"  - TTS: {cls.MODEL_TTS}")
        print(f"\n영상 설정:")
        print(f"  - 해상도: {cls.VIDEO_WIDTH}x{cls.VIDEO_HEIGHT}")
        print(f"  - 최대 길이: {cls.MAX_DURATION_SECONDS}초")
        print(f"\n에피소드 설정:")
        print(f"  - 최소 슬라이드 수: {cls.MIN_SLIDES_PER_EPISODE}장")
        print(f"\nGemini 파라미터:")
        print(f"  - Temperature: {cls.GEMINI_TEMPERATURE}")
        print(f"  - Max Tokens: {cls.GEMINI_MAX_OUTPUT_TOKENS}")
        print(f"\nTTS 설정:")
        print(f"  - Voice: {cls.TTS_VOICE}")
        print(f"  - Speed: {cls.TTS_SPEED}")
        print(f"\n자막 설정:")
        print(f"  - 활성화: {'✅' if cls.SUBTITLE_ENABLED else '❌'}")
        print(f"  - 폰트 크기: {cls.SUBTITLE_FONT_SIZE}px")
        print(f"  - 색상: {cls.SUBTITLE_COLOR}")
        print(f"  - 테두리: {cls.SUBTITLE_STROKE_COLOR} ({cls.SUBTITLE_STROKE_WIDTH}px)")
        print(f"  - 한 줄 최대 글자 수: {cls.SUBTITLE_MAX_CHARS_PER_LINE}자")
        print(f"  - 폰트 경로: {cls.FONT_PATH if cls.FONT_PATH else '자동 감지'}")
        print(f"\nAPI 키:")
        print(f"  - Gemini: {'✅ 설정됨' if cls.GEMINI_API_KEY else '❌ 없음'}")
        print(f"  - OpenAI: {'✅ 설정됨' if cls.OPENAI_API_KEY else '❌ 없음'}")
        print(f"  - Naver: {'✅ 설정됨' if cls.NAVER_CLIENT_ID and cls.NAVER_CLIENT_SECRET else '❌ 없음 (선택)'}")
        print(f"\n네이버 지식인 설정:")
        print(f"  - 최대 수집 개수: {cls.KIN_MAX_RESULTS}개")
        print(f"  - 요청 간격: {cls.KIN_REQUEST_DELAY}초")
        print(f"  - 정렬 방식: {cls.KIN_SORT_MODE}")
        print("="*60 + "\n")


# 싱글톤 인스턴스
config = Config()


# 모듈 임포트 시 자동 검증 (선택적)
if __name__ == "__main__":
    # Windows 콘솔 UTF-8 출력 설정
    if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    
    # 직접 실행 시 설정 출력 및 검증
    config.print_config()
    
    if config.validate():
        print("✅ 모든 설정이 유효합니다!")
    else:
        print("\n❌ 설정을 확인하고 .env 파일을 수정하세요.")
        exit(1)
