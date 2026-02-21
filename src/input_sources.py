"""
Input Sources - 입력 소스 추상화 모듈

전처리된 JSON 파일을 읽어서 표준 형식의 데이터로 변환합니다.
"""

from typing import List, Dict, Any, Optional
from pathlib import Path
import json


class JSONInputSource:
    """JSON 파일 입력 소스 (전처리된 데이터)"""
    
    def __init__(self, source_path: str, **kwargs):
        """
        Args:
            source_path: JSON 파일 경로
            **kwargs: 추가 옵션 (사용 안 함)
        """
        self.source_path = source_path
        self.kwargs = kwargs
    
    def load(self) -> List[Dict[str, Any]]:
        """
        JSON 파일을 로드하여 표준 형식의 데이터로 변환합니다.
        
        Returns:
            List[Dict]: 표준화된 데이터
            [
                {
                    "slide_id": 1,
                    "text": "...",
                    "notes": "...",
                    "images": ["path/to/image.png"]
                }
            ]
        """
        file_path = Path(self.source_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"JSON 파일을 찾을 수 없습니다: {self.source_path}")
        
        # JSON 파일 로드
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 표준 형식으로 변환
        if isinstance(data, list):
            # 이미 리스트인 경우
            standard_data = []
            for idx, item in enumerate(data, 1):
                if isinstance(item, dict):
                    standard_data.append({
                        "slide_id": item.get("slide_id", idx),
                        "text": item.get("text", ""),
                        "notes": item.get("notes", ""),
                        "images": item.get("images", [])
                    })
            return standard_data
        elif isinstance(data, dict):
            # 딕셔너리인 경우 (예: 지식인 데이터 형식)
            return self._convert_from_dict(data)
        else:
            raise ValueError(f"지원하지 않는 JSON 형식: {type(data)}")
    
    def _convert_from_dict(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        딕셔너리 형식의 데이터를 표준 형식으로 변환합니다.
        
        Args:
            data: 딕셔너리 형식의 데이터
        
        Returns:
            List[Dict]: 표준 형식 데이터
        """
        # 지식인 데이터 형식인 경우
        if 'items' in data or 'questions' in data:
            items = data.get('items', data.get('questions', []))
            standard_data = []
            for idx, item in enumerate(items, 1):
                standard_data.append({
                    "slide_id": idx,
                    "text": item.get("title", ""),
                    "notes": f"질문: {item.get('question', '')}\n답변: {item.get('answer', '')}",
                    "images": []
                })
            return standard_data
        
        # 기타 딕셔너리 형식
        raise ValueError(f"지원하지 않는 딕셔너리 형식: {list(data.keys())}")
    
    def get_source_type(self) -> str:
        return "json"
    
    def get_source_name(self) -> str:
        return Path(self.source_path).stem


def create_input_source(source_path: str) -> JSONInputSource:
    """
    JSON 파일 입력 소스를 생성합니다.
    
    Args:
        source_path: JSON 파일 경로
    
    Returns:
        JSONInputSource: 생성된 입력 소스 인스턴스
    
    Example:
        >>> source = create_input_source('assets/temp/parsed_data.json')
        >>> data = source.load()
    """
    return JSONInputSource(source_path)
