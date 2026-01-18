"""
Episode Analyzer - 숏폼 에피소드 분할 분석기
전체 슬라이드 데이터를 분석하여 독립적인 숏폼 에피소드 단위로 분할

핵심 기능:
- Gemini 2.5 Pro를 사용한 AI 기반 주제 분석
- 발표자 노트와 텍스트 흐름 기반 정밀 분석
- 논리적 완결성(서론-본론-결론)을 가진 에피소드 구성
- 너무 짧은 구간은 인접 에피소드에 자동 통합
- 60초 숏폼으로 제작 가능한 최적 분량 산출

출력 예시:
[
  {
    "episode_seq": 1,
    "title": "시리즈 1탄: 해부학의 역사",
    "target_audience": "일반 대중",
    "start_slide_id": 1,
    "end_slide_id": 30,
    "reasoning": "1~30번은 인체 구조의 역사를 다루며 완결성이 있음"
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
EPISODE_SEGMENTATION_PROMPT = """당신은 의학 채널 전문 편성 PD입니다.

**임무:** 제공된 PPT의 모든 텍스트와 발표자 노트(Notes)를 정밀 분석하여, 주제별로 **숏폼 에피소드(Episode)**를 구성하세요.

**판단 기준:**
1. 단순히 제목만 보지 말고, **발표자 노트의 흐름**을 보고 주제가 전환되는 지점을 정확히 포착할 것
2. 하나의 에피소드는 **논리적 완결성**을 가져야 함 (서론-본론-결론 또는 독립된 주제)
3. 너무 짧은 구간(슬라이드 1~2장)은 독립시키지 말고 **인접한 에피소드에 통합**할 것
4. 슬라이드 중간에 붕 뜨는 내용(예: '잠깐 쉬어가기', '감사합니다', 의미 없는 간지)은 에피소드 범위에서 제외 가능
5. 각 에피소드는 **60초 숏폼으로 제작 가능한 분량**이어야 함 (최소 5장 이상 권장)

**출력 형식 (순수 JSON만):**
[
  {
    "episode_seq": 1,
    "title": "시리즈 1탄: 해부학, 그 놀라운 역사",
    "target_audience": "일반 대중",
    "start_slide_id": 1,
    "end_slide_id": 30,
    "reasoning": "1~30번까지는 인체 구조의 역사와 기초를 다루고 있으며, 독립된 주제로 완결성이 있음"
  },
  {
    "episode_seq": 2,
    "title": "시리즈 2탄: 무릎 관절염, 왜 생길까?",
    "target_audience": "50대 이상 무릎 통증 환자",
    "start_slide_id": 47,
    "end_slide_id": 57,
    "reasoning": "47번부터 관절염의 단계와 원인을 집중적으로 설명하며, 실생활 적용 가능한 정보로 구성됨"
  }
]

