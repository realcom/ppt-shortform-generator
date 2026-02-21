"""
Default Script Processor - 기본 대본 생성 프로세서

컨셉의 프롬프트 템플릿을 사용하여 Gemini API로 대본을 생성합니다.
"""

import json
import re
from typing import List, Dict, Optional
import google.generativeai as genai

from src.script_processors.base_processor import BaseScriptProcessor
from src import config


class DefaultScriptProcessor(BaseScriptProcessor):
    """기본 대본 생성 프로세서 (컨셉 프롬프트 사용)"""
    
    def generate(
        self,
        content_data: List[Dict],
        concept,
        episode_title: Optional[str] = None,
        **kwargs
    ) -> List[Dict]:
        """
        컨셉의 프롬프트 템플릿을 사용하여 대본을 생성합니다.
        
        Args:
            content_data: 입력 콘텐츠 데이터
            concept: 선택된 컨셉
            episode_title: 에피소드 제목
        
        Returns:
            List[Dict]: 생성된 대본
        """
        # Gemini API 설정
        genai.configure(api_key=config.GEMINI_API_KEY)
        
        # 프롬프트 생성
        prompt = concept.build_script_prompt(
            content_data,
            episode_title=episode_title or "의학 정보",
            target_audience="일반 대중"
        )
        
        # Gemini 호출
        print("\n" + "-" * 70)
        print("🤖 Gemini API 호출 (대본 생성)")
        print("-" * 70)
        print(f"📡 모델: {config.MODEL_TEXT}")
        print(f"🎨 컨셉: {concept.name}")
        print("-" * 70)
        print("📤 API 요청 전송 중... (30초~1분 소요)\n")
        
        model = genai.GenerativeModel(config.MODEL_TEXT)
        response = model.generate_content(prompt)
        
        # JSON 파싱
        response_text = response.text
        
        # 마크다운 코드 블록 제거
        cleaned_json = re.sub(r'^```(?:json)?\s*\n', '', response_text.strip(), flags=re.MULTILINE)
        cleaned_json = re.sub(r'\n```\s*$', '', cleaned_json.strip(), flags=re.MULTILINE)
        
        script_data = json.loads(cleaned_json)
        
        if not isinstance(script_data, list):
            raise ValueError(f"응답이 배열 형식이 아닙니다: {type(script_data)}")
        
        # 표준 형식으로 정규화
        return self.normalize_script(script_data)
    
    def get_processor_name(self) -> str:
        return "default"
