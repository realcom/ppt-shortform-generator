"""
PPTX Parser - PPTX 파일 파서

PPTX 파일에서 텍스트, 노트, 이미지를 추출합니다.
"""

from typing import List, Dict, Any
from pathlib import Path
from src.parsers.base_parser import BaseParser
from src.slides_parser import parse_pptx


class PPTXParser(BaseParser):
    """PPTX 파일 파서"""
    
    def __init__(self, source: str, extract_images: bool = True, images_output_dir: str = "assets/temp/images", **kwargs):
        """
        Args:
            source: PPTX 파일 경로
            extract_images: 이미지 추출 여부
            images_output_dir: 이미지 저장 디렉토리
        """
        super().__init__(source, **kwargs)
        self.extract_images = extract_images
        self.images_output_dir = images_output_dir
    
    def parse(self) -> List[Dict[str, Any]]:
        """PPTX 파일을 파싱합니다."""
        # 파일 경로 검증
        file_path = Path(self.source)
        if not file_path.exists():
            raise FileNotFoundError(f"PPTX 파일을 찾을 수 없습니다: {self.source}")
        
        # 기존 slides_parser 사용
        data = parse_pptx(
            str(self.source),
            extract_imgs=self.extract_images,
            images_output_dir=self.images_output_dir
        )
        
        # 표준 형식으로 변환 (이미 표준 형식이지만 확실히)
        standard_data = []
        for item in data:
            standard_data.append({
                "slide_id": item.get("slide_id", 0),
                "text": item.get("text", ""),
                "notes": item.get("notes", ""),
                "images": item.get("images", [])
            })
        
        return standard_data
    
    def get_parser_type(self) -> str:
        return "pptx"
    
    def get_source_name(self) -> str:
        return Path(self.source).stem
