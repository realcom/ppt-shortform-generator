"""
Script Processors - 컨셉별 대본 생성 프로세서

각 프로세서는 컨셉과 소스 타입에 따라 적절한 대본 생성 방식을 제공합니다.
"""

from src.script_processors.base_processor import BaseScriptProcessor
from src.script_processors.doctor_genie_processor import DoctorGenieScriptProcessor
from src.script_processors.default_processor import DefaultScriptProcessor
from src.script_processors.processor_factory import ScriptProcessorFactory, detect_source_type

__all__ = [
    'BaseScriptProcessor',
    'DoctorGenieScriptProcessor',
    'DefaultScriptProcessor',
    'ScriptProcessorFactory',
    'detect_source_type',
]
