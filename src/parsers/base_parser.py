"""
Base Parser - 파서 추상 기본 클래스

모든 파서는 이 클래스를 상속받아 표준 형식으로 데이터를 변환합니다.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pathlib import Path


class BaseParser(ABC):
    """파서 추상 기본 클래스"""
    
    def __init__(self, source: str, **kwargs):
        """
        Args:
            source: 소스 경로 (파일 경로, URL 등)
            **kwargs: 파서별 추가 옵션
        """
        self.source = source
        self.kwargs = kwargs
    
    @abstractmethod
    def parse(self) -> List[Dict[str, Any]]:
        """
        소스를 파싱하여 표준 형식의 데이터로 변환합니다.
        
        Returns:
            List[Dict]: 표준화된 데이터
            [
                {
                    "slide_id": 1,
                    "text": "본문 텍스트",
                    "notes": "발표자 노트",
                    "images": ["path/to/image.png"]
                }
            ]
        """
        pass
    
    @abstractmethod
    def get_parser_type(self) -> str:
        """파서 타입 반환 (예: 'pptx', 'pdf', 'web')"""
        pass
    
    @abstractmethod
    def get_source_name(self) -> str:
        """소스 이름 반환 (파일명, URL 등)"""
        pass
    
    def validate_output(self, data: List[Dict[str, Any]]) -> bool:
        """
        파싱 결과의 유효성을 검증합니다.
        
        Args:
            data: 파싱된 데이터
        
        Returns:
            bool: 유효하면 True
        """
        if not isinstance(data, list):
            return False
        
        required_fields = ["slide_id", "text", "notes", "images"]
        
        for item in data:
            if not isinstance(item, dict):
                return False
            
            for field in required_fields:
                if field not in item:
                    return False
        
        return True
