"""
Concept - 컨셉 관리 모듈

다양한 영상 컨셉(캐릭터, 톤, 비주얼 스타일 등)을 정의하고 관리합니다.
"""

from typing import Dict, List, Optional, Any
from pathlib import Path
import json


class Concept:
    """영상 컨셉 클래스"""
    
    def __init__(
        self,
        concept_id: str,
        name: str,
        description: str,
        characters: List[Dict[str, Any]],
        tone: str,
        visual_style: str,
        script_template: str,
        tts_settings: Dict[str, Any],
        image_style_prompt: str,
        master_images: Dict[str, str],
        script_processor: Optional[str] = None
    ):
        """
        Args:
            concept_id: 컨셉 고유 ID
            name: 컨셉 이름
            description: 컨셉 설명
            characters: 캐릭터 리스트
            tone: 톤앤매너 설명
            visual_style: 비주얼 스타일 설명
            script_template: 대본 생성 프롬프트 템플릿
            tts_settings: TTS 설정 (voice, speed 등)
            image_style_prompt: 이미지 생성 스타일 프롬프트
            master_images: 캐릭터별 마스터 이미지 경로
            script_processor: 사용할 스크립트 프로세서 이름 (선택적)
        """
        self.concept_id = concept_id
        self.name = name
        self.description = description
        self.characters = characters
        self.tone = tone
        self.visual_style = visual_style
        self.script_template = script_template
        self.tts_settings = tts_settings
        self.image_style_prompt = image_style_prompt
        self.master_images = master_images
        self.script_processor = script_processor  # 명시적 프로세서 지정
    
    def get_character_voice(self, character_id: str) -> str:
        """캐릭터 ID에 해당하는 TTS 음성을 반환합니다."""
        for char in self.characters:
            if char.get('id') == character_id:
                return char.get('voice', self.tts_settings.get('default_voice', 'alloy'))
        return self.tts_settings.get('default_voice', 'alloy')
    
    def get_master_image_path(self, character_id: str) -> Optional[Path]:
        """캐릭터 ID에 해당하는 마스터 이미지 경로를 반환합니다."""
        image_path = self.master_images.get(character_id)
        if image_path:
            return Path(image_path) if Path(image_path).exists() else None
        return None
    
    def build_script_prompt(self, content_data: List[Dict[str, Any]], **kwargs) -> str:
        """
        컨셉에 맞는 대본 생성 프롬프트를 생성합니다.
        
        Args:
            content_data: 입력 콘텐츠 데이터
            **kwargs: 추가 파라미터 (episode_title, target_audience 등)
        """
        # 콘텐츠 데이터를 텍스트로 변환
        content_text = self._format_content_data(content_data)
        
        # 프롬프트 템플릿에 값 삽입
        prompt = self.script_template.format(
            content=content_text,
            tone=self.tone,
            visual_style=self.visual_style,
            characters=self._format_characters(),
            **kwargs
        )
        
        return prompt
    
    def _format_content_data(self, content_data: List[Dict[str, Any]]) -> str:
        """콘텐츠 데이터를 프롬프트에 사용할 형식으로 변환합니다."""
        formatted = []
        for item in content_data:
            slide_id = item.get('slide_id', 0)
            text = item.get('text', '').strip()
            notes = item.get('notes', '').strip()
            
            slide_text = f"[슬라이드 {slide_id}]"
            if text:
                slide_text += f"\n본문: {text}"
            if notes:
                slide_text += f"\n노트: {notes}"
            
            formatted.append(slide_text)
        
        return "\n\n".join(formatted)
    
    def _format_characters(self) -> str:
        """캐릭터 정보를 프롬프트 형식으로 변환합니다."""
        char_texts = []
        for char in self.characters:
            char_id = char.get('id', '')
            name = char.get('name', '')
            description = char.get('description', '')
            voice = char.get('voice', 'alloy')
            
            char_text = f"## {char_id} ({name})\n- 설명: {description}\n- TTS: {voice}"
            char_texts.append(char_text)
        
        return "\n\n".join(char_texts)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Concept':
        """딕셔너리에서 Concept 인스턴스를 생성합니다."""
        return cls(
            concept_id=data['concept_id'],
            name=data['name'],
            description=data['description'],
            characters=data.get('characters', []),
            tone=data.get('tone', ''),
            visual_style=data.get('visual_style', ''),
            script_template=data.get('script_template', ''),
            tts_settings=data.get('tts_settings', {}),
            image_style_prompt=data.get('image_style_prompt', ''),
            master_images=data.get('master_images', {}),
            script_processor=data.get('script_processor')  # 선택적 필드
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Concept 인스턴스를 딕셔너리로 변환합니다."""
        result = {
            'concept_id': self.concept_id,
            'name': self.name,
            'description': self.description,
            'characters': self.characters,
            'tone': self.tone,
            'visual_style': self.visual_style,
            'script_template': self.script_template,
            'tts_settings': self.tts_settings,
            'image_style_prompt': self.image_style_prompt,
            'master_images': self.master_images
        }
        # script_processor는 선택적이므로 None이 아닐 때만 추가
        if self.script_processor:
            result['script_processor'] = self.script_processor
        return result


class ConceptManager:
    """컨셉 관리자"""
    
    def __init__(self, concepts_dir: Path = Path("assets/concepts")):
        """
        Args:
            concepts_dir: 컨셉 정의 파일이 있는 디렉토리
        """
        self.concepts_dir = Path(concepts_dir)
        self.concepts_dir.mkdir(parents=True, exist_ok=True)
        self._concepts: Dict[str, Concept] = {}
        self._load_concepts()
    
    def _load_concepts(self):
        """컨셉 정의 파일들을 로드합니다."""
        concept_files = list(self.concepts_dir.glob("*.json"))
        
        for concept_file in concept_files:
            try:
                with open(concept_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    concept = Concept.from_dict(data)
                    self._concepts[concept.concept_id] = concept
            except Exception as e:
                print(f"⚠️  컨셉 파일 로드 실패 ({concept_file.name}): {e}")
    
    def get_concept(self, concept_id: str) -> Optional[Concept]:
        """컨셉 ID로 Concept 인스턴스를 가져옵니다."""
        return self._concepts.get(concept_id)
    
    def list_concepts(self) -> List[Concept]:
        """모든 컨셉 리스트를 반환합니다."""
        return list(self._concepts.values())
    
    def add_concept(self, concept: Concept):
        """새 컨셉을 추가하고 파일로 저장합니다."""
        self._concepts[concept.concept_id] = concept
        
        # 파일로 저장
        concept_file = self.concepts_dir / f"{concept.concept_id}.json"
        with open(concept_file, 'w', encoding='utf-8') as f:
            json.dump(concept.to_dict(), f, ensure_ascii=False, indent=2)
    
    def reload(self):
        """컨셉 파일들을 다시 로드합니다."""
        self._concepts.clear()
        self._load_concepts()
