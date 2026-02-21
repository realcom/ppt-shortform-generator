"""
Base Script Processor - 대본 생성 프로세서 추상 클래스

모든 대본 생성 프로세서는 이 클래스를 상속받습니다.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional


class BaseScriptProcessor(ABC):
    """대본 생성 프로세서 추상 클래스"""
    
    @abstractmethod
    def generate(
        self,
        content_data: List[Dict],
        concept,
        episode_title: Optional[str] = None,
        **kwargs
    ) -> List[Dict]:
        """
        대본을 생성합니다.
        
        Args:
            content_data: 입력 콘텐츠 데이터
            concept: 선택된 컨셉
            episode_title: 에피소드 제목
            **kwargs: 추가 옵션
        
        Returns:
            List[Dict]: 생성된 대본
        """
        pass
    
    @abstractmethod
    def get_processor_name(self) -> str:
        """프로세서 이름 반환"""
        pass
    
    def normalize_script(self, script_data: List[Dict]) -> List[Dict]:
        """
        대본을 표준 형식으로 정규화합니다.
        
        Args:
            script_data: 원본 대본 데이터
        
        Returns:
            List[Dict]: 정규화된 대본
        """
        normalized = []
        for scene in script_data:
            normalized_scene = {
                "seq": scene.get("scene_seq", scene.get("seq", 1)),
                "duration": scene.get("duration", 5),
                "narration": scene.get("narration", ""),
                "visual_prompt": scene.get("visual_prompt", ""),
                "ref_slide_id": scene.get("ref_slide_id", scene.get("ref_source", 1))
            }
            normalized.append(normalized_scene)
        return normalized
