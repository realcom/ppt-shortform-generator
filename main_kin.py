"""
main_kin.py - 네이버 지식인 → 숏폼 영상 변환 파이프라인

네이버 지식인 데이터를 수집하여 60초 숏폼 영상으로 변환하는 메인 파이프라인

전체 프로세스:
1. Collector: 네이버 지식인 API + 크롤링으로 질문/답변 수집
2. Processor: 수집된 데이터를 숏폼 대본으로 변환 (Gemini)
3. Generator: 오디오(TTS) + 이미지 생성
4. Renderer: 최종 영상 렌더링 (MP4)
"""

import sys
import io
# Windows 콘솔 UTF-8 출력 설정
if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except (AttributeError, ValueError):
        pass

import json
from pathlib import Path
from typing import Dict, List
from datetime import datetime
from dotenv import load_dotenv

from src.config import config
from src.kin_collector import collect_kin_data
from src.kin_processor import process_kin_to_script
from src.asset_creator import generate_assets
from src.renderer import render_episode


def create_kin_project_structure(query: str, base_dir: Path = Path("assets/temp")) -> Dict[str, Path]:
    """
    네이버 지식인 프로젝트 폴더 구조를 생성합니다.
    
    Args:
        query (str): 검색어 (폴더명에 사용)
        base_dir (Path): 기본 디렉토리
        
    Returns:
        Dict[str, Path]: 각 단계별 폴더 경로
    """
    # 날짜 기반 프로젝트 폴더명
    date_str = datetime.now().strftime("%Y%m%d")
    # 검색어를 파일명으로 안전하게 변환
    safe_query = "".join(c if c.isalnum() or c in [' ', '_'] else '_' for c in query)
    safe_query = safe_query.strip().replace(' ', '_')[:30]  # 최대 30자
    project_name = f"kin_{safe_query}_{date_str}"
    project_root = base_dir / project_name
    
    # 단계별 폴더 구조
    folders = {
        "root": project_root,
        "collection": project_root / "01_collection",
        "scripts": project_root / "02_scripts",
        "assets": project_root / "03_assets",
        "output": Path("assets/output") / project_name,
    }
    
    # 폴더 생성
    for folder_path in folders.values():
        folder_path.mkdir(parents=True, exist_ok=True)
    
    return folders


def print_banner():
    """메인 배너 출력"""
    print("\n" + "=" * 70)
    print("🔍 Naver Kin to Shorts Converter")
    print("=" * 70)
    print("📌 네이버 지식인 → 60초 숏폼 영상 자동 변환 시스템")
    print("=" * 70 + "\n")


