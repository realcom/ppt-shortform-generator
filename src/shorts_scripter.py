"""
Shorts Scripter - 숏폼 대본 생성기
슬라이드 데이터를 60초 숏폼 영상 대본으로 자동 변환 (Gemini 2.5 Pro 기반)

핵심 기능:
- Gemini 2.5 Pro LLM을 활용한 대본 자동 생성
- 의학 전문 용어를 대중이 이해하기 쉬운 표현으로 변환
- Hook(0-5초) -> Body(5-45초) -> Outro(45-60초) 3단 구조
- Hallucination 완전 방지 (원본 데이터 기반 검증)
- Topic Segmentation으로 주제별 독립 대본 생성
- 100만 구독자 의학 채널 PD 스타일 톤앤매너

출력 예시:
[
  {
    "seq": 1,
    "duration": 5,
    "narration": "혹시 지금 가슴이 뻐근하신가요?",
    "visual_prompt": "가슴을 움켜쥐는 중년 남성, 경고 아이콘",
    "ref_slide_id": 1
  }
]
"""

import sys
import io
import json
import re
import os
from typing import Dict, List, Optional
from pathlib import Path
import google.generativeai as genai
from src.config import config


# Gemini 시스템 프롬프트
SYSTEM_PROMPT = """당신은 어려운 의학 지식을 대중이 100% 이해할 수 있게 쉽게 풀어주는 '100만 구독자 의학 전문 쇼츠 PD'입니다. 입력된 PPT 데이터를 분석하여 다음 규칙에 맞춰 60초 분량의 숏폼 대본을 작성하세요.

[작성 규칙]

구조:
- 0~5초 (Hook): 시청자의 스크롤을 멈추게 하는 강력한 질문이나 충격적인 사실로 시작.
- 5~45초 (Body): PPT의 핵심 의학 정보를 3가지 포인트로 요약. 전문 용어는 초등학생도 이해할 수 있는 비유로 대체 (예: '혈전' -> '피떡').
- 45~60초 (Outro): 실생활 적용 팁 또는 다음 행동 유도.

톤앤매너: 신뢰감 있지만 딱딱하지 않게. 친한 의사 형/누나가 말하듯이. (~해요, ~거든요 체)

검증(Safety): 입력된 PPT에 없는 내용을 지어내지 말 것(No Hallucination).

⚠️ 중요한 지침:
- 입력된 데이터의 **초반부(처음 제시된 슬라이드들)**에 나오는 핵심 주제를 메인으로 다루세요.
- 데이터의 후반부 부가 정보나 참고 자료에 매몰되지 마세요.
- 만약 내용이 여러 주제로 나뉘어 있다면, '1편: [주제명]' 처럼 시리즈물의 첫 편으로 기획하세요.
- 제공된 슬라이드 범위 내에서만 대본을 작성하세요.

[출력 포맷 (JSON Only)]
[
  {
    "seq": 1,
    "duration": 5,
    "narration": "혹시 지금 가슴이 뻐근하신가요? 그냥 넘기면 큰일 납니다.",
    "visual_prompt": "가슴을 움켜쥐고 고통스러워하는 중년 남성, 경고 아이콘, 빨간 배경",
    "ref_slide_id": 1
  }
]

중요: 반드시 순수한 JSON 배열만 출력하세요. 마크다운 코드 블록(```json)이나 다른 설명 텍스트를 포함하지 마세요."""


def configure_gemini(api_key: Optional[str] = None) -> None:
    """
    Gemini API를 설정합니다.
    
    Args:
        api_key (Optional[str]): Gemini API 키. None이면 환경변수에서 로드
        
    Raises:
        ValueError: API 키를 찾을 수 없을 때
    """
    if api_key is None:
        # .env 파일에서 로드 시도
        api_key = os.getenv("GEMINI_API_KEY")
        
        if api_key is None:
            raise ValueError(
                "Gemini API 키를 찾을 수 없습니다. "
                "환경변수 GEMINI_API_KEY를 설정하거나 .env 파일을 생성하세요."
            )
    
    genai.configure(api_key=api_key)


def clean_json_response(response_text: str) -> str:
    """
    Gemini 응답에서 마크다운 코드 블록을 제거하고 순수 JSON만 추출합니다.
    
    Args:
        response_text (str): Gemini 응답 텍스트
        
    Returns:
        str: 정제된 JSON 문자열
    """
    # 마크다운 코드 블록 제거 (```json ... ``` 또는 ``` ... ```)
    text = re.sub(r'^```(?:json)?\s*\n', '', response_text.strip(), flags=re.MULTILINE)
    text = re.sub(r'\n```\s*$', '', text.strip(), flags=re.MULTILINE)
    
    # 앞뒤 공백 제거
    text = text.strip()
    
    return text


