"""
통합 메인 파이프라인 - 입력 소스와 컨셉을 선택하여 숏폼 영상 생성

사용자가 입력 소스(PPT, 웹, 텍스트)와 컨셉(닥터지니, 고병리학 수사대 등)을 선택하여
60초 숏폼 영상을 자동 생성합니다.

새로운 구조:
1. 파서 선택 및 실행 → JSON 파일 생성
2. JSON 파일을 InputSource로 로드
3. 컨셉 선택
4. 대본 생성 → 자산 생성 → 렌더링
"""

import sys
import io
import json
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from dotenv import load_dotenv

from src.config import config
from src.parsers.parser_factory import create_parser, detect_source_type
from src.input_sources import create_input_source
from src.concept import ConceptManager, Concept
from src.episode_analyzer import segment_episodes
from src.shorts_scripter import generate_script
from src.asset_creator import generate_assets
from src.renderer import render_episode


# Windows 콘솔 UTF-8 출력 설정
if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except (AttributeError, ValueError):
        pass


def print_banner():
    """메인 배너 출력"""
    print("\n" + "=" * 70)
    print("🎬 숏폼 영상 자동 생성 시스템")
    print("=" * 70)
    print("📌 다양한 입력 소스와 컨셉으로 60초 숏폼 영상 제작")
    print("=" * 70 + "\n")


