"""
Parsers - 다양한 형식의 입력 소스를 파싱하는 모듈

각 파서는 표준 형식의 데이터로 변환합니다:
[
    {
        "slide_id": 1,
        "text": "...",
        "notes": "...",
        "images": ["path/to/image.png"]
    }
]
"""

# Lazy import를 사용하여 필요한 파서만 로드
# 모든 파서를 한 번에 import하면 의존성 문제가 발생할 수 있음

__all__ = [
    'BaseParser',
    'PPTXParser',
    'PDFParser',
    'WebParser',
    'KinParser',
]

# 실제 import는 필요할 때만 수행
def __getattr__(name):
    """Lazy import for parsers"""
    if name == 'BaseParser':
        from src.parsers.base_parser import BaseParser
        return BaseParser
    elif name == 'PPTXParser':
        from src.parsers.pptx_parser import PPTXParser
        return PPTXParser
    elif name == 'PDFParser':
        from src.parsers.pdf_parser import PDFParser
        return PDFParser
    elif name == 'WebParser':
        from src.parsers.web_parser import WebParser
        return WebParser
    elif name == 'KinParser':
        from src.parsers.kin_parser import KinParser
        return KinParser
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
