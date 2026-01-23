"""
kin_processor.py - 네이버 지식인 데이터 대본화 모듈 (Phase 2-B)

수집된 네이버 지식인 데이터(kin_collector.py 결과물)를
Gemini 2.5 Pro를 사용하여 "고민남/녀(A)와 닥터 지니(B)의 2인극 토크쇼" 형식의
60초 숏폼 대본으로 변환합니다.

Usage:
    from src.kin_processor import process_kin_to_script
    
    script = process_kin_to_script(
        kin_data=[{"title": "...", "question": "...", "answer": "..."}],
        episode_title="무릎 통증의 모든 것"
    )
"""

import sys
import io
import json
import re
from pathlib import Path
from typing import List, Dict, Optional

import google.generativeai as genai

# 직접 실행 시 경로 추가
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent.parent))

from src import config

# Windows 콘솔 UTF-8 출력 설정
if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass


class KinProcessor:
    """네이버 지식인 데이터를 2인극 토크쇼 대본으로 변환"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: Gemini API 키 (기본값: config에서 로드)
        """
        self.api_key = api_key or config.config.GEMINI_API_KEY
        
        if not self.api_key:
            raise ValueError(
                "Gemini API 키가 설정되지 않았습니다. "
                ".env 파일에 GEMINI_API_KEY를 추가하세요."
            )
        
        genai.configure(api_key=self.api_key)
        
        # Safety settings
        self.safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
        ]
    
    def select_best_questions(
        self,
        kin_items: List[Dict],
        max_count: int = 5
    ) -> List[Dict]:
        """
        가장 영양가 있는 질문을 선정합니다.
        
        Args:
            kin_items: 네이버 지식인 데이터 리스트
            max_count: 선정할 최대 개수
            
        Returns:
            선정된 질문 리스트 (답변 길이 순으로 정렬)
        """
        print(f"\n📊 질문 선정 중... (총 {len(kin_items)}개 중 상위 {max_count}개)")
        
        # 답변 길이로 정렬 (전문적인 답변일수록 길 가능성 높음)
        sorted_items = sorted(
            kin_items,
            key=lambda x: len(x.get('answer', '')),
            reverse=True
        )
        
        selected = sorted_items[:max_count]
        
        print(f"✅ 선정 완료:")
        for i, item in enumerate(selected, 1):
            q_len = len(item.get('question', ''))
            a_len = len(item.get('answer', ''))
            print(f"  [{i}] {item['title'][:50]}...")
            print(f"      질문: {q_len}자 / 답변: {a_len}자")
        
        return selected
    
    def generate_script(
        self,
        kin_items: List[Dict],
        episode_title: str = "의학 상담소",
        target_audience: str = "일반 대중",
        model_name: str = None
    ) -> List[Dict]:
        """
        네이버 지식인 데이터를 기반으로 2인극 토크쇼 대본 생성
        
        Args:
            kin_items: 네이버 지식인 데이터 리스트
            episode_title: 에피소드 제목
            target_audience: 타겟 청중
            model_name: Gemini 모델명 (기본값: config)
            
        Returns:
            [
                {
                    "scene_seq": 1,
                    "narration": "A: ...\nB: ...",
                    "visual_prompt": "...",
                    "duration": 5,
                    "ref_source": "..."
                },
                ...
            ]
        """
        if model_name is None:
            model_name = config.config.MODEL_TEXT
        
        # 1. 가장 좋은 질문 3~5개 선정
        selected_items = self.select_best_questions(kin_items, max_count=5)
        
        # 2. 데이터 전처리 (너무 길면 잘라내기)
        processed_data = []
        for item in selected_items:
            processed_data.append({
                "title": item['title'][:100],
                "question": item['question'][:600],  # 질문은 600자까지
                "answer": item['answer'][:1000]      # 답변은 1000자까지
            })
        
        # 3. 프롬프트 생성
        prompt = self._build_prompt(processed_data, episode_title, target_audience)
        
        # 4. Gemini API 호출
        print("\n" + "=" * 70)
        print("🤖 Gemini API 호출 준비 (2인극 토크쇼 대본 생성)")
        print("=" * 70)
        print(f"📡 모델: {model_name}")
        print(f"📊 입력 데이터: {len(processed_data)}개 질문/답변")
        print(f"🎯 목표: 60초 / 6~8개 씬")
        print(f"🎭 캐릭터: 고민남/녀(A) + 닥터 지니(B)")
        print(f"⚙️  설정: temperature={config.config.GEMINI_TEMPERATURE}")
        print("=" * 70)
        print("📤 API 요청 전송 중... (30초~1분 소요)\n")
        
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(
                prompt,
                generation_config={
                    "temperature": config.config.GEMINI_TEMPERATURE,
                    "top_p": 0.9,
                    "top_k": 40,
                    "max_output_tokens": config.config.GEMINI_MAX_OUTPUT_TOKENS,
                },
                safety_settings=self.safety_settings
            )
            
            print("📥 API 응답 수신 완료!\n")
            
            # 응답 파싱
            response_text = response.text
            print(f"📄 응답 길이: {len(response_text)} 글자\n")
            
            # JSON 추출
            script_data = self._extract_json_from_response(response_text)
            
            if not script_data:
                raise ValueError("응답에서 유효한 JSON을 찾을 수 없습니다.")
            
            # 데이터 검증 및 정규화
            normalized_script = self._normalize_script(script_data, processed_data)
            
            print(f"✅ 대본 생성 완료: {len(normalized_script)}개 씬\n")
            
            return normalized_script
            
        except Exception as e:
            print(f"\n❌ Gemini API 호출 실패: {e}")
            raise ValueError(f"Gemini API 호출 중 오류 발생: {e}") from e
    
    def _build_prompt(
        self,
        kin_data: List[Dict],
        episode_title: str,
        target_audience: str
    ) -> str:
        """프롬프트 생성"""
        
        data_json = json.dumps(kin_data, ensure_ascii=False, indent=2)
        
        prompt = f"""# 역할 (Role)
당신은 **100만 유튜버 의학 채널의 메인 작가**입니다.
네이버 지식인의 실제 질문/답변을 재구성하여, **"고민남/녀(A)와 닥터 지니(B)의 2인극 토크쇼"** 형식의 60초 숏폼 대본을 작성하세요.

# 입력 데이터 (Input)
## 에피소드 정보
- 제목: {episode_title}
- 타겟: {target_audience}

## 네이버 지식인 사연 (선별된 {len(kin_data)}개)
{data_json}

# 캐릭터 설정 (Characters)

## A (고민남/녀 - 환자 페르소나)
- 역할: 지식인 질문자의 대변인
- 특징:
  * 호들갑스럽고 급하다 ("아파 죽겠어요 ㅠㅠ", "어떡해요?")
  * 잘못된 민간요법을 믿고 실행하려 한다 (티눈 밴드, 발톱깎이 등)
  * 의학 지식이 부족하여 잘못된 자가진단을 한다
  * 친근하고 공감 가는 캐릭터 (시청자 = A)
- 말투: 구어체, 감탄사 多, 질문 多

## B (닥터 지니 - 의사 페르소나)
- 역할: 전문의 해설자
- 특징:
  * 차분하고 전문적이다
  * A의 실수를 지적하고 바로잡는다 (팩트 폭력)
  * 복잡한 의학 지식을 쉽게 설명한다
  * 명확한 솔루션을 제시한다
- 말투: 정중하지만 단호함, 전문 용어 + 쉬운 설명

# 대본 구조 (Structure)

## 📌 Scene 1: Hook (0-5초)
- A가 잘못된 행동을 하려는 순간
- B가 "멈춰!" 하고 등장하여 제지
- 시청자의 호기심을 자극
- 예시:
  * A: "으악! 발바닥 사마귀, 그냥 손톱깎이로 확 뜯어버릴까?"
  * B: "잠깐! 그 손 당장 멈춰요! 절대로!"

## 📌 Scene 2-6: Body (5-50초)
- 지식인 질문 내용을 A의 하소연으로 재구성
- 지식인 답변 내용을 B의 설명으로 재구성
- 티키타카 대화로 자연스럽게 전개
- 각 씬은 8-12초 내외
- 핵심 의학 정보를 3-5가지로 압축
- 구성 예시:
  * Scene 2: A가 증상 호소 → B가 진단명 제시
  * Scene 3: A가 잘못된 치료법 언급 → B가 위험성 경고
  * Scene 4: A가 원인 질문 → B가 의학적 원인 설명
  * Scene 5: A가 치료 방법 질문 → B가 올바른 치료법 제시
  * Scene 6: A가 예방법 질문 → B가 생활 습관 조언

## 📌 Scene 7-8: Outro (50-60초)
- B의 핵심 요약 (오늘의 결론)
- 행동 유도 (병원 방문 권유 등)
- 구독/좋아요 유도 (부드럽게)
- 예시:
  * B: "오늘의 결론! 사마귀는 티눈이 아니에요. 바이러스 감염이니까 반드시 병원에서 치료받으세요!"
  * A: "알겠습니다! 다들 구독 누르고 건강하세요~"

# 주의사항 (Important)

1. **narration 필드에 A:와 B:를 명확히 구분**
   - 각 대사 앞에 "A:" 또는 "B:" 표기
   - 나중에 TTS가 다른 목소리로 변환할 수 있도록
   - 예: "A: 아파요!\nB: 괜찮아요, 치료 가능해요."

2. **visual_prompt는 구체적이고 촬영 가능하게**
   - 추상적 X → 구체적 장면 묘사 O
   - 예: "의학 정보" (X) → "의사가 X-ray 사진을 가리키며 설명하는 모습" (O)

3. **의학적 정확성 유지**
   - 지식인 답변 내용을 바탕으로 작성
   - 추측이나 과장 금지
   - 전문 용어는 쉬운 설명 병기

4. **자연스러운 대화체**
   - 딱딱한 설명문 X
   - 친구/가족과 대화하듯 자연스럽게
   - 감정 표현 (놀람, 걱정, 안도 등) 활용

5. **총 시간 60초 준수**
   - 각 씬의 duration 합계가 약 60초가 되도록
   - 6-8개 씬으로 구성

# 출력 형식 (Output Format)

반드시 다음 JSON 형식으로만 응답하세요:

```json
[
  {{
    "scene_seq": 1,
    "narration": "A: (대사)\nB: (대사)",
    "visual_prompt": "(구체적인 장면 묘사)",
    "duration": 5,
    "ref_source": "(참고한 질문 제목 또는 '종합')"
  }},
  {{
    "scene_seq": 2,
    "narration": "A: (대사)\nB: (대사)",
    "visual_prompt": "(구체적인 장면 묘사)",
    "duration": 10,
    "ref_source": "(참고한 질문 제목 또는 '종합')"
  }},
  ...
]
```

주의: JSON 배열만 출력하고, 앞뒤 설명이나 마크다운 코드블록(```)은 제거하세요.
"""
        
        return prompt
    
    def _extract_json_from_response(self, response_text: str) -> Optional[List[Dict]]:
        """
        Gemini 응답에서 JSON 추출
        
        Args:
            response_text: Gemini 응답 텍스트
            
        Returns:
            파싱된 JSON 리스트 또는 None
        """
        # 마크다운 코드블록 제거
        json_pattern = r'```json\s*(.*?)\s*```'
        matches = re.findall(json_pattern, response_text, re.DOTALL)
        
        if matches:
            json_text = matches[0]
        else:
            # 코드블록 없이 JSON만 있는 경우
            json_text = response_text.strip()
        
        # JSON 파싱 시도
        try:
            data = json.loads(json_text)
            
            if isinstance(data, list):
                return data
            elif isinstance(data, dict) and 'scenes' in data:
                return data['scenes']
            else:
                print(f"⚠️  예상치 못한 JSON 구조: {type(data)}")
                return None
                
        except json.JSONDecodeError as e:
            print(f"⚠️  JSON 파싱 실패: {e}")
            print(f"📄 응답 내용 (앞 500자):\n{response_text[:500]}\n")
            return None
    
    def _normalize_script(
        self,
        script_data: List[Dict],
        source_data: List[Dict]
    ) -> List[Dict]:
        """
        대본 데이터 정규화 및 검증
        
        Args:
            script_data: 파싱된 대본 데이터
            source_data: 원본 지식인 데이터
            
        Returns:
            정규화된 대본 리스트
        """
        normalized = []
        
        for i, scene in enumerate(script_data, 1):
            # 필수 필드 확인
            if not isinstance(scene, dict):
                print(f"⚠️  씬 {i}: dict가 아닌 타입 ({type(scene)}), 건너뜀")
                continue
            
            # scene_seq 설정
            scene_seq = scene.get('scene_seq', scene.get('seq', i))
            
            # narration 확인
            narration = scene.get('narration', '')
            if not narration:
                print(f"⚠️  씬 {scene_seq}: narration이 비어있음, 건너뜀")
                continue
            
            # A:와 B: 표기 확인
            if 'A:' not in narration and 'B:' not in narration:
                print(f"⚠️  씬 {scene_seq}: A: 또는 B: 표기가 없음")
            
            # visual_prompt 확인
            visual_prompt = scene.get('visual_prompt', '장면 없음')
            
            # duration 확인 및 기본값 설정
            duration = scene.get('duration', 10)
            if not isinstance(duration, (int, float)):
                duration = 10
            
            # ref_source 확인
            ref_source = scene.get('ref_source', '종합')
            
            normalized.append({
                'scene_seq': scene_seq,
                'narration': narration.strip(),
                'visual_prompt': visual_prompt.strip(),
                'duration': int(duration),
                'ref_source': ref_source
            })
        
        # 총 시간 계산
        total_duration = sum(s['duration'] for s in normalized)
        print(f"📊 총 씬 개수: {len(normalized)}개")
        print(f"⏱️  총 시간: {total_duration}초")
        
        if total_duration > 70:
            print(f"⚠️  총 시간이 70초를 초과합니다. 조정이 필요할 수 있습니다.")
        elif total_duration < 50:
            print(f"⚠️  총 시간이 50초 미만입니다. 씬을 추가할 수 있습니다.")
        
        return normalized