def select_and_run_parser() -> tuple[str, str]:
    """
    사용자로부터 입력 소스를 선택하고 파서를 실행합니다.
    
    Returns:
        tuple: (parsed_json_path, source_name)
    """
    print("=" * 70)
    print("📂 Step 1: 입력 소스 선택 및 파싱")
    print("=" * 70)
    print("\n사용 가능한 입력 소스:")
    print("  1. PPTX 파일 (의료 강의자료, 학술 발표 자료)")
    print("  2. PDF 파일 (논문, 문서)")
    print("  3. 웹 크롤링 (네이버 지식인 등)")
    print("  4. 이미 파싱된 JSON 파일")
    print()
    
    choice = input("입력 소스 번호를 선택하세요 (1-4): ").strip()
    
    if choice == "1":
        # PPTX 파일
        print("\n📄 PPTX 파일 경로를 입력하세요:")
        print("   (예: assets/input/medical.pptx 또는 절대 경로)")
        
        # assets/input의 PPTX 파일 목록 표시
        input_dir = Path("assets/input")
        if input_dir.exists():
            pptx_files = list(input_dir.glob("*.pptx")) + list(input_dir.glob("*.ppt"))
            if pptx_files:
                print("\n💡 assets/input/ 폴더의 PPTX 파일:")
                for idx, file in enumerate(pptx_files, 1):
                    print(f"   {idx}. {file.name}")
                print()
        
        source_path = input("PPTX 파일 경로: ").strip().strip('"').strip("'")
        
        # 경로 처리
        file_path = Path(source_path)
        if not file_path.is_absolute() and not file_path.exists():
            file_path = Path("assets/input") / source_path
        
        if not file_path.suffix:
            file_path = file_path.with_suffix(".pptx")
        
        if not file_path.exists():
            raise FileNotFoundError(f"PPTX 파일을 찾을 수 없습니다: {file_path}")
        
        extract_images = input("이미지도 추출하시겠습니까? (y/N): ").strip().lower() == 'y'
        
        # 파서 실행
        parser = create_parser('pptx', str(file_path), extract_images=extract_images)
        print("\n📄 PPTX 파일 파싱 중...\n")
        data = parser.parse()
        
        # JSON 저장
        source_name = parser.get_source_name()
        output_dir = Path("assets/temp/parsed")
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / f"{source_name}_parsed.json"
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 파싱 완료: {len(data)}개 항목")
        print(f"💾 저장 위치: {json_path}\n")
        
        return str(json_path), source_name
    
    elif choice == "2":
        # PDF 파일
        print("\n📄 PDF 파일 경로를 입력하세요:")
        source_path = input("PDF 파일 경로: ").strip().strip('"').strip("'")
        
        file_path = Path(source_path)
        if not file_path.is_absolute() and not file_path.exists():
            file_path = Path("assets/input") / source_path
        
        if not file_path.exists():
            raise FileNotFoundError(f"PDF 파일을 찾을 수 없습니다: {file_path}")
        
        # 파서 실행
        parser = create_parser('pdf', str(file_path))
        print("\n📄 PDF 파일 파싱 중...\n")
        data = parser.parse()
        
        # JSON 저장
        source_name = parser.get_source_name()
        output_dir = Path("assets/temp/parsed")
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / f"{source_name}_parsed.json"
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 파싱 완료: {len(data)}개 항목")
        print(f"💾 저장 위치: {json_path}\n")
        
        return str(json_path), source_name
    
    elif choice == "3":
        # 웹 크롤링
        print("\n🔍 웹 크롤링 옵션:")
        print("  a. 네이버 지식인 검색어")
        print("  b. URL 직접 입력")
        
        web_choice = input("선택 (a/b): ").strip().lower()
        
        if web_choice == 'a':
            # 지식인 검색어
            query = input("검색어: ").strip()
            if not query:
                raise ValueError("검색어를 입력해야 합니다.")
            
            max_results_input = input(f"최대 수집 개수 (기본값 {config.KIN_MAX_RESULTS}): ").strip()
            max_results = int(max_results_input) if max_results_input else config.KIN_MAX_RESULTS
            
            # 파서 실행
            parser = create_parser('kin', query, max_results=max_results)
            print("\n📡 네이버 지식인 데이터 수집 중...\n")
            data = parser.parse()
            
            # JSON 저장
            source_name = parser.get_source_name()
            output_dir = Path("assets/temp/parsed")
            output_dir.mkdir(parents=True, exist_ok=True)
            json_path = output_dir / f"{source_name}_parsed.json"
            
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            print(f"✅ 수집 완료: {len(data)}개 항목")
            print(f"💾 저장 위치: {json_path}\n")
            
            return str(json_path), source_name
        
        else:
            # URL 직접 입력
            url = input("URL: ").strip()
            if not url:
                raise ValueError("URL을 입력해야 합니다.")
            
            # 파서 실행 (자동 감지)
            source_type = detect_source_type(url)
            parser = create_parser(source_type, url)
            print(f"\n📡 웹 크롤링 중... (타입: {source_type})\n")
            data = parser.parse()
            
            # JSON 저장
            source_name = parser.get_source_name()
            output_dir = Path("assets/temp/parsed")
            output_dir.mkdir(parents=True, exist_ok=True)
            json_path = output_dir / f"{source_name}_parsed.json"
            
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            print(f"✅ 크롤링 완료: {len(data)}개 항목")
            print(f"💾 저장 위치: {json_path}\n")
            
            return str(json_path), source_name
    
    elif choice == "4":
        # 이미 파싱된 JSON 파일
        print("\n📄 JSON 파일 경로를 입력하세요:")
        
        # assets/temp/parsed의 JSON 파일 목록 표시
        parsed_dir = Path("assets/temp/parsed")
        if parsed_dir.exists():
            json_files = list(parsed_dir.glob("*_parsed.json"))
            if json_files:
                print("\n💡 assets/temp/parsed/ 폴더의 JSON 파일:")
                for idx, file in enumerate(json_files, 1):
                    print(f"   {idx}. {file.name}")
                print()
        
        json_path = input("JSON 파일 경로: ").strip().strip('"').strip("'")
        
        file_path = Path(json_path)
        if not file_path.is_absolute() and not file_path.exists():
            file_path = Path("assets/temp/parsed") / json_path
        
        if not file_path.exists():
            raise FileNotFoundError(f"JSON 파일을 찾을 수 없습니다: {file_path}")
        
        source_name = file_path.stem.replace('_parsed', '')
        
        print(f"✅ JSON 파일 로드: {file_path.name}\n")
        
        return str(file_path), source_name
    
    else:
        raise ValueError(f"잘못된 선택: {choice}")


def select_concept(concept_manager: ConceptManager) -> Concept:
    """
    사용자로부터 컨셉을 선택받습니다.
    
    Args:
        concept_manager: ConceptManager 인스턴스
    
    Returns:
        Concept: 선택된 컨셉
    """
    print("\n" + "=" * 70)
    print("🎨 Step 2: 컨셉 선택")
    print("=" * 70)
    
    concepts = concept_manager.list_concepts()
    
    if not concepts:
        raise ValueError("컨셉이 정의되지 않았습니다. assets/concepts/ 폴더에 컨셉 JSON 파일을 추가하세요.")
    
    print("\n사용 가능한 컨셉:")
    for idx, concept in enumerate(concepts, 1):
        print(f"  {idx}. {concept.name}")
        print(f"     └─ {concept.description}")
    
    print()
    choice = input(f"컨셉 번호를 선택하세요 (1-{len(concepts)}): ").strip()
    
    try:
        selected_idx = int(choice) - 1
        if 0 <= selected_idx < len(concepts):
            selected_concept = concepts[selected_idx]
            print(f"\n✅ 선택된 컨셉: {selected_concept.name}")
            return selected_concept
        else:
            raise ValueError(f"잘못된 선택: {choice}")
    except ValueError as e:
        raise ValueError(f"잘못된 선택: {choice}") from e


