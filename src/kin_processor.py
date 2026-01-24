"""
kin_processor.py - 네이버 지식인 데이터 대본화 모듈 (Phase 2-B)

수집된 네이버 지식인 데이터(kin_collector.py 결과물)를
Gemini 2.5 Pro를 사용하여 **"닥터 지니" 시리즈** 30초 초압축 상황극 대본으로 변환합니다.

핵심 전략:
- **1 영상 1 메시지**: 가장 임팩트 있는 1~2개 사례만 집중 조명
- **시그니처 오프닝**: 모든 에피소드는 "박사님! 박사님!" 패턴으로 시작
- **브랜딩**: 사고뭉치 단골 환자(A) + 츤데레 전문가 닥터 지니(B)

Usage:
    from src.kin_processor import process_kin_to_script
    
    script = process_kin_to_script(
        kin_data=[{"title": "...", "question": "...", "answer": "..."}],
        episode_title="사마귀 치료의 진실"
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
    """
    네이버 지식인 데이터를 "닥터 지니" 시리즈 30초 초압축 상황극 대본으로 변환
    
    시그니처 오프닝: "박사님! 박사님!" + "또 무슨 일이에요?"
    브랜딩 캐릭터: 사고뭉치 단골 환자(A) + 츤데레 전문가 닥터 지니(B)
    """
    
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
        max_count: int = 2
    ) -> List[Dict]:
        """
        가장 임팩트 있는 질문 1~2개만 선정합니다. (30초 포맷 전략)
        
        Args:
            kin_items: 네이버 지식인 데이터 리스트
            max_count: 선정할 최대 개수 (기본값: 2개)
            
        Returns:
            선정된 질문 리스트
        """
        print(f"\n📊 질문 선정 중... (총 {len(kin_items)}개 중 임팩트 있는 {max_count}개)")
        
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
        네이버 지식인 데이터를 기반으로 "닥터 지니" 시리즈 30초 초압축 상황극 대본 생성
        
        모든 대본은 시그니처 오프닝 "박사님! 박사님!" 패턴으로 시작합니다.
        
        Args:
            kin_items: 네이버 지식인 데이터 리스트
            episode_title: 에피소드 제목
            target_audience: 타겟 청중
            model_name: Gemini 모델명 (기본값: config)
            
        Returns:
            [
                {
                    "scene_seq": 1,
                    "narration": "A: 박사님! 박사님!\nB: 또 무슨 일이에요?",
                    "visual_prompt": "...",
                    "duration": 3,
                    "ref_source": "시그니처 오프닝"
                },
                ...
            ]
        """
        if model_name is None:
            model_name = config.config.MODEL_TEXT
        
        # 1. 가장 임팩트 있는 질문 1~2개만 선정 (30초 전략)
        selected_items = self.select_best_questions(kin_items, max_count=2)
        
        # 2. 데이터 전처리 (30초 포맷용으로 더 짧게)
        processed_data = []
        for item in selected_items:
            processed_data.append({
                "title": item['title'][:80],
                "question": item['question'][:400],  # 질문은 400자까지
                "answer": item['answer'][:600]       # 답변은 600자까지
            })
        
        # 3. 프롬프트 생성
        prompt = self._build_prompt(processed_data, episode_title, target_audience)
        
        # 4. Gemini API 호출
        print("\n" + "=" * 70)
        print("🤖 Gemini API 호출 준비 (닥터 지니 시리즈 대본 생성)")
        print("=" * 70)
        print(f"📡 모델: {model_name}")
        print(f"📊 입력 데이터: {len(processed_data)}개 질문/답변 (1 영상 1 메시지)")
        print(f"🎯 목표: 30초 / 4~6개 씬")
        print(f"🎭 브랜딩: \"박사님! 박사님!\" 시그니처 오프닝")
        print(f"👥 캐릭터: 사고뭉치 환자(A) + 츤데레 닥터 지니(B)")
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
        """30초 초압축 포맷 + 시그니처 오프닝 프롬프트 생성"""
        
        data_json = json.dumps(kin_data, ensure_ascii=False, indent=2)
        
        prompt = f"""# 역할 (Role)
당신은 **평균 조회수 500만 회를 기록하는 "닥터 지니" 시리즈의 전속 작가**입니다.
제공된 네이버 지식인 사연을 **30초 분량의 초압축 대본**으로 재구성하세요.

핵심 전략: **"1 영상 1 메시지"** - 오직 하나의 강렬한 메시지만 전달합니다.

# 입력 데이터 (Input)
## 에피소드 정보
- 제목: {episode_title}
- 타겟: {target_audience}

## 네이버 지식인 사연 (엄선된 {len(kin_data)}개)
{data_json}

# 캐릭터 설정 (Characters) - "닥터 지니" 시리즈

## A (20대 고민녀 - 사고뭉치 단골 환자)
- 인물: 20대 중반 여성, 갈색 번 헤어, 캐주얼한 복장. 감정 표현이 풍부함.
- TTS 설정: **Nova 보이스.** 톤이 높고 다급함. 호들갑스러운 연기 톤.
- 말투: "박사님!! 이거 진짜 어떡해요?!", "완전 헐... 대박 아파요ㅠㅠ"

## B (닥터 지니 - 톤업된 젊은 남성 의사)
- 인물: 30대 초반 남성 의사, 은테 안경, 흰 가운. 전문적이고 스마트함.
- TTS 설정: **Alloy 보이스 (속도 1.1x).** 맑고 지적인 톤. 빠릿빠릿한 전문가 느낌.
- 말투: "안 됩니다!", "그거 위험해요!", "결론은 병원 가세요!"

# 📢 TTS 연기 및 호흡 가이드 (필수 준수)
OpenAI TTS가 실감 나게 연기할 수 있도록 다음 규칙을 `narration`에 반드시 적용하세요.

1. **호흡 조절 (Punctuation as Pauses):**
   - 짧은 쉼(0.2초): 쉼표(`,`) 사용.
   - 긴 호흡 및 망설임(0.5초 이상): 말줄임표(`...`) 사용.
   - 예: "실은... 제가요, 이거를... 확! 뜯었거든요?"

2. **감정 및 톤 조절 (Tone Markers):**
   - 톤 높이기 및 강조: 느낌표(`!`)와 물음표(`?`)를 중복 사용 (`!!`, `?!`).
   - 음절 강하게 맺기: 강조할 단어 바로 뒤에 `!` 배치.
   - 예: "박사님!! 절대!! 안 된다고요?!"

3. **추임새 및 구어체 (Natural Phrasing):**
   - 문장 시작에 "어...", "헉!", "아니," 같은 짧은 추임새를 넣어 생동감을 부여할 것.
   - "~입니다" 대신 "~거든요", "~네요", "~잖아요" 등 종결 어미 사용.

# 대본 구조 (Structure) - 총 30초 엄수

## 📌 0~3초: Branding Hook (시그니처 오프닝)
- A: "박사님!! 박사님!!" (매우 다급하게 부름)
- B: "또 무슨 일이에요?" 또는 "무슨 사고를 치신 거죠?!" (약간 지친 듯한 전문가 톤)

## 📌 3~10초: Problem (문제 제기)
- A의 사고 고백. 말줄임표(`...`)를 써서 죄책감 섞인 연기 유도.

## 📌 10~25초: Solution (속사포 팩트 체크)
- B의 단호한 설명. 쉼표(`,`)를 사용하여 정보를 또박또박 전달.
- A와 B의 빠른 티키타카 (총 30초를 넘지 않게 대사를 압축).

## 📌 25~30초: Outro (결론 + 구독 유도)
- B: "결론은!! [메시지]!!"
- A: "구독하고 건강 챙기세요!!"

# 핵심 원칙 (Critical Rules)
1. **시그니처 오프닝 필수:** "박사님! 박사님!" 패턴 절대 생략 불가.
2. **대사 압축:** 30초는 매우 짧음. 설명이 길어지면 설명 대신 비유를 써서 문장을 깎아낼 것.
3. **이미지 텍스트 금지:** `visual_prompt`에 캐릭터 이름이나 자막 내용을 절대 포함하지 말 것.

# 출력 형식 (Output Format)
```json
[
  {{
    "scene_seq": 1,
    "narration": "A: 박사님!! 박사님!!\\nB: 아휴... 또 무슨 사고를 치신 거예요?!",
    "visual_prompt": "병원 문을 쾅 열고 들어오는 고민녀 A와 깜짝 놀라 안경을 고쳐 쓰는 닥터 지니 B",
    "duration": 3,
    "ref_source": "시그니처 오프닝"
  }},
]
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
        
        if total_duration > 35:
            print(f"⚠️  총 시간이 35초를 초과합니다. 30초 포맷에 맞게 조정이 필요합니다.")
        elif total_duration < 25:
            print(f"⚠️  총 시간이 25초 미만입니다. 내용을 보강할 수 있습니다.")
        else:
            print(f"✅ 총 시간이 30초(±5초) 범위 내에 있습니다.")
        
        return normalized


def process_kin_to_script(
    kin_data: List[Dict],
    episode_title: str = "의학 상담소",
    target_audience: str = "일반 대중",
    output_path: Optional[Path] = None
) -> List[Dict]:
    """
    네이버 지식인 데이터를 "닥터 지니" 시리즈 30초 초압축 상황극 대본으로 변환
    
    핵심 전략:
    - "1 영상 1 메시지": 가장 임팩트 있는 1~2개 사례만 집중 조명
    - 시그니처 오프닝: 모든 에피소드는 "박사님! 박사님!" 패턴으로 시작
    - 브랜딩: 사고뭉치 단골 환자(A) + 츤데레 전문가 닥터 지니(B)
    
    Args:
        kin_data: 네이버 지식인 데이터 리스트
        episode_title: 에피소드 제목
        target_audience: 타겟 청중
        output_path: 저장 경로 (선택사항)
    
    Returns:
        대본 리스트 (총 duration ≈ 30초, Scene 1은 항상 시그니처 오프닝)
    
    Example:
        >>> from src.kin_collector import collect_kin_data
        >>> from src.kin_processor import process_kin_to_script
        >>> 
        >>> kin_data = collect_kin_data("사마귀 치료", max_results=10)
        >>> script = process_kin_to_script(kin_data, "사마귀 치료의 진실")
        >>> # Scene 1: "박사님! 박사님!" + "또 무슨 일이에요?"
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