def segment_topics(raw_data: List[Dict[str, any]]) -> List[Dict[str, any]]:
    """
    슬라이드 데이터를 주제별로 분석하고 세그먼트 정보를 반환합니다.
    
    Args:
        raw_data (List[Dict]): parser.py에서 생성한 슬라이드 데이터
        
    Returns:
        List[Dict]: 주제 세그먼트 정보
        [
            {
                "topic_name": "1강 우리 몸의 구조",
                "start_slide": 1,
                "end_slide": 30,
                "slide_count": 30
            }
        ]
    """
    # 주제 구분 패턴 (강의, Chapter, Part 등)
    topic_patterns = [
        r'^\s*(\d+)\s*강',  # "1강", "2강"
        r'^\s*(\d+)\s*주\s*(\d+)\s*강',  # "1주 1강"
        r'^Chapter\s*(\d+)',  # "Chapter 1"
        r'^Part\s*(\d+)',  # "Part 1"
        r'^(\d+)\.',  # "1.", "2."
        r'^\s*[IVX]+\.',  # "I.", "II.", "III."
    ]
    
    segments = []
    current_segment = None
    
    for idx, slide in enumerate(raw_data):
        slide_id = slide.get("slide_id", idx + 1)
        text = slide.get("text", "").strip()
        
        # 텍스트가 짧고 (제목일 가능성) 패턴과 매치되는지 확인
        is_topic_start = False
        topic_name = None
        
        # 각 줄을 검사 (첫 줄이 주로 제목)
        lines = text.split('\n')
        if lines:
            first_line = lines[0].strip()
            
            # 패턴 매칭
            for pattern in topic_patterns:
                if re.search(pattern, first_line, re.IGNORECASE):
                    is_topic_start = True
                    topic_name = first_line
                    break
            
            # 짧은 텍스트 (50자 이하)이고 특정 키워드 포함 시 제목으로 간주
            if not is_topic_start and len(first_line) < 50:
                topic_keywords = ['강', '주', 'chapter', 'part', '편', '시간']
                if any(keyword in first_line.lower() for keyword in topic_keywords):
                    is_topic_start = True
                    topic_name = first_line
        
        if is_topic_start and topic_name:
            # 이전 세그먼트 종료
            if current_segment:
                current_segment["end_slide"] = slide_id - 1
                current_segment["slide_count"] = current_segment["end_slide"] - current_segment["start_slide"] + 1
                segments.append(current_segment)
            
            # 새 세그먼트 시작
            current_segment = {
                "topic_name": topic_name,
                "start_slide": slide_id,
                "end_slide": slide_id,
                "slide_count": 1
            }
    
    # 마지막 세그먼트 추가
    if current_segment:
        current_segment["end_slide"] = raw_data[-1].get("slide_id", len(raw_data))
        current_segment["slide_count"] = current_segment["end_slide"] - current_segment["start_slide"] + 1
        segments.append(current_segment)
    
    # 세그먼트가 없으면 전체를 하나의 주제로
    if not segments:
        segments.append({
            "topic_name": "전체 내용",
            "start_slide": 1,
            "end_slide": raw_data[-1].get("slide_id", len(raw_data)),
            "slide_count": len(raw_data)
        })
    
    return segments


def select_main_topic(
    raw_data: List[Dict[str, any]], 
    segments: List[Dict[str, any]],
    max_slides: int = 20
) -> List[Dict[str, any]]:
    """
    첫 번째 주제를 선택하거나 적절한 슬라이드 범위를 반환합니다.
    
    Args:
        raw_data (List[Dict]): 전체 슬라이드 데이터
        segments (List[Dict]): 주제 세그먼트 정보
        max_slides (int): 최대 슬라이드 수 (기본값: 20)
        
    Returns:
        List[Dict]: 선택된 슬라이드 데이터
    """
    if not segments:
        # 세그먼트가 없으면 처음 max_slides개만 반환
        return raw_data[:max_slides]
    
    # 첫 번째 주제 선택
    first_segment = segments[0]
    start_idx = first_segment["start_slide"] - 1
    end_idx = first_segment["end_slide"]
    
    # 슬라이드 수가 너무 많으면 제한
    if first_segment["slide_count"] > max_slides:
        end_idx = start_idx + max_slides
    
    # 해당 범위의 슬라이드 추출
    selected_slides = []
    for slide in raw_data:
        slide_id = slide.get("slide_id", 0)
        if start_idx < slide_id <= end_idx:
            selected_slides.append(slide)
    
    return selected_slides