def create_project_structure(source_name: str, concept_id: str, base_dir: Path = Path("assets/temp")) -> Dict[str, Path]:
    """
    프로젝트 폴더 구조를 생성합니다.
    
    Args:
        source_name: 소스 이름
        concept_id: 컨셉 ID
        base_dir: 기본 디렉토리
    
    Returns:
        Dict[str, Path]: 각 단계별 폴더 경로
    """
    date_str = datetime.now().strftime("%Y%m%d")
    project_name = f"{source_name}_{concept_id}_{date_str}"
    project_root = base_dir / project_name
    
    folders = {
        "root": project_root,
        "parsing": project_root / "01_parsing",
        "parsing_images": project_root / "01_parsing" / "images",
        "episodes": project_root / "02_episodes",
        "scripts": project_root / "03_scripts",
        "assets": project_root / "04_assets",
        "output": Path("assets/output") / project_name,
    }
    
    for folder_path in folders.values():
        folder_path.mkdir(parents=True, exist_ok=True)
    
    return folders


def generate_script_with_concept(
    content_data: List[Dict],
    concept: Concept,
    episode_title: Optional[str] = None,
    source_type: Optional[str] = None
) -> List[Dict]:
    """
    컨셉에 맞는 대본을 생성합니다.
    
    Args:
        content_data: 입력 콘텐츠 데이터
        concept: 선택된 컨셉
        episode_title: 에피소드 제목
        source_type: 소스 타입 ('kin', 'pptx' 등) - 명시적으로 지정된 경우
    
    Returns:
        List[Dict]: 생성된 대본
    """
    from src.script_processors.processor_factory import ScriptProcessorFactory
    
    # 프로세서 팩토리를 사용하여 적절한 프로세서 선택
    processor = ScriptProcessorFactory.create_processor(
        concept=concept,
        content_data=content_data,
        source_type=source_type
    )
    
    print(f"📝 사용 프로세서: {processor.get_processor_name()}\n")
    
    # 프로세서로 대본 생성
    return processor.generate(
        content_data=content_data,
        concept=concept,
        episode_title=episode_title
    )