**중요:** 
- 반드시 순수한 JSON 배열만 출력하세요
- 마크다운 코드 블록(```json)이나 설명 텍스트를 포함하지 마세요
- 각 에피소드는 독립적으로 시청 가능해야 합니다
- start_slide_id와 end_slide_id는 제공된 슬라이드 범위 내에서만 지정하세요"""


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


def build_segmentation_prompt(raw_data: List[Dict[str, any]]) -> str:
    """
    에피소드 분할을 위한 프롬프트를 생성합니다.
    
    Args:
        raw_data (List[Dict]): parser.py에서 추출한 슬라이드 데이터
        
    Returns:
        str: Gemini에 전달할 프롬프트
    """
    # 슬라이드 정보 요약
    slide_summary = []
    for slide in raw_data:
        slide_id = slide.get("slide_id", 0)
        text = slide.get("text", "").strip()
        notes = slide.get("notes", "").strip()
        
        # 텍스트 길이 제한 (너무 길면 잘라냄)
        if len(text) > 200:
            text = text[:200] + "..."
        if len(notes) > 200:
            notes = notes[:200] + "..."
        
        summary = f"""
슬라이드 {slide_id}:
텍스트: {text if text else "(없음)"}
발표자 노트: {notes if notes else "(없음)"}
---"""
        slide_summary.append(summary)
    
    # 전체 프롬프트 조합
    full_prompt = f"""{EPISODE_SEGMENTATION_PROMPT}

---

**분석할 슬라이드 데이터:**

{"".join(slide_summary)}

---

위 슬라이드 데이터를 분석하여, 논리적으로 완결된 에피소드 단위로 나눠주세요.
각 에피소드는 60초 숏폼 영상으로 제작될 예정입니다."""

    return full_prompt


def segment_episodes(
    raw_data: List[Dict[str, any]],
    api_key: Optional[str] = None,
    model_name: Optional[str] = None
) -> List[Dict[str, any]]:
    """
    전체 슬라이드 데이터를 분석하여 에피소드 단위로 분할합니다.
    
    Args:
        raw_data (List[Dict]): parser.py에서 생성한 슬라이드 데이터
        api_key (Optional[str]): Gemini API 키
        model_name (str): 사용할 Gemini 모델
        
    Returns:
        List[Dict]: 에피소드 리스트
        [
            {
                "episode_seq": 1,
                "title": "시리즈 1탄: ...",
                "target_audience": "일반 대중",
                "start_slide_id": 1,
                "end_slide_id": 30,
                "reasoning": "..."
            }
        ]
        
    Raises:
        ValueError: API 키가 없거나 응답이 올바르지 않을 때
        json.JSONDecodeError: JSON 파싱 실패 시
    """
    # 기본값 설정
    if model_name is None:
        model_name = config.MODEL_TEXT
    
    print("\n" + "=" * 70)
    print("🎬 에피소드 분할 분석 시작")
    print("=" * 70)
    print(f"📊 총 슬라이드 수: {len(raw_data)}개")
    print(f"🤖 사용 모델: {model_name}")
    print("=" * 70 + "\n")
    
    # 1. Gemini API 설정
    configure_gemini(api_key)
    
    # 2. 프롬프트 생성
    print("📝 프롬프트 생성 중...")
    prompt = build_segmentation_prompt(raw_data)
    
    # 프롬프트 미리보기 (처음 500자)
    print(f"\n[프롬프트 미리보기]")
    print(prompt[:500] + "...\n")
    
    # 3. Gemini API 호출
    print("\n" + "-" * 70)
    print("🔮 Gemini API 호출 준비")
    print("-" * 70)
    print(f"📡 모델: {model_name}")
    print(f"📊 프롬프트 크기: {len(prompt)} 문자")
    print(f"⚙️  설정: temperature={config.GEMINI_TEMPERATURE}, max_tokens={config.GEMINI_MAX_OUTPUT_TOKENS}")
    print("-" * 70)
    print("📤 API 요청 전송 중... (30초~1분 소요)\n")
    
    try:
        model = genai.GenerativeModel(model_name)
        
        # 안전 설정 (필터 완화)
        safety_settings = {
            "HARM_CATEGORY_HARASSMENT": "BLOCK_NONE",
            "HARM_CATEGORY_HATE_SPEECH": "BLOCK_NONE",
            "HARM_CATEGORY_SEXUALLY_EXPLICIT": "BLOCK_NONE",
            "HARM_CATEGORY_DANGEROUS_CONTENT": "BLOCK_NONE",
        }
        
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": config.GEMINI_TEMPERATURE,  # 창의성 낮게 (일관성 중시)
                "top_p": 0.8,
                "top_k": 40,
                "max_output_tokens": config.GEMINI_MAX_OUTPUT_TOKENS,  # 출력 토큰 수 증가
            },
            safety_settings=safety_settings
        )
        
        print("📥 API 응답 수신 완료")
        
        # 응답 텍스트 안전하게 추출
        try:
            response_text = response.text
        except ValueError as e:
            # response.text에 실패하면 parts에서 직접 추출
            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = "".join(part.text for part in candidate.content.parts if part.text)
                else:
                    raise ValueError(f"응답에 텍스트가 없습니다: {e}") from e
            else:
                raise ValueError(f"응답 후보가 없습니다: {e}") from e
        print(f"\n✅ Gemini 응답 수신 완료 ({len(response_text)} 문자)\n")
        
        # 응답 미리보기
        print("[Gemini 응답 미리보기]")
        print(response_text[:300] + "...\n")
        
    except Exception as e:
        print(f"\n❌ Gemini API 호출 실패: {e}")
        raise ValueError(f"Gemini API 호출 중 오류 발생: {e}") from e
    
    # 4. JSON 파싱
    print("🔧 JSON 파싱 중...")
    cleaned_response = clean_json_response(response_text)
    
    try:
        episodes = json.loads(cleaned_response)
    except json.JSONDecodeError as e:
        print(f"\n❌ JSON 파싱 실패!")
        print(f"[정제된 응답 내용]")
        print(cleaned_response)
        print(f"\n파싱 오류: {e}")
        raise ValueError(f"Gemini 응답을 JSON으로 파싱할 수 없습니다: {e}") from e
    
    # 5. 유효성 검증
    print("✅ JSON 파싱 완료\n")
    print("🔍 에피소드 검증 중...")
    
    if not validate_episodes(episodes, raw_data):
        raise ValueError("생성된 에피소드가 유효하지 않습니다.")
    
    # 6. 결과 출력
    print("\n" + "=" * 70)
    print(f"✅ 에피소드 분할 완료: 총 {len(episodes)}개 에피소드")
    print("=" * 70)
    
    for ep in episodes:
        print(f"\n[에피소드 {ep['episode_seq']}] {ep['title']}")
        print(f"   📍 슬라이드 범위: {ep['start_slide_id']} ~ {ep['end_slide_id']} ({ep['end_slide_id'] - ep['start_slide_id'] + 1}장)")
        print(f"   🎯 타겟: {ep['target_audience']}")
        print(f"   💡 근거: {ep['reasoning'][:80]}...")
    
    print("\n" + "=" * 70 + "\n")
    
    return episodes


def validate_episodes(episodes: List[Dict[str, any]], raw_data: List[Dict[str, any]]) -> bool:
    """
    생성된 에피소드 리스트의 유효성을 검증합니다.
    
    Args:
        episodes (List[Dict]): 검증할 에피소드 리스트
        raw_data (List[Dict]): 원본 슬라이드 데이터
        
    Returns:
        bool: 유효하면 True, 아니면 False
    """
    if not isinstance(episodes, list) or len(episodes) == 0:
        print("   ❌ 에피소드가 리스트가 아니거나 비어있습니다.")
        return False
    
    # 슬라이드 ID 범위 확인
    slide_ids = [slide.get("slide_id") for slide in raw_data]
    min_slide_id = min(slide_ids)
    max_slide_id = max(slide_ids)
    
    required_fields = ["episode_seq", "title", "target_audience", "start_slide_id", "end_slide_id", "reasoning"]
    
    for idx, episode in enumerate(episodes, 1):
        # 필수 필드 확인
        for field in required_fields:
            if field not in episode:
                print(f"   ❌ 에피소드 {idx}에 '{field}' 필드가 없습니다.")
                return False
        
        # 슬라이드 ID 범위 확인
        start = episode["start_slide_id"]
        end = episode["end_slide_id"]
        
        if start < min_slide_id or end > max_slide_id:
            print(f"   ⚠️  에피소드 {idx}의 슬라이드 범위({start}~{end})가 유효 범위({min_slide_id}~{max_slide_id})를 벗어납니다.")
            # 경고만 출력하고 통과시킴 (Gemini가 일부 슬라이드를 제외할 수 있음)
        
        if start > end:
            print(f"   ❌ 에피소드 {idx}의 start_slide_id({start})가 end_slide_id({end})보다 큽니다.")
            return False
        
        # 타이틀과 reasoning이 비어있지 않은지 확인
        if not episode["title"].strip():
            print(f"   ❌ 에피소드 {idx}의 제목이 비어있습니다.")
            return False
        
        if not episode["reasoning"].strip():
            print(f"   ❌ 에피소드 {idx}의 reasoning이 비어있습니다.")
            return False
    
    print(f"   ✅ 모든 에피소드가 유효합니다.")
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
    
    # 파싱된 JSON 파일 경로
    if len(sys.argv) > 1:
        parsed_json_path = sys.argv[1]
    else:
        print("=" * 70)
        print("🎬 Preprocessor - 에피소드 분할 분석")
        print("=" * 70)
        
        # assets/temp의 parsed JSON 파일 목록 표시
        temp_dir = Path("assets/temp")
        if temp_dir.exists():
            parsed_files = list(temp_dir.glob("*_parsed.json"))
            if parsed_files:
                print(f"\n💡 assets/temp/ 폴더의 파싱된 JSON 파일:")
                for idx, file in enumerate(parsed_files, 1):
                    print(f"   {idx}. {file.name}")
                print()
        
        parsed_json_path = input("파싱된 JSON 파일명을 입력하세요: ").strip()
        parsed_json_path = parsed_json_path.strip('"').strip("'")
    
    # 경로 처리
    parsed_path = Path(parsed_json_path)
    if not parsed_path.is_absolute() and not parsed_path.exists():
        parsed_path = Path("assets/temp") / parsed_json_path
    
    try:
        # 파싱 데이터 로드
        with open(parsed_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
        
        print(f"\n📄 로드된 슬라이드 데이터: {len(raw_data)}개")
        
        # 에피소드 분할
        episodes = segment_episodes(raw_data)
        
        # 결과 저장
        output_path = parsed_path.parent / parsed_path.name.replace("_parsed", "_episodes")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(episodes, f, ensure_ascii=False, indent=2)
        
        print(f"💾 에피소드 정보가 저장되었습니다: {output_path}")
        
    except FileNotFoundError as e:
        print(f"❌ 파일을 찾을 수 없습니다: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"❌ 오류 발생: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 예상치 못한 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