def process_kin_to_script(
    kin_data: List[Dict],
    episode_title: str = "의학 상담소",
    target_audience: str = "일반 대중",
    output_path: Optional[Path] = None
) -> List[Dict]:
    """
    네이버 지식인 데이터를 2인극 토크쇼 대본으로 변환
    
    Args:
        kin_data: 네이버 지식인 데이터 리스트
        episode_title: 에피소드 제목
        target_audience: 타겟 청중
        output_path: 저장 경로 (선택사항)
    
    Returns:
        대본 리스트
    
    Example:
        >>> from src.kin_collector import collect_kin_data
        >>> from src.kin_processor import process_kin_to_script
        >>> 
        >>> kin_data = collect_kin_data("무릎 통증", max_results=10)
        >>> script = process_kin_to_script(kin_data, "무릎 통증 완전정복")
    """
    processor = KinProcessor()
    script = processor.generate_script(
        kin_items=kin_data,
        episode_title=episode_title,
        target_audience=target_audience
    )
    
    # 저장
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(script, f, ensure_ascii=False, indent=2)
        
        print(f"💾 대본 저장 완료: {output_path}")
        print(f"📊 파일 크기: {output_path.stat().st_size / 1024:.1f} KB\n")
    
    return script


if __name__ == "__main__":
    # Windows 콘솔 UTF-8 출력 설정
    if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    
    print("🧪 네이버 지식인 대본 생성기 테스트\n")
    
    # 설정 검증
    if not config.config.GEMINI_API_KEY:
        print("❌ Gemini API 키가 설정되지 않았습니다.")
        print("💡 .env 파일에 다음을 추가하세요:")
        print("   GEMINI_API_KEY=your_api_key")
        sys.exit(1)
    
    # 테스트 데이터 로드 (kin_test.json이 있다면)
    test_file = Path("assets/temp/kin_test.json")
    
    if not test_file.exists():
        print(f"❌ 테스트 데이터 파일을 찾을 수 없습니다: {test_file}")
        print("💡 먼저 kin_collector.py를 실행하여 데이터를 수집하세요.")
        sys.exit(1)
    
    print(f"📂 테스트 데이터 로드: {test_file}\n")
    
    with open(test_file, 'r', encoding='utf-8') as f:
        kin_data = json.load(f)
    
    print(f"✅ {len(kin_data)}개 질문/답변 로드됨\n")
    
    # 대본 생성
    script = process_kin_to_script(
        kin_data=kin_data,
        episode_title="의학 상담소 - 무릎 통증편",
        output_path=Path("assets/temp/kin_script_test.json")
    )
    
    print(f"\n✅ 테스트 완료: {len(script)}개 씬 생성")
    
    if script:
        print("\n📋 첫 번째 씬 샘플:")
        first_scene = script[0]
        print(f"  Seq: {first_scene['scene_seq']}")
        print(f"  Duration: {first_scene['duration']}초")
        print(f"  Narration:\n    {first_scene['narration'][:100]}...")
        print(f"  Visual: {first_scene['visual_prompt'][:80]}...")
