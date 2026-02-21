"""
Doctor Genie Script Processor - 닥터지니 컨셉 전용 대본 생성 프로세서

kin_processor를 사용하여 닥터지니 컨셉의 30초 초압축 대본을 생성합니다.
"""

from typing import List, Dict, Optional
from src.script_processors.base_processor import BaseScriptProcessor


class DoctorGenieScriptProcessor(BaseScriptProcessor):
    """닥터지니 컨셉 전용 대본 생성 프로세서"""
    
    def generate(
        self,
        content_data: List[Dict],
        concept,
        episode_title: Optional[str] = None,
        **kwargs
    ) -> List[Dict]:
        """
        지식인 데이터를 kin_processor를 사용하여 닥터지니 컨셉 대본으로 변환합니다.
        
        Args:
            content_data: 표준 형식 데이터
            concept: 선택된 컨셉
            episode_title: 에피소드 제목
        
        Returns:
            List[Dict]: 생성된 대본
        """
        from src.kin_processor import process_kin_to_script
        
        print("\n" + "-" * 70)
        print(f"🎭 {concept.name} → doctor_genie_processor 사용")
        print("-" * 70 + "\n")
        
        # 표준 형식 → 지식인 형식 변환
        kin_data = self._convert_to_kin_format(content_data)
        
        if not kin_data:
            raise ValueError("지식인 데이터 형식으로 변환할 수 없습니다.")
        
        # kin_processor 사용
        script_data = process_kin_to_script(
            kin_data=kin_data,
            episode_title=episode_title or "의학 상담소",
            target_audience="일반 대중"
        )
        
        # 표준 형식으로 정규화
        return self.normalize_script(script_data)
    
    def _convert_to_kin_format(self, content_data: List[Dict]) -> List[Dict]:
        """
        표준 형식 데이터를 지식인 형식으로 변환합니다.
        
        Args:
            content_data: 표준 형식 데이터
        
        Returns:
            List[Dict]: 지식인 형식 데이터
        """
        kin_data = []
        
        for item in content_data:
            # notes에서 질문/답변 추출
            notes = item.get('notes', '')
            if '질문:' in notes and '답변:' in notes:
                parts = notes.split('답변:')
                question = parts[0].replace('질문:', '').strip()
                answer = parts[1].strip() if len(parts) > 1 else ''
                
                kin_data.append({
                    "title": item.get('text', ''),
                    "question": question,
                    "answer": answer,
                    "link": ""  # URL 정보는 없을 수 있음
                })
        
        return kin_data
    
    def get_processor_name(self) -> str:
        return "doctor_genie_processor"
