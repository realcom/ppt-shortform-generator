"""
Medical PPT to Shorts Converter - Main Pipeline
의료용 PPT 파일을 60초 숏폼 영상 대본+자산으로 자동 변환하는 메인 파이프라인

전체 프로세스:
1. Parser: PPTX에서 텍스트, 노트, 이미지 추출
2. Preprocessor: 에피소드 단위로 분할 (Gemini 분석)
3. Planner: 각 에피소드별 숏폼 대본 생성 (Gemini)
4. Generator: 각 에피소드별 오디오(TTS) + 이미지 생성
5. Renderer: 최종 영상 렌더링 (MP4)
"""

import sys
import io
# Windows 콘솔 UTF-8 출력 설정
if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except (AttributeError, ValueError):
        pass  # 이미 설정되었거나 사용 불가

import json
from pathlib import Path
from typing import Dict, List
from datetime import datetime
from dotenv import load_dotenv

from src.config import config
from src.slides_parser import parse_pptx
from src.episode_analyzer import segment_episodes
from src.shorts_scripter import generate_script
from src.asset_creator import generate_assets
from src.renderer import render_episode


def create_project_structure(pptx_name: str, base_dir: Path = Path("assets/temp")) -> Dict[str, Path]:
    """
    프로젝트 폴더 구조를 생성합니다.
    
    Args:
        pptx_name (str): PPTX 파일명 (확장자 제외)
        base_dir (Path): 기본 디렉토리
        
    Returns:
        Dict[str, Path]: 각 단계별 폴더 경로
    """
    # 날짜 기반 프로젝트 폴더명
    date_str = datetime.now().strftime("%Y%m%d")
    project_name = f"{pptx_name}_{date_str}"
    project_root = base_dir / project_name
    
    # 단계별 폴더 구조
    folders = {
        "root": project_root,
        "parsing": project_root / "01_parsing",
        "parsing_images": project_root / "01_parsing" / "images",
        "episodes": project_root / "02_episodes",
        "scripts": project_root / "03_scripts",
        "assets": project_root / "04_assets",
        "output": Path("assets/output") / project_name,
    }
    
    # 폴더 생성
    for folder_path in folders.values():
        folder_path.mkdir(parents=True, exist_ok=True)
    
    return folders


def print_banner():
    """메인 배너 출력"""
    print("\n" + "=" * 70)
    print("🏥 Medical PPT to Shorts Converter")
    print("=" * 70)
    print("📌 의료용 PPT → 60초 숏폼 영상 자동 변환 시스템")
    print("=" * 70 + "\n")


def get_pptx_path() -> Path:
    """
    PPTX 파일 경로를 입력받습니다.
    
    Returns:
        Path: PPTX 파일 경로
    """
    # 명령행 인자 확인
    if len(sys.argv) > 1:
        pptx_path = sys.argv[1]
    else:
        # assets/input의 PPTX 파일 목록 표시
        input_dir = Path("assets/input")
        if input_dir.exists():
            pptx_files = list(input_dir.glob("*.pptx")) + list(input_dir.glob("*.ppt"))
            if pptx_files:
                print("💡 assets/input/ 폴더의 PPTX 파일:")
                for idx, file in enumerate(pptx_files, 1):
                    print(f"   {idx}. {file.name}")
                print()
        
        pptx_path = input("📂 PPTX 파일 경로를 입력하세요: ").strip()
        pptx_path = pptx_path.strip('"').strip("'")
    
    # 경로 처리
    file_path = Path(pptx_path)
    
    # 파일명만 입력한 경우 assets/input에서 검색
    if not file_path.is_absolute() and not file_path.exists():
        file_path = Path("assets/input") / pptx_path
    
    # 확장자 자동 추가
    if not file_path.suffix:
        file_path = file_path.with_suffix(".pptx")
    
    if not file_path.exists():
        raise FileNotFoundError(f"PPTX 파일을 찾을 수 없습니다: {file_path}")
    
    return file_path


