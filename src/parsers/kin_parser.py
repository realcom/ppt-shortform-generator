"""
Kin Parser - 네이버 지식인 전용 파서

기존 kin_collector와 kin_processor를 활용하여 지식인 데이터를 파싱합니다.
WebParser를 상속받아 웹 파싱의 공통 기능을 활용합니다.
"""

from typing import List, Dict, Any, Optional
from pathlib import Path
from src.parsers.web_parser import WebParser
from src.kin_collector import collect_kin_data


class KinParser(WebParser):
    """네이버 지식인 전용 파서 (WebParser 상속)"""
    
    def __init__(
        self,
        source: str,
        max_results: int = 1000,
        output_path: Optional[str] = None,
        **kwargs
    ):
        """
        Args:
            source: 검색어 또는 URL
            max_results: 최대 수집 개수
            output_path: 수집 데이터 저장 경로 (선택)
        """
        super().__init__(source, **kwargs)
        self.max_results = max_results
        self.output_path = output_path
    
    def parse(self) -> List[Dict[str, Any]]:
        """지식인 데이터를 수집하고 표준 형식으로 변환합니다."""
        # URL인지 검색어인지 확인
        is_url = self.is_url
        
        # 출력 경로 설정
        if not self.output_path:
            output_dir = Path("assets/temp/kin_collection")
            output_dir.mkdir(parents=True, exist_ok=True)
            
            if is_url:
                # URL인 경우 파일명 생성
                from urllib.parse import urlparse, parse_qs
                parsed = urlparse(self.source)
                query_params = parse_qs(parsed.query)
                doc_id = query_params.get('docId', ['unknown'])[0]
                self.output_path = str(output_dir / f"kin_url_{doc_id}.json")
            else:
                # 검색어인 경우
                query = self._extract_query()
                self.output_path = str(output_dir / f"kin_{query}_{self.max_results}.json")
        
        # 기존 kin_collector 사용
        if is_url:
            print(f"\n📡 네이버 지식인 URL 크롤링 중...")
            print(f"   URL: {self.source}\n")
        else:
            query = self._extract_query()
            print(f"\n📡 네이버 지식인 데이터 수집 중...")
            print(f"   검색어: {query}")
            print(f"   최대 개수: {self.max_results}\n")
        
        kin_data = collect_kin_data(
            query=self.source,  # URL 또는 검색어
            max_results=self.max_results,
            output_path=self.output_path
        )
        
        # 표준 형식으로 변환
        standard_data = []
        for idx, item in enumerate(kin_data, 1):
            if item:  # None 체크 (크롤링 실패 시)
                # title이 없으면 question의 첫 줄을 title로 사용
                title = item.get("title", "")
                if not title:
                    question = item.get("question", "")
                    if question:
                        # 질문의 첫 줄을 title로 사용
                        title = question.split('\n')[0][:100]  # 최대 100자
                
                standard_data.append({
                    "slide_id": idx,
                    "text": title,
                    "notes": f"질문: {item.get('question', '')}\n답변: {item.get('answer', '')}",
                    "images": []
                })
        
        if not standard_data:
            raise ValueError("수집된 데이터가 없습니다. URL이 유효한지 확인하세요.")
        
        print(f"✅ 수집 완료: {len(standard_data)}개 항목\n")
        
        return standard_data
    
    def _extract_query(self) -> str:
        """
        소스에서 검색어를 추출합니다.
        
        Returns:
            str: 검색어
        """
        # URL인 경우 처리 (향후 확장)
        if self.source.startswith('http://') or self.source.startswith('https://'):
            # URL에서 검색어 추출 로직 (필요시 구현)
            # 현재는 URL 전체를 검색어로 사용
            return self.source
        else:
            # 검색어인 경우
            return self.source
    
    def get_parser_type(self) -> str:
        return "kin"
    
    def get_source_name(self) -> str:
        """소스 이름 반환 (WebParser의 메서드를 오버라이드)"""
        query = self._extract_query()
        # 파일명으로 사용할 수 있도록 정리
        safe_name = "".join(c if c.isalnum() or c in [' ', '_'] else '_' for c in query)
        safe_name = safe_name.strip().replace(' ', '_')[:30]
        return f"kin_{safe_name}"