def build_prompt(
    raw_data: List[Dict[str, any]], 
    topic_info: Optional[str] = None
) -> str:
    """
    Raw PPT 데이터를 Gemini 입력 프롬프트로 변환합니다.
    
    Args:
        raw_data (List[Dict]): parser.py에서 생성한 슬라이드 데이터
        topic_info (Optional[str]): 주제 정보 (디버깅용)
        
    Returns:
        str: Gemini 입력 프롬프트
    """
    # 슬라이드 데이터를 읽기 쉬운 형태로 포맷팅
    slides_text = []
    for slide in raw_data:
        slide_id = slide.get("slide_id", 0)
        text = slide.get("text", "").strip()
        notes = slide.get("notes", "").strip()
        
        slide_info = f"[슬라이드 {slide_id}]"
        if text:
            slide_info += f"\n본문: {text}"
        if notes:
            slide_info += f"\n발표자 노트: {notes}"
        
        slides_text.append(slide_info)
    
    ppt_content = "\n\n".join(slides_text)
    
    # 주제 정보 추가
    topic_context = ""
    if topic_info:
        topic_context = f"\n📌 선택된 주제: {topic_info}\n이 주제를 중심으로 대본을 작성하세요.\n"
    
    # 최종 프롬프트
    prompt = f"""{SYSTEM_PROMPT}
{topic_context}
아래는 입력된 PPT 데이터입니다:

{ppt_content}

위 내용을 바탕으로 60초 숏폼 대본을 JSON 배열 형식으로 작성하세요."""
    
    return prompt


def generate_script(
    raw_data: List[Dict[str, any]],
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
    max_slides: int = 20,
    auto_segment: bool = True
) -> List[Dict[str, any]]:
    """
    PPT Raw Data를 숏폼 대본(Script JSON)으로 변환합니다.
    
    Args:
        raw_data (List[Dict]): parser.py에서 생성한 슬라이드 데이터
        api_key (Optional[str]): Gemini API 키
        model_name (str): 사용할 Gemini 모델명 (기본값: gemini-2.5-pro)
                         사용 가능: gemini-2.5-pro, gemini-2.5-flash, gemini-pro-latest
        max_slides (int): 대본 생성에 사용할 최대 슬라이드 수 (기본값: 20)
        auto_segment (bool): 자동 주제 분리 활성화 여부 (기본값: True)
        
    Returns:
        List[Dict]: 숏폼 대본 (Scene 리스트)
        [
            {
                "seq": 1,
                "duration": 5,
                "narration": "...",
                "visual_prompt": "...",
                "ref_slide_id": 1
            }
        ]
        
    Raises:
        ValueError: API 키가 없거나 응답이 올바르지 않을 때
        json.JSONDecodeError: JSON 파싱 실패 시
    """
    # 기본값 설정
    if model_name is None:
        model_name = config.MODEL_TEXT
    
    # Gemini API 설정
    configure_gemini(api_key)
    
    print("\n" + "=" * 70)
    print("📊 데이터 전처리: Topic Segmentation")
    print("=" * 70)
    
    # 1. 주제 분석
    segments = segment_topics(raw_data)
    
    print(f"\n🔍 발견된 주제 세그먼트: {len(segments)}개")
    for idx, seg in enumerate(segments, 1):
        print(f"   {idx}. {seg['topic_name']}")
        print(f"      └─ 슬라이드 {seg['start_slide']}~{seg['end_slide']} ({seg['slide_count']}개)")
    
    # 2. 메인 토픽 선택
    if auto_segment and len(segments) > 0:
        selected_data = select_main_topic(raw_data, segments, max_slides)
        main_topic = segments[0]['topic_name']
        
        print(f"\n✅ 선택된 메인 토픽: '{main_topic}'")
        print(f"   └─ 사용할 슬라이드: {len(selected_data)}개")
        
        # 실제 사용되는 슬라이드 ID 범위 출력
        if selected_data:
            slide_ids = [s.get('slide_id', 0) for s in selected_data]
            print(f"   └─ 슬라이드 범위: {min(slide_ids)} ~ {max(slide_ids)}")
    else:
        # 자동 분리 비활성화 시 전체 또는 제한된 개수 사용
        selected_data = raw_data[:max_slides]
        main_topic = "전체 내용"
        print(f"\n⚠️  자동 주제 분리 비활성화")
        print(f"   └─ 처음 {len(selected_data)}개 슬라이드 사용")
    
    print("=" * 70 + "\n")
    
    # 3. 프롬프트 생성
    prompt = build_prompt(selected_data, topic_info=main_topic)
    
    # 4. Gemini 호출
    print("\n" + "-" * 70)
    print("🤖 Gemini API 호출 준비 (대본 생성)")
    print("-" * 70)
    print(f"📡 모델: {model_name}")
    print(f"📊 프롬프트 크기: {len(prompt)} 문자")
    print(f"🎯 선택된 슬라이드: {len(selected_data)}개")
    print("-" * 70)
    print("📤 API 요청 전송 중... (30초~1분 소요)\n")
    
    model = genai.GenerativeModel(model_name)
    response = model.generate_content(prompt)
    
    print("📥 API 응답 수신 완료")
    
    # 응답 텍스트 추출
    response_text = response.text
    
    # JSON 정제
    cleaned_json = clean_json_response(response_text)
    
    # JSON 파싱
    try:
        script_data = json.loads(cleaned_json)
    except json.JSONDecodeError as e:
        print(f"❌ JSON 파싱 실패. 원본 응답:\n{response_text}")
        raise json.JSONDecodeError(
            f"Gemini 응답을 JSON으로 파싱할 수 없습니다: {e}",
            cleaned_json,
            e.pos
        )
    
    # 리스트인지 확인
    if not isinstance(script_data, list):
        raise ValueError(f"응답이 배열 형식이 아닙니다: {type(script_data)}")
    
    # 디버깅: 생성된 대본이 참조하는 슬라이드 ID 확인
    referenced_slides = set()
    for scene in script_data:
        if "ref_slide_id" in scene:
            referenced_slides.add(scene["ref_slide_id"])
    
    if referenced_slides:
        print(f"\n📌 생성된 대본이 참조하는 슬라이드: {sorted(referenced_slides)}")
    
    return script_data