def process_episode(
    episode: Dict,
    raw_data: List[Dict],
    folders: Dict[str, Path]
) -> Dict:
    """
    단일 에피소드를 처리합니다 (대본 생성 + 자산 생성).
    
    Args:
        episode (Dict): 에피소드 정보
        raw_data (List[Dict]): 전체 슬라이드 데이터
        folders (Dict[str, Path]): 프로젝트 폴더 구조
        
    Returns:
        Dict: 처리 결과 정보
    """
    episode_seq = episode["episode_seq"]
    title = episode["title"]
    start_slide_id = episode["start_slide_id"]
    end_slide_id = episode["end_slide_id"]
    
    # 에피소드별 폴더 생성
    ep_script_dir = folders["scripts"] / f"ep{episode_seq}"
    ep_assets_dir = folders["assets"] / f"ep{episode_seq}"
    ep_script_dir.mkdir(parents=True, exist_ok=True)
    ep_assets_dir.mkdir(parents=True, exist_ok=True)
    
    print("\n" + "=" * 70)
    print(f"🎬 에피소드 {episode_seq} 처리 시작")
    print("=" * 70)
    print(f"📌 제목: {title}")
    print(f"📍 슬라이드 범위: {start_slide_id} ~ {end_slide_id} ({end_slide_id - start_slide_id + 1}장)")
    print(f"🎯 타겟: {episode['target_audience']}")
    print(f"📂 스크립트 폴더: {ep_script_dir}")
    print(f"📂 자산 폴더: {ep_assets_dir}")
    print("=" * 70 + "\n")
    
    # 1. 해당 에피소드의 슬라이드만 추출
    episode_data = [
        slide for slide in raw_data
        if start_slide_id <= slide.get("slide_id", 0) <= end_slide_id
    ]
    
    print(f"📊 추출된 슬라이드: {len(episode_data)}개")
    
    if len(episode_data) == 0:
        print(f"⚠️  에피소드 {episode_seq}에 해당하는 슬라이드가 없습니다. 건너뜁니다.\n")
        return {
            "episode_seq": episode_seq,
            "status": "skipped",
            "reason": "no_slides"
        }
    
    print(f"⏳ 예상 소요 시간: 대본 생성(1분) + 자산 생성(2~5분)\n")
    
    # 2. 대본 생성 (Planner)
    try:
        print("=" * 70)
        print("📝 Phase 2: 대본 생성 (Planner)")
        print("=" * 70 + "\n")
        
        script_data = generate_script(
            episode_data,
            auto_segment=False  # preprocessor에서 이미 분할했으므로 비활성화
        )
        
        # 대본 저장
        script_path = ep_script_dir / "script.json"
        with open(script_path, "w", encoding="utf-8") as f:
            json.dump(script_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 대본 저장 완료: {script_path}\n")
        
    except Exception as e:
        print("\n" + "=" * 70)
        print(f"❌ 에피소드 {episode_seq} 대본 생성 실패")
        print("=" * 70)
        print(f"오류: {e}")
        print("=" * 70 + "\n")
        return {
            "episode_seq": episode_seq,
            "status": "failed",
            "stage": "planner",
            "error": str(e)
        }
    
    # 3. 자산 생성 (Generator)
    try:
        print("=" * 70)
        print("🎨 Phase 3: 자산 생성 (Generator)")
        print("=" * 70 + "\n")
        
        # 자산 생성 (output_dir을 ep_assets_dir로 지정)
        enriched_script = generate_assets(
            script_data,
            episode_data,
            output_dir=ep_assets_dir,
            use_ai_image=True
        )
        
        # 자산 정보 저장
        assets_path = ep_assets_dir / "assets.json"
        with open(assets_path, "w", encoding="utf-8") as f:
            json.dump(enriched_script, f, ensure_ascii=False, indent=2)
        
        print(f"💾 자산 정보 저장 완료: {assets_path}\n")
        
        # 통계 출력
        audio_count = sum(1 for s in enriched_script if s.get("audio_path"))
        image_count = sum(1 for s in enriched_script if s.get("image_path"))
        
        print(f"💾 자산 생성 완료: 오디오 {audio_count}개, 이미지 {image_count}개\n")
        
    except Exception as e:
        print("\n" + "=" * 70)
        print(f"❌ 에피소드 {episode_seq} 자산 생성 실패")
        print("=" * 70)
        print(f"오류: {e}")
        print("=" * 70 + "\n")
        return {
            "episode_seq": episode_seq,
            "status": "failed",
            "stage": "generator",
            "error": str(e)
        }
    
    # 4. 영상 렌더링 (Renderer)
    try:
        print("=" * 70)
        print("🎬 Phase 4: 영상 렌더링 (Renderer)")
        print("=" * 70 + "\n")
        
        # 출력 파일 경로
        output_video_path = folders["output"] / f"ep{episode_seq}_final.mp4"
        
        # 렌더링 실행
        video_path = render_episode(
            enriched_script,
            output_video_path,
            episode_name=f"Episode {episode_seq}",
            enable_ken_burns=True,
            enable_transitions=True
        )
        
        print(f"💾 최종 영상 저장 완료: {video_path}\n")
        
        print("\n" + "=" * 70)
        print(f"✅ 에피소드 {episode_seq} 완료!")
        print("=" * 70)
        print(f"📊 생성 통계:")
        print(f"   🎤 오디오: {audio_count}/{len(enriched_script)}개")
        print(f"   🖼️  이미지: {image_count}/{len(enriched_script)}개")
        print(f"   🎥 최종 영상: {video_path.name}")
        print(f"📁 출력 위치:")
        print(f"   📝 대본: {script_path}")
        print(f"   🎬 자산: {assets_path}")
        print(f"   🎥 영상: {video_path}")
        print("=" * 70 + "\n")
        
        return {
            "episode_seq": episode_seq,
            "status": "success",
            "script_path": str(script_path),
            "assets_path": str(assets_path),
            "video_path": str(video_path),
            "audio_count": audio_count,
            "image_count": image_count
        }
        
    except Exception as e:
        print("\n" + "=" * 70)
        print(f"❌ 에피소드 {episode_seq} 영상 렌더링 실패")
        print("=" * 70)
        print(f"오류: {e}")
        print("=" * 70 + "\n")
        return {
            "episode_seq": episode_seq,
            "status": "failed",
            "stage": "renderer",
            "error": str(e)
        }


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
        
        # 1. PPTX 파일 경로 입력
        pptx_path = get_pptx_path()
        base_filename = pptx_path.stem
        
        print(f"✅ 선택된 파일: {pptx_path.name}\n")
        
        # 프로젝트 폴더 구조 생성
        folders = create_project_structure(base_filename)
        
        print(f"📁 프로젝트 폴더: {folders['root'].name}\n")
        
        # 2. Phase 1: 파싱 (Parser)
        print("=" * 70)
        print("📄 Phase 1: PPT 파싱 (Parser)")
        print("=" * 70 + "\n")
        
        parsed_path = folders["parsing"] / "slides_data.json"
        images_dir = folders["parsing_images"]
        
        # 이미 파싱된 파일이 있는지 확인
        if parsed_path.exists():
            print(f"💡 이미 파싱된 파일을 발견했습니다: {parsed_path}")
            reparse = input("다시 파싱하시겠습니까? (y/N): ").strip().lower()
            
            if reparse == 'y':
                # 이미지 출력 디렉토리를 지정하여 파싱
                raw_data = parse_pptx(str(pptx_path), extract_imgs=True, images_output_dir=str(images_dir))
                with open(parsed_path, "w", encoding="utf-8") as f:
                    json.dump(raw_data, f, ensure_ascii=False, indent=2)
                print(f"💾 파싱 완료: {parsed_path}\n")
            else:
                with open(parsed_path, "r", encoding="utf-8") as f:
                    raw_data = json.load(f)
                print(f"✅ 기존 파싱 데이터 로드 완료\n")
        else:
            # 이미지를 지정된 폴더에 저장하도록 파싱
            raw_data = parse_pptx(str(pptx_path), extract_imgs=True, images_output_dir=str(images_dir))
            with open(parsed_path, "w", encoding="utf-8") as f:
                json.dump(raw_data, f, ensure_ascii=False, indent=2)
            print(f"💾 파싱 완료: {parsed_path}\n")
        
        print(f"📊 총 {len(raw_data)}개 슬라이드 추출됨\n")
        
        # 3. Phase 1.5: 에피소드 분할 (Preprocessor)
        print("=" * 70)
        print("🎬 Phase 1.5: 에피소드 분할 (Preprocessor)")
        print("=" * 70 + "\n")
        
        episodes_path = folders["episodes"] / "episodes_plan.json"
        
        # 이미 분할된 파일이 있는지 확인
        if episodes_path.exists():
            print(f"💡 이미 분할된 에피소드를 발견했습니다: {episodes_path}")
            resegment = input("다시 분할하시겠습니까? (y/N): ").strip().lower()
            
            if resegment == 'y':
                episodes = segment_episodes(raw_data)
                with open(episodes_path, "w", encoding="utf-8") as f:
                    json.dump(episodes, f, ensure_ascii=False, indent=2)
            else:
                with open(episodes_path, "r", encoding="utf-8") as f:
                    episodes = json.load(f)
                print(f"\n✅ 기존 에피소드 데이터 로드 완료")
                print(f"📊 총 {len(episodes)}개 에피소드\n")
        else:
            episodes = segment_episodes(raw_data)
            with open(episodes_path, "w", encoding="utf-8") as f:
                json.dump(episodes, f, ensure_ascii=False, indent=2)
        
        # 4. 각 에피소드별 처리
        print("\n" + "=" * 70)
        print(f"🚀 에피소드별 처리 시작 (총 {len(episodes)}개)")
        print("=" * 70)
        
        # 에피소드 목록 미리보기
        for ep in episodes:
            print(f"   {ep['episode_seq']}. {ep['title']} (슬라이드 {ep['start_slide_id']}~{ep['end_slide_id']})")
        
        print("=" * 70)
        print(f"⏳ 전체 예상 소요 시간: {len(episodes) * 3}~{len(episodes) * 6}분")
        print("=" * 70 + "\n")
        
        results = []
        
        for episode in episodes:
            result = process_episode(episode, raw_data, folders)
            results.append(result)
            
            # 중간 결과 출력 (간단히 - 위에서 이미 상세 출력)
            pass
        
        # 5. 최종 결과 요약
        print("\n" + "=" * 70)
        print("📊 최종 처리 결과")
        print("=" * 70)
        
        success_count = sum(1 for r in results if r["status"] == "success")
        failed_count = sum(1 for r in results if r["status"] == "failed")
        skipped_count = sum(1 for r in results if r["status"] == "skipped")
        
        print(f"\n✅ 성공: {success_count}개")
        for r in results:
            if r["status"] == "success":
                video_name = Path(r.get('video_path', '')).name if r.get('video_path') else '없음'
                print(f"   - 에피소드 {r['episode_seq']}: 오디오 {r['audio_count']}개, 이미지 {r['image_count']}개, 영상 {video_name}")
        
        if failed_count > 0:
            print(f"\n❌ 실패: {failed_count}개")
            for r in results:
                if r["status"] == "failed":
                    print(f"   - 에피소드 {r['episode_seq']}: {r.get('stage', 'unknown')} 단계 ({r.get('error', 'Unknown')[:50]}...)")
        
        if skipped_count > 0:
            print(f"\n⚠️  건너뜀: {skipped_count}개")
            for r in results:
                if r["status"] == "skipped":
                    print(f"   - 에피소드 {r['episode_seq']}: {r.get('reason', 'Unknown')}")
        
        print(f"\n📁 프로젝트 폴더: {folders['root']}")
        print("=" * 70 + "\n")
        
        # 결과 저장
        summary_path = folders["root"] / "summary.json"
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump({
                "total_episodes": len(episodes),
                "success": success_count,
                "failed": failed_count,
                "skipped": skipped_count,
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
