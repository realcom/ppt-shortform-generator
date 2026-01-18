"""
Slides Parser - PPTX 슬라이드 데이터 추출기
PPTX 파일에서 텍스트, 노트, 이미지를 추출하여 구조화된 JSON 데이터로 변환

핵심 기능:
- 슬라이드별 텍스트 내용 병합 및 추출
- 발표자 노트(Speaker Notes) 완전 추출
- 슬라이드 내 이미지 파일 저장 및 경로 관리
- JSON 형식의 구조화된 데이터 출력

출력 예시:
[
  {
    "slide_id": 1,
    "text": "슬라이드 본문 텍스트",
    "notes": "발표자 노트",
    "images": ["assets/temp/images/img_1_0.png"]
  }
]
"""

import sys
import io
from typing import Dict, List, Optional
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def extract_text_and_notes(pptx_path: str) -> List[Dict[str, any]]:
    """
    PPTX 파일에서 슬라이드별 텍스트와 발표자 노트를 추출합니다.
    
    Args:
        pptx_path (str): PPTX 파일 경로
        
    Returns:
        List[Dict]: 슬라이드 정보를 담은 딕셔너리 리스트
        [
            {
                "slide_id": 1,
                "text": "슬라이드 본문 텍스트...",
                "notes": "발표자 노트...",
                "images": []  # 이미지 경로 리스트 (추후 구현)
            }
        ]
        
    Raises:
        FileNotFoundError: PPTX 파일이 존재하지 않을 때
        ValueError: 잘못된 PPTX 파일 형식일 때
    """
    # 파일 경로 검증
    pptx_file = Path(pptx_path)
    if not pptx_file.exists():
        raise FileNotFoundError(f"PPTX 파일을 찾을 수 없습니다: {pptx_path}")
    
    if pptx_file.suffix.lower() != '.pptx':
        raise ValueError(f"PPTX 파일이 아닙니다: {pptx_path}")
    
    try:
        # PPTX 파일 로드
        presentation = Presentation(pptx_path)
    except Exception as e:
        raise ValueError(f"PPTX 파일을 열 수 없습니다: {e}")
    
    slides_data = []
    
    # 각 슬라이드 순회
    for slide_idx, slide in enumerate(presentation.slides, start=1):
        slide_info = {
            "slide_id": slide_idx,
            "text": "",
            "notes": "",
            "images": []
        }
        
        # 1. 슬라이드 본문 텍스트 추출
        text_content = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                text_content.append(shape.text.strip())
        
        slide_info["text"] = "\n".join(text_content)
        
        # 2. 발표자 노트 추출
        if slide.has_notes_slide:
            notes_slide = slide.notes_slide
            notes_text_frame = notes_slide.notes_text_frame
            
            if notes_text_frame and notes_text_frame.text.strip():
                slide_info["notes"] = notes_text_frame.text.strip()
        
        slides_data.append(slide_info)
    
    return slides_data


def extract_images(pptx_path: str, output_dir: str = "assets/temp/01_parsing/images") -> List[Dict[str, any]]:
    """
    PPTX 파일에서 이미지를 추출하여 저장합니다.
    
    Args:
        pptx_path (str): PPTX 파일 경로
        output_dir (str): 이미지 저장 디렉토리 경로
        
    Returns:
        List[Dict]: 슬라이드별 이미지 정보
        [
            {
                "slide_id": 1,
                "images": ["assets/temp/images/img_1_0.png", ...]
            }
        ]
    """
    # 출력 디렉토리 생성
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # PPTX 파일 로드
    presentation = Presentation(pptx_path)
    
    slides_images = []
    
    # 각 슬라이드 순회
    for slide_idx, slide in enumerate(presentation.slides, start=1):
        slide_info = {
            "slide_id": slide_idx,
            "images": []
        }
        
        image_count = 0
        
        # 슬라이드의 모든 shape 검사
        for shape in slide.shapes:
            # Picture shape인 경우
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    # 이미지 데이터 추출
                    image = shape.image
                    image_bytes = image.blob
                    
                    # 파일 확장자 결정 (content_type에서 추출)
                    ext = image.ext
                    if not ext:
                        # content_type에서 확장자 추출 시도
                        content_type = image.content_type
                        if 'png' in content_type:
                            ext = 'png'
                        elif 'jpeg' in content_type or 'jpg' in content_type:
                            ext = 'jpg'
                        elif 'gif' in content_type:
                            ext = 'gif'
                        else:
                            ext = 'png'  # 기본값
                    
                    # 파일명 생성 (img_슬라이드번호_이미지번호.확장자)
                    filename = f"img_{slide_idx}_{image_count}.{ext}"
                    filepath = output_path / filename
                    
                    # 이미지 파일 저장
                    with open(filepath, "wb") as f:
                        f.write(image_bytes)
                    
                    # 상대 경로로 저장
                    relative_path = str(filepath).replace("\\", "/")
                    slide_info["images"].append(relative_path)
                    
                    image_count += 1
                    
                except Exception as e:
                    print(f"⚠️  슬라이드 {slide_idx} 이미지 추출 중 오류: {e}")
                    continue
        
        slides_images.append(slide_info)
    
    return slides_images


