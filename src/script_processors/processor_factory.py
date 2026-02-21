"""
Script Processor Factory - 대본 생성 프로세서 팩토리

컨셉과 소스 타입에 따라 적절한 프로세서를 선택합니다.
"""

from typing import List, Dict, Optional
from src.script_processors.base_processor import BaseScriptProcessor
from src.script_processors.doctor_genie_processor import DoctorGenieScriptProcessor
from src.script_processors.default_processor import DefaultScriptProcessor


def detect_source_type(content_data: List[Dict]) -> Optional[str]:
    """
    콘텐츠 데이터의 소스 타입을 감지합니다.
    
    Args:
        content_data: 입력 콘텐츠 데이터
    
    Returns:
        Optional[str]: 소스 타입 ('kin', 'pptx' 등) 또는 None
    """
    if not content_data:
        return None
    
    # 지식인 데이터 감지: notes에 "질문:"과 "답변:"이 있는지 확인
    if any('질문:' in item.get('notes', '') and '답변:' in item.get('notes', '') 
           for item in content_data):
        return 'kin'
    
    # PPTX 데이터 감지: images 필드가 있는지 확인
    if any(item.get('images') for item in content_data):
        return 'pptx'
    
    return None


def get_processor_for_concept(concept_id: str) -> str:
    """
    컨셉에 따라 사용할 프로세서 이름을 반환합니다.
    
    주의: 이 함수는 하위 호환성을 위해 유지되지만,
    컨셉 JSON의 script_processor 필드를 우선 사용합니다.
    
    Args:
        concept_id: 컨셉 ID
    
    Returns:
        str: 프로세서 이름 ('kin_processor', 'default' 등)
    """
    # 기본값: default 프로세서
    # 컨셉 JSON에 script_processor가 없을 때만 사용
    return 'default'


class ScriptProcessorFactory:
    """대본 생성 프로세서 팩토리"""
    
    _processors: Dict[str, BaseScriptProcessor] = {}
    
    @classmethod
    def create_processor(
        cls,
        concept,
        content_data: Optional[List[Dict]] = None,
        source_type: Optional[str] = None
    ) -> BaseScriptProcessor:
        """
        컨셉에 따라 적절한 프로세서를 생성합니다.
        
        프로세서 선택 우선순위:
        1. 컨셉 JSON의 script_processor 필드 (최우선)
        2. 컨셉별 기본 프로세서 매핑
        3. 기본값: default 프로세서
        
        Args:
            concept: 선택된 컨셉
            content_data: 입력 콘텐츠 데이터 (현재 미사용, 하위 호환성)
            source_type: 소스 타입 (현재 미사용, 하위 호환성)
        
        Returns:
            BaseScriptProcessor: 생성된 프로세서 인스턴스
        """
        # 컨셉의 script_processor 설정 확인 (최우선)
        concept_processor = getattr(concept, 'script_processor', None)
        
        # 프로세서 선택
        if concept_processor:
            # 컨셉 JSON에 명시적으로 설정된 경우
            processor_name = concept_processor
        else:
            # 컨셉별 기본 프로세서 매핑 사용
            processor_name = get_processor_for_concept(concept.concept_id)
        
        # 프로세서 인스턴스 생성 (싱글톤 패턴)
        if processor_name not in cls._processors:
            cls._processors[processor_name] = cls._create_processor_instance(processor_name)
        
        return cls._processors[processor_name]
    
    @classmethod
    def _create_processor_instance(cls, processor_name: str) -> BaseScriptProcessor:
        """프로세서 인스턴스 생성"""
        if processor_name == 'doctor_genie_processor':
            return DoctorGenieScriptProcessor()
        elif processor_name == 'default':
            return DefaultScriptProcessor()
        else:
            raise ValueError(f"알 수 없는 프로세서: {processor_name}")