def main():
    """메인 파이프라인 실행"""
    try:
        # .env 파일 로드
        load_dotenv()
        
        # 설정 검증
        if not config.validate():
            print("\n⚠️  .env 파일을 확인하고 필수 API 키를 설정해주세요.")
            sys.exit(1)
        
        # 배너 출력
        print_banner()
        
        # 1. 입력 소스 선택 및 파싱
        parsed_json_path, source_name = select_and_run_parser()
        
        # 2. JSON 파일을 InputSource로 로드
        print("=" * 70)
        print("📂 Step 3: 데이터 로드")
        print("=" * 70 + "\n")
        
        input_source = create_input_source(parsed_json_path)
        content_data = input_source.load()
        
        print(f"✅ 데이터 로드 완료: {len(content_data)}개 항목\n")
        
        # 3. 컨셉 선택
        concept_manager = ConceptManager()
        concept = select_concept(concept_manager)
        
        # 4. 프로젝트 구조 생성
        folders = create_project_structure(source_name, concept.concept_id)
        print(f"📁 프로젝트 폴더: {folders['root'].name}\n")
        
        # 5. 에피소드 분할 (데이터가 많은 경우)
        episodes = None
        if len(content_data) > 20:
            print("=" * 70)
            print("🎬 Step 4: 에피소드 분할")
            print("=" * 70 + "\n")
            
            episodes = segment_episodes(content_data)
            
            episodes_path = folders["episodes"] / "episodes_plan.json"
            with open(episodes_path, "w", encoding="utf-8") as f:
                json.dump(episodes, f, ensure_ascii=False, indent=2)
            
            print(f"✅ 에피소드 분할 완료: {len(episodes)}개 에피소드\n")
        else:
            # 단일 에피소드로 처리
            episodes = [{
                "episode_seq": 1,
                "title": "메인 콘텐츠",
                "start_slide_id": 1,
                "end_slide_id": len(content_data)
            }]
        
        # 6. 각 에피소드별 처리
        print("=" * 70)
        print(f"🚀 에피소드별 처리 시작 (총 {len(episodes)}개)")
        print("=" * 70 + "\n")
        
        results = []
        
        for episode in episodes:
            episode_seq = episode["episode_seq"]
            title = episode.get("title", f"에피소드 {episode_seq}")
            
            print("\n" + "=" * 70)
            print(f"🎬 에피소드 {episode_seq} 처리 시작")
            print("=" * 70)
            print(f"📌 제목: {title}")
            print("=" * 70 + "\n")
            
            # 에피소드별 폴더 생성
            ep_script_dir = folders["scripts"] / f"ep{episode_seq}"
            ep_assets_dir = folders["assets"] / f"ep{episode_seq}"
            ep_script_dir.mkdir(parents=True, exist_ok=True)
            ep_assets_dir.mkdir(parents=True, exist_ok=True)
            
            # 에피소드 데이터 추출
            if "start_slide_id" in episode:
                start_id = episode["start_slide_id"]
                end_id = episode["end_slide_id"]
                episode_data = [
                    item for item in content_data
                    if start_id <= item.get("slide_id", 0) <= end_id
                ]
            else:
                episode_data = content_data
            
            if not episode_data:
                print(f"⚠️  에피소드 {episode_seq}에 해당하는 데이터가 없습니다. 건너뜁니다.\n")
                continue
            
            # 대본 생성
            print("=" * 70)
            print("📝 Step 5: 대본 생성")
            print("=" * 70 + "\n")
            
            # 소스 타입은 자동 감지되므로 명시적으로 전달하지 않아도 됨
            script_data = generate_script_with_concept(
                episode_data, 
                concept, 
                episode_title=title
            )
            
            script_path = ep_script_dir / "script.json"
            with open(script_path, "w", encoding="utf-8") as f:
                json.dump(script_data, f, ensure_ascii=False, indent=2)
            
            print(f"💾 대본 저장 완료: {script_path}\n")
            
            # 자산 생성
            print("=" * 70)
            print("🎨 Step 6: 자산 생성")
            print("=" * 70 + "\n")
            
            # 컨셉의 TTS 설정 적용
            tts_voice = concept.tts_settings.get('default_voice', 'alloy')
            
            enriched_script = generate_assets(
                script_data,
                episode_data if any(item.get("images") for item in episode_data) else [],
                output_dir=ep_assets_dir,
                use_ai_image=True,
                tts_voice=tts_voice
            )
            
            assets_path = ep_assets_dir / "assets.json"
            with open(assets_path, "w", encoding="utf-8") as f:
                json.dump(enriched_script, f, ensure_ascii=False, indent=2)
            
            print(f"💾 자산 정보 저장 완료: {assets_path}\n")
            
            # 영상 렌더링
            print("=" * 70)
            print("🎬 Step 7: 영상 렌더링")
            print("=" * 70 + "\n")
            
            output_video_path = folders["output"] / f"ep{episode_seq}_final.mp4"
            
            video_path = render_episode(
                enriched_script,
                output_video_path,
                episode_name=title,
                enable_ken_burns=True,
                enable_transitions=True
            )
            
            print(f"💾 최종 영상 저장 완료: {video_path}\n")
            
            results.append({
                "episode_seq": episode_seq,
                "status": "success",
                "video_path": str(video_path)
            })
        
        # 최종 결과 요약
        print("\n" + "=" * 70)
        print("📊 최종 처리 결과")
        print("=" * 70)
        
        success_count = sum(1 for r in results if r["status"] == "success")
        print(f"\n✅ 성공: {success_count}개")
        for r in results:
            if r["status"] == "success":
                print(f"   - 에피소드 {r['episode_seq']}: {Path(r['video_path']).name}")
        
        print(f"\n📁 프로젝트 폴더: {folders['root']}")
        print(f"📁 출력 위치: {folders['output']}")
        print("=" * 70 + "\n")
        
        # 결과 저장
        summary_path = folders["root"] / "summary.json"
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump({
                "source_name": source_name,
                "parsed_json_path": parsed_json_path,
                "concept_id": concept.concept_id,
                "concept_name": concept.name,
                "total_episodes": len(episodes),
                "success": success_count,
                "results": results
            }, f, ensure_ascii=False, indent=2)
        
        print(f"💾 처리 결과 요약 저장: {summary_path}\n")
        
        if success_count > 0:
            print("🎉 모든 처리가 완료되었습니다!")
            print(f"📁 최종 영상 위치: {folders['output']}\n")
        else:
            print("⚠️  성공적으로 처리된 에피소드가 없습니다.\n")
        
    except FileNotFoundError as e:
        print(f"\n❌ 파일을 찾을 수 없습니다: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"\n❌ 오류 발생: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️  사용자에 의해 중단되었습니다.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 예상치 못한 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