def main():
    """메인 파이프라인 실행"""
    try:
        # .env 파일 로드
        load_dotenv()
        
        # 설정 검증
        if not config.validate():
            print("\n⚠️  .env 파일을 확인하고 필수 API 키를 설정해주세요.")
            sys.exit(1)
        
        # 네이버 API 키 검증
        if not config.NAVER_CLIENT_ID or not config.NAVER_CLIENT_SECRET:
            print("\n❌ 네이버 API 키가 설정되지 않았습니다.")
            print("💡 .env 파일에 다음을 추가하세요:")
            print("   NAVER_CLIENT_ID=your_client_id")
            print("   NAVER_CLIENT_SECRET=your_client_secret")
            print("\n📖 네이버 개발자 센터에서 API 키를 발급받을 수 있습니다:")
            print("   https://developers.naver.com/apps/#/register")
            sys.exit(1)
        
        # 배너 출력
        print_banner()
        
        # 1. 검색어 입력
        print("=" * 70)
        print("🔍 Step 1: 네이버 지식인 검색")
        print("=" * 70 + "\n")
        
        query = input("🔎 검색어를 입력하세요 (예: 무릎 통증): ").strip()
        
        if not query:
            print("❌ 검색어를 입력해야 합니다.")
            sys.exit(1)
        
        print(f"✅ 검색어: '{query}'\n")
        
        # 수집 개수 입력
        default_max = config.KIN_MAX_RESULTS
        max_input = input(f"📊 최대 수집 개수 (기본값 {default_max}, Enter로 스킵): ").strip()
        max_results = int(max_input) if max_input else default_max
        
        print(f"✅ 최대 수집 개수: {max_results}개\n")
        
        # 프로젝트 폴더 구조 생성
        folders = create_kin_project_structure(query)
        print(f"📁 프로젝트 폴더: {folders['root'].name}\n")
        
        # 2. Phase 1-B: 데이터 수집 (Collector)
        print("=" * 70)
        print("📡 Phase 1-B: 네이버 지식인 데이터 수집")
        print("=" * 70 + "\n")
        
        collection_path = folders["collection"] / "kin_raw.json"
        
        # 이미 수집된 파일이 있는지 확인
        if collection_path.exists():
            print(f"💡 이미 수집된 데이터를 발견했습니다: {collection_path}")
            recollect = input("다시 수집하시겠습니까? (y/N): ").strip().lower()
            
            if recollect == 'y':
                kin_data = collect_kin_data(
                    query=query,
                    max_results=max_results,
                    output_path=collection_path
                )
            else:
                with open(collection_path, "r", encoding="utf-8") as f:
                    kin_data = json.load(f)
                print(f"\n✅ 기존 데이터 로드 완료: {len(kin_data)}개\n")
        else:
            kin_data = collect_kin_data(
                query=query,
                max_results=max_results,
                output_path=collection_path
            )
        
        if not kin_data:
            print("❌ 수집된 데이터가 없습니다.")
            sys.exit(1)
        
        print(f"📊 유효 데이터: {len(kin_data)}개\n")
        
        # 3. Phase 2-B: 대본 생성 (Processor)
        print("=" * 70)
        print("📝 Phase 2-B: 숏폼 대본 생성")
        print("=" * 70 + "\n")
        
        # 에피소드 제목 입력
        default_title = f"{query} - 꼭 알아야 할 것들"
        episode_title = input(f"📌 에피소드 제목 (기본값: {default_title}, Enter로 스킵): ").strip()
        if not episode_title:
            episode_title = default_title
        
        print(f"✅ 에피소드 제목: {episode_title}\n")
        
        script_path = folders["scripts"] / "script.json"
        
        # 이미 생성된 대본이 있는지 확인
        if script_path.exists():
            print(f"💡 이미 생성된 대본을 발견했습니다: {script_path}")
            regenerate = input("다시 생성하시겠습니까? (y/N): ").strip().lower()
            
            if regenerate == 'y':
                script_data = process_kin_to_script(
                    kin_data=kin_data[:10],  # 상위 10개만 사용
                    episode_title=episode_title
                )
                with open(script_path, "w", encoding="utf-8") as f:
                    json.dump(script_data, f, ensure_ascii=False, indent=2)
                print(f"💾 대본 저장 완료: {script_path}\n")
            else:
                with open(script_path, "r", encoding="utf-8") as f:
                    script_data = json.load(f)
                print(f"✅ 기존 대본 로드 완료\n")
        else:
            script_data = process_kin_to_script(
                kin_data=kin_data[:10],
                episode_title=episode_title
            )
            with open(script_path, "w", encoding="utf-8") as f:
                json.dump(script_data, f, ensure_ascii=False, indent=2)
            print(f"💾 대본 저장 완료: {script_path}\n")
        
        # 4. Phase 3: 자산 생성 (Generator)
        print("=" * 70)
        print("🎨 Phase 3: 멀티미디어 자산 생성")
        print("=" * 70 + "\n")
        
        assets_dir = folders["assets"]
        assets_dir.mkdir(parents=True, exist_ok=True)
        
        # asset_creator는 리스트 형태의 script_data를 받습니다
        # (지식인 데이터는 PPT 이미지가 없으므로 AI 이미지 생성만 사용)
        try:
            enriched_script = generate_assets(
                script_data,  # script_data는 이미 씬 리스트
                [],  # 빈 슬라이드 데이터 (PPT 없음)
                output_dir=assets_dir,
                use_ai_image=True  # 항상 AI 이미지 생성
            )
            
            # 자산 정보 저장
            assets_path = assets_dir / "assets.json"
            with open(assets_path, "w", encoding="utf-8") as f:
                json.dump(enriched_script, f, ensure_ascii=False, indent=2)
            
            print(f"💾 자산 정보 저장 완료: {assets_path}\n")
            
            # 통계 출력
            audio_count = sum(1 for s in enriched_script if s.get("audio_path"))
            image_count = sum(1 for s in enriched_script if s.get("image_path"))
            
            print(f"✅ 자산 생성 완료:")
            print(f"   🎤 오디오: {audio_count}개")
            print(f"   🖼️  이미지: {image_count}개\n")
            
        except Exception as e:
            print(f"\n❌ 자산 생성 실패: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
        
        # 5. Phase 4: 영상 렌더링 (Renderer)
        print("=" * 70)
        print("🎬 Phase 4: 최종 영상 렌더링")
        print("=" * 70 + "\n")
        
        output_video_path = folders["output"] / "final.mp4"
        
        try:
            video_path = render_episode(
                enriched_script,
                output_video_path,
                episode_name=episode_title,
                enable_ken_burns=True,
                enable_subtitles=True,  # 자막 활성화
                sequential_subtitles=True  # 순차 자막 활성화
            )
            
            print(f"💾 최종 영상 저장 완료: {video_path}\n")
            
        except Exception as e:
            print(f"\n❌ 영상 렌더링 실패: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
        
        # 6. 최종 결과 요약
        print("\n" + "=" * 70)
        print("🎉 모든 처리가 완료되었습니다!")
        print("=" * 70)
        print(f"\n📊 생성 결과:")
        print(f"   🔍 검색어: {query}")
        print(f"   📌 제목: {episode_title}")
        print(f"   📚 수집 데이터: {len(kin_data)}개")
        print(f"   🎤 오디오: {audio_count}개")
        print(f"   🖼️  이미지: {image_count}개")
        print(f"   🎥 최종 영상: {video_path.name}")
        
        print(f"\n📁 출력 위치:")
        print(f"   📝 대본: {script_path}")
        print(f"   🎬 자산: {assets_path}")
        print(f"   🎥 영상: {video_path}")
        print(f"   📂 프로젝트: {folders['root']}")
        print("=" * 70 + "\n")
        
        # 결과 저장
        summary_path = folders["root"] / "summary.json"
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump({
                "query": query,
                "episode_title": episode_title,
                "collection_count": len(kin_data),
                "audio_count": audio_count,
                "image_count": image_count,
                "video_path": str(video_path),
                "status": "success"
            }, f, ensure_ascii=False, indent=2)
        
        print(f"💾 처리 결과 요약 저장: {summary_path}\n")
        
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
