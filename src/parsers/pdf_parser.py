"""
PDF Parser - PDF 파일 파서

PDF 파일에서 텍스트를 추출하여 표준 형식으로 변환합니다.
"""

from typing import List, Dict, Any
from pathlib import Path
from src.parsers.base_parser import BaseParser


class PDFParser(BaseParser):
    """PDF 파일 파서"""
    
    def __init__(self, source: str, chunk_size: int = 2000, **kwargs):
        """
        Args:
            source: PDF 파일 경로
            chunk_size: 페이지당 또는 청크당 텍스트 길이 (기본값: 2000자)
        """
        super().__init__(source, **kwargs)
        self.chunk_size = chunk_size
    
    def parse(self) -> List[Dict[str, Any]]:
        """
        PDF 파일을 파싱하여 표준 형식으로 변환합니다.
        
        Returns:
            List[Dict]: 표준 형식 데이터
            [
                {
                    "slide_id": 1,
                    "text": "페이지 텍스트...",
                    "notes": "",
                    "images": []
                }
            ]
        """
        try:
            import pdfplumber
        except ImportError:
            raise ImportError(
                "pdfplumber가 설치되지 않았습니다. "
                "다음 명령어로 설치하세요: pip install pdfplumber"
            )
        
        # PyMuPDF를 대체 방법으로 시도
        try:
            import fitz  # PyMuPDF
            use_pymupdf = True
        except ImportError:
            use_pymupdf = False
        
        file_path = Path(self.source)
        if not file_path.exists():
            raise FileNotFoundError(f"PDF 파일을 찾을 수 없습니다: {self.source}")
        
        if not file_path.suffix.lower() == '.pdf':
            raise ValueError(f"PDF 파일이 아닙니다: {self.source}")
        
        print(f"\n📄 PDF 파일 파싱 중: {file_path.name}")
        print(f"   파일 크기: {file_path.stat().st_size / 1024 / 1024:.1f} MB\n")
        
        standard_data = []
        
        # pdfplumber로 먼저 시도
        try:
            with pdfplumber.open(str(file_path)) as pdf:
                total_pages = len(pdf.pages)
                print(f"📊 총 페이지 수: {total_pages}페이지\n")
                
                for page_num, page in enumerate(pdf.pages, 1):
                    # 텍스트 추출 (여러 방법 시도)
                    text = page.extract_text()
                    
                    # extract_text()가 실패하면 extract_text_simple() 시도
                    if not text or not text.strip():
                        try:
                            # 단순 텍스트 추출 시도
                            text = page.extract_text_simple()
                        except:
                            pass
                    
                    # 그래도 실패하면 words에서 추출 시도
                    if not text or not text.strip():
                        try:
                            words = page.extract_words()
                            if words:
                                text = ' '.join([word.get('text', '') for word in words if word.get('text')])
                        except:
                            pass
                    
                    if not text or not text.strip():
                        # 텍스트가 없는 페이지는 건너뜀
                        print(f"  ⚠️  페이지 {page_num}: 텍스트 추출 실패 (이미지 기반 PDF일 수 있음)")
                        continue
                    
                    # 텍스트 정리
                    text = text.strip()
                    
                    # 긴 텍스트는 chunk_size 단위로 분할
                    if len(text) > self.chunk_size:
                        # 문장 단위로 분할 시도
                        chunks = self._split_text_into_chunks(text, self.chunk_size)
                    else:
                        chunks = [text]
                    
                    # 각 청크를 별도의 항목으로 추가
                    for chunk_idx, chunk_text in enumerate(chunks):
                        slide_id = len(standard_data) + 1
                        standard_data.append({
                            "slide_id": slide_id,
                            "text": chunk_text,
                            "notes": f"PDF 페이지 {page_num}" + (f" (청크 {chunk_idx + 1})" if len(chunks) > 1 else ""),
                            "images": []
                        })
                    
                    if page_num % 10 == 0:
                        print(f"  ✅ {page_num}/{total_pages} 페이지 처리 완료...")
        except Exception as e:
            print(f"  ⚠️  pdfplumber로 파싱 실패: {e}")
        
        # pdfplumber로 실패했고 PyMuPDF가 있으면 시도
        if not standard_data and use_pymupdf:
            print("\n📄 PyMuPDF로 재시도 중...\n")
            try:
                doc = fitz.open(str(file_path))
                total_pages = len(doc)
                print(f"📊 총 페이지 수: {total_pages}페이지\n")
                
                for page_num in range(total_pages):
                    page = doc[page_num]
                    text = page.get_text()
                    
                    if not text or not text.strip():
                        print(f"  ⚠️  페이지 {page_num + 1}: 텍스트 추출 실패")
                        continue
                    
                    text = text.strip()
                    
                    # 긴 텍스트는 chunk_size 단위로 분할
                    if len(text) > self.chunk_size:
                        chunks = self._split_text_into_chunks(text, self.chunk_size)
                    else:
                        chunks = [text]
                    
                    # 각 청크를 별도의 항목으로 추가
                    for chunk_idx, chunk_text in enumerate(chunks):
                        slide_id = len(standard_data) + 1
                        standard_data.append({
                            "slide_id": slide_id,
                            "text": chunk_text,
                            "notes": f"PDF 페이지 {page_num + 1}" + (f" (청크 {chunk_idx + 1})" if len(chunks) > 1 else ""),
                            "images": []
                        })
                    
                    if (page_num + 1) % 10 == 0:
                        print(f"  ✅ {page_num + 1}/{total_pages} 페이지 처리 완료...")
                
                doc.close()
            except Exception as e:
                print(f"  ⚠️  PyMuPDF로 파싱 실패: {e}")
        
        if standard_data:
            print(f"\n✅ PDF 파싱 완료: {len(standard_data)}개 항목 생성\n")
        
        if not standard_data:
            print("\n⚠️  경고: PDF에서 텍스트를 추출할 수 없습니다.")
            print("   이 파일은 이미지 기반 PDF이거나 스캔된 PDF일 수 있습니다.")
            print("   OCR(광학 문자 인식)이 필요할 수 있습니다.")
            print("   추천: PyMuPDF(fitz) 또는 Tesseract OCR 사용\n")
            # 빈 데이터 대신 경고만 출력하고 빈 리스트 반환
            return []
        
        return standard_data
    
    def _split_text_into_chunks(self, text: str, chunk_size: int) -> List[str]:
        """
        텍스트를 청크 단위로 분할합니다.
        
        Args:
            text: 분할할 텍스트
            chunk_size: 청크 크기
        
        Returns:
            List[str]: 분할된 텍스트 청크 리스트
        """
        chunks = []
        
        # 문장 단위로 분할 시도 (마침표, 줄바꿈 기준)
        sentences = []
        current_sentence = ""
        
        for char in text:
            current_sentence += char
            if char in ['.', '!', '?', '\n']:
                sentences.append(current_sentence.strip())
                current_sentence = ""
        
        if current_sentence.strip():
            sentences.append(current_sentence.strip())
        
        # 문장들을 청크 크기에 맞게 묶기
        current_chunk = ""
        for sentence in sentences:
            if len(current_chunk) + len(sentence) + 1 <= chunk_size:
                current_chunk += (sentence + " " if current_chunk else sentence)
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks if chunks else [text]
    
    def get_parser_type(self) -> str:
        return "pdf"
    
    def get_source_name(self) -> str:
        return Path(self.source).stem