def parse_pptx(pptx_path: str, extract_imgs: bool = False, images_output_dir: str = "assets/temp/01_parsing/images") -> List[Dict[str, any]]:
    """
    PPTX 파일을 완전히 파싱하여 Raw Data로 변환합니다.
    
    Args:
        pptx_path (str): PPTX 파일 경로
        extract_imgs (bool): 이미지 추출 여부 (기본값: False)
        images_output_dir (str): 이미지 저장 디렉토리
        
    Returns:
        List[Dict]: 슬라이드 정보를 담은 딕셔너리 리스트
        
    Example:
        >>> data = parse_pptx("assets/input/medical.pptx", extract_imgs=True)
        >>> print(data[0]["text"])
        "심근경색의 정의..."
    """
    # 텍스트와 노트 추출
    slides_data = extract_text_and_notes(pptx_path)
    
    # 이미지 추출 (옵션)
    if extract_imgs:
        print("\n" + "-" * 70)
        print("🖼️  이미지 추출 시작")
        print("-" * 70)
        print(f"📂 출력 디렉토리: {images_output_dir}")
        
        images_data = extract_images(pptx_path, output_dir=images_output_dir)
        
        # 총 이미지 수 계산
        total_images = sum(len(img_data.get("images", [])) for img_data in images_data)
        
        # 이미지 정보를 slides_data에 병합
        for slide_data in slides_data:
            slide_id = slide_data["slide_id"]
            # 해당 슬라이드의 이미지 정보 찾기
            for img_data in images_data:
                if img_data["slide_id"] == slide_id:
                    slide_data["images"] = img_data["images"]
                    break
        
        print(f"✅ 이미지 추출 완료: 총 {total_images}개")
        print("-" * 70 + "\n")
    
    return slides_data


if __name__ == "__main__":
    # Windows 콘솔 UTF-8 출력 설정
    if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    
    # 테스트 코드
    import json
    
    # 커맨드라인 인자로 파일 경로 받기
    if len(sys.argv) > 1:
        pptx_path = sys.argv[1]
    else:
        # 인자가 없으면 사용자에게 직접 입력받기
        print("=" * 60)
        print("📂 PPT Parser - 파일 경로 입력")
        print("=" * 60)
        
        # assets/input 디렉토리의 PPTX 파일 목록 표시
        input_dir = Path("assets/input")
        if input_dir.exists():
            pptx_files = list(input_dir.glob("*.pptx"))
            if pptx_files:
                print(f"\n💡 assets/input/ 폴더의 PPTX 파일:")
                for idx, file in enumerate(pptx_files, 1):
                    print(f"   {idx}. {file.name}")
                print()
        
        pptx_path = input("PPTX 파일명을 입력하세요 (예: medical.pptx): ").strip()
        
        # 따옴표 제거 (드래그&드롭 시 생길 수 있음)
        pptx_path = pptx_path.strip('"').strip("'")
    
    # 파일 존재 여부 확인
    if not pptx_path:
        print("❌ 파일 경로가 입력되지 않았습니다.")
        sys.exit(1)
    
    # 경로 처리: 절대 경로가 아니면 assets/input/ 에서 찾기
    input_path = Path(pptx_path)
    
    # 절대 경로이거나 이미 존재하는 경로인 경우
    if input_path.is_absolute() or input_path.exists():
        final_path = input_path
    else:
        # assets/input/ 디렉토리에서 찾기
        final_path = Path("assets/input") / pptx_path
        
        # 확장자가 없으면 .pptx 자동 추가
        if not final_path.suffix:
            final_path = final_path.with_suffix(".pptx")
    
    # 최종 경로로 업데이트
    pptx_path = str(final_path)
    
    # 이미지 추출 옵션 확인
    extract_images_option = False
    if len(sys.argv) > 2 and sys.argv[2].lower() in ['--images', '-i', 'true', '1']:
        extract_images_option = True
    elif len(sys.argv) <= 1:
        # 대화형 모드일 때만 물어보기
        img_choice = input("\n이미지도 추출하시겠습니까? (y/N): ").strip().lower()
        extract_images_option = img_choice in ['y', 'yes', '예']
    
    try:
        print(f"\n📄 파싱 중: {pptx_path}")
        data = parse_pptx(pptx_path, extract_imgs=extract_images_option)
        
        # 통계 계산
        total_images = sum(len(slide.get("images", [])) for slide in data)
        print(f"✅ 총 {len(data)}개 슬라이드 파싱 완료")
        if extract_images_option:
            print(f"🖼️  총 {total_images}개 이미지 추출됨\n")
        else:
            print()
        
        # 결과 출력
        print("=" * 60)
        print("📊 파싱 결과")
        print("=" * 60)
        print(json.dumps(data, ensure_ascii=False, indent=2))
        
        # 결과를 파일로 저장
        output_path = Path("assets/temp") / f"{Path(pptx_path).stem}_parsed.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"\n💾 결과가 저장되었습니다: {output_path}")
        
    except FileNotFoundError as e:
        print(f"❌ {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"❌ {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 예상치 못한 오류 발생: {e}")
        sys.exit(1)
