"""
Parser Factory - 파서 팩토리

입력 소스 타입에 따라 적절한 파서를 생성합니다.
"""

from typing import Optional
from pathlib import Path
from src.parsers.base_parser import BaseParser
from src.parsers.pptx_parser import PPTXParser
from src.parsers.pdf_parser import PDFParser
from src.parsers.web_parser import WebParser
from src.parsers.kin_parser import KinParser


def create_parser(
    source_type: str,
    source: str,
    **kwargs
) -> BaseParser:
    """
    소스 타입에 따라 적절한 파서를 생성합니다.
    
    Args:
        source_type: 소스 타입 ('pptx', 'pdf', 'web', 'kin', 'json')
        source: 소스 경로 (파일 경로, URL, 검색어 등)
        **kwargs: 파서별 추가 옵션
    
    Returns:
        BaseParser: 생성된 파서 인스턴스
    
    Example:
        >>> parser = create_parser('pptx', 'assets/input/medical.pptx')
        >>> data = parser.parse()
    """
    # 'web' 타입인 경우 URL 패턴에 따라 적절한 파서 선택
    if source_type == 'web':
        source_type = _detect_web_parser_type(source)
    
    parser_map = {
        'pptx': PPTXParser,
        'pdf': PDFParser,
        'kin': KinParser,
        # WebParser는 추상 클래스이므로 직접 사용하지 않음
    }
    
    if source_type not in parser_map:
        raise ValueError(
            f"지원하지 않는 소스 타입: {source_type}\n"
            f"지원 타입: {', '.join(parser_map.keys())}"
        )
    
    return parser_map[source_type](source, **kwargs)


def _detect_web_parser_type(source: str) -> str:
    """
    웹 소스의 URL 패턴을 분석하여 적절한 파서 타입을 감지합니다.
    
    Args:
        source: URL 또는 검색어
    
    Returns:
        str: 파서 타입 ('kin' 등)
    """
    # URL 패턴 매핑
    WEB_PARSER_PATTERNS = {
        'kin.naver.com': 'kin',
        'm.kin.naver.com': 'kin',
        # 추가 패턴을 여기에 등록
    }
    
    # URL인지 검색어인지 확인
    if source.startswith('http://') or source.startswith('https://'):
        # URL인 경우 패턴 매칭
        for pattern, parser_type in WEB_PARSER_PATTERNS.items():
            if pattern in source:
                return parser_type
        # 매칭되지 않으면 기본값 (향후 범용 웹 파서 추가 가능)
        raise ValueError(
            f"지원하지 않는 웹 사이트: {source}\n"
            f"지원 패턴: {', '.join(WEB_PARSER_PATTERNS.keys())}"
        )
    else:
        # 검색어인 경우 (지식인 기본값)
        return 'kin'


def detect_source_type(source: str) -> str:
    """
    소스 경로를 분석하여 소스 타입을 자동 감지합니다.
    
    Args:
        source: 소스 경로
    
    Returns:
        str: 감지된 소스 타입
    """
    source_lower = source.lower()
    
    # 파일 확장자 확인
    if source_lower.endswith('.pptx') or source_lower.endswith('.ppt'):
        return 'pptx'
    elif source_lower.endswith('.pdf'):
        return 'pdf'
    elif source_lower.endswith('.json'):
        return 'json'
    # URL 확인
    elif source.startswith('http://') or source.startswith('https://'):
        # URL 패턴 확인
        if 'kin.naver.com' in source:
            return 'kin'
        else:
            return 'web'
    # 검색어 (기본값: 지식인)
    else:
        return 'kin'
