"""
Web Parser - 웹 크롤링 파서 (추상 클래스)

웹 파싱의 공통 기능을 제공하는 추상 기본 클래스입니다.
구체적인 웹 파서(KinParser 등)는 이 클래스를 상속받아 구현합니다.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pathlib import Path
from urllib.parse import urlparse
from src.parsers.base_parser import BaseParser


class WebParser(BaseParser, ABC):
    """웹 크롤링 파서 추상 클래스"""
    
    def __init__(self, source: str, **kwargs):
        """
        Args:
            source: URL 또는 검색어
            **kwargs: 파서별 추가 옵션
        """
        super().__init__(source, **kwargs)
        self.is_url = self._is_url(source)
        self.parsed_url = urlparse(source) if self.is_url else None
    
    def _is_url(self, source: str) -> bool:
        """소스가 URL인지 확인합니다."""
        return source.startswith('http://') or source.startswith('https://')
    
    def _extract_domain(self) -> Optional[str]:
        """URL에서 도메인을 추출합니다."""
        if self.parsed_url:
            return self.parsed_url.netloc
        return None
    
    def get_source_name(self) -> str:
        """소스 이름 반환 (도메인 또는 검색어)"""
        if self.is_url:
            domain = self._extract_domain()
            return domain.replace('.', '_') if domain else 'web_source'
        else:
            # 검색어인 경우
            safe_name = "".join(c if c.isalnum() or c in [' ', '_'] else '_' for c in self.source)
            safe_name = safe_name.strip().replace(' ', '_')[:30]
            return f"web_{safe_name}"
    
    @abstractmethod
    def parse(self) -> List[Dict[str, Any]]:
        """
        웹 콘텐츠를 파싱합니다.
        하위 클래스에서 구현해야 합니다.
        """
        pass
    
    @abstractmethod
    def get_parser_type(self) -> str:
        """파서 타입 반환 (하위 클래스에서 구현)"""
        pass