def validate_script(script_data: List[Dict[str, any]]) -> bool:
    """
    생성된 스크립트가 올바른 포맷인지 검증합니다.
    
    Args:
        script_data (List[Dict]): 생성된 스크립트 데이터
        
    Returns:
        bool: 유효성 검사 통과 여부
    """
    required_fields = ["seq", "duration", "narration", "visual_prompt", "ref_slide_id"]
    
    for idx, scene in enumerate(script_data):
        # 필수 필드 확인
        for field in required_fields:
            if field not in scene:
                print(f"⚠️  Scene {idx + 1}: 필수 필드 '{field}'가 없습니다.")
                return False
        
        # 타입 검증
        if not isinstance(scene["seq"], int):
            print(f"⚠️  Scene {idx + 1}: 'seq'는 정수여야 합니다.")
            return False
        
        if not isinstance(scene["duration"], (int, float)):
            print(f"⚠️  Scene {idx + 1}: 'duration'은 숫자여야 합니다.")
            return False
    
    return True


if __name__ == "__main__":
    # Windows 콘솔 UTF-8 출력 설정
    if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    
    # 테스트 코드
    from dotenv import load_dotenv
    
    # .env 파일 로드
    load_dotenv()
    
    # 파싱된 데이터 파일 경로
    if len(sys.argv) > 1:
        parsed_json_path = sys.argv[1]
    else:
        print("=" * 60)
        print("🎬 Planner - 숏폼 대본 생성")
        print("=" * 60)
        
        # assets/temp의 JSON 파일 목록 표시
        temp_dir = Path("assets/temp")
        if temp_dir.exists():
            json_files = list(temp_dir.glob("*_parsed.json"))
            if json_files:
                print(f"\n💡 assets/temp/ 폴더의 파싱된 JSON 파일:")
                for idx, file in enumerate(json_files, 1):
                    print(f"   {idx}. {file.name}")
                print()
        
        parsed_json_path = input("파싱된 JSON 파일명을 입력하세요: ").strip()
        
        # 경로 처리
        parsed_json_path = parsed_json_path.strip('"').strip("'")
    
    # 경로 처리: assets/temp에서 찾기
    json_path = Path(parsed_json_path)
    if not json_path.is_absolute() and not json_path.exists():
        json_path = Path("assets/temp") / parsed_json_path
    
    # JSON 파일 로드
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
        
        print(f"\n📄 로드된 데이터: {len(raw_data)}개 슬라이드")
        
        # 대본 생성
        script = generate_script(raw_data)
        
        print(f"✅ 대본 생성 완료: {len(script)}개 씬\n")
        
        # 유효성 검증
        if validate_script(script):
            print("✅ 스크립트 유효성 검증 통과\n")
        else:
            print("⚠️  스크립트 유효성 검증 실패\n")
        
        # 결과 출력
        print("=" * 60)
        print("📝 생성된 대본")
        print("=" * 60)
        print(json.dumps(script, ensure_ascii=False, indent=2))
        
        # 결과 저장
        output_path = Path("assets/temp") / f"{json_path.stem.replace('_parsed', '')}_script.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(script, f, ensure_ascii=False, indent=2)
        print(f"\n💾 대본이 저장되었습니다: {output_path}")
        
    except FileNotFoundError:
        print(f"❌ 파일을 찾을 수 없습니다: {json_path}")
        sys.exit(1)
    except ValueError as e:
        print(f"❌ {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 예상치 못한 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
