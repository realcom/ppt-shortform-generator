"""
kin_collector.py - 네이버 지식인 수집 모듈 (Phase 1-B)

네이버 지식인 검색 API를 사용하여 인기 질문을 수집하고,
해당 질문의 본문과 채택 답변을 크롤링하여 JSON 형식으로 저장합니다.

Usage:
    from src.kin_collector import collect_kin_data
    
    results = collect_kin_data(
        query="무릎 통증",
        max_results=1000
    )
"""

import sys
import io
import json
import time
import requests
from pathlib import Path
from typing import List, Dict, Optional
from bs4 import BeautifulSoup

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


class KinCollector:
    """네이버 지식인 수집기"""
    
    BASE_URL = "https://openapi.naver.com/v1/search/kin.json"
    
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        max_results: int = config.config.KIN_MAX_RESULTS,
        request_delay: float = config.config.KIN_REQUEST_DELAY,
        sort_mode: str = config.config.KIN_SORT_MODE,
        require_api_key: bool = True
    ):
        """
        Args:
            client_id: 네이버 API Client ID (기본값: config에서 로드)
            client_secret: 네이버 API Client Secret (기본값: config에서 로드)
            max_results: 수집할 최대 질문 개수
            request_delay: API 요청 간 딜레이(초)
            sort_mode: 정렬 방식 (sim: 정확도, date: 날짜, point: 평점)
            require_api_key: API 키 필수 여부 (URL 직접 크롤링 시 False)
        """
        self.client_id = client_id or config.config.NAVER_CLIENT_ID
        self.client_secret = client_secret or config.config.NAVER_CLIENT_SECRET
        self.max_results = max_results
        self.request_delay = request_delay
        self.sort_mode = sort_mode
        
        # HTTP 요청 헤더 설정 (크롤링용)
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # API 키 검증 (필요한 경우만)
        if require_api_key and (not self.client_id or not self.client_secret):
            raise ValueError(
                "네이버 API 키가 설정되지 않았습니다. "
                ".env 파일에 NAVER_CLIENT_ID와 NAVER_CLIENT_SECRET을 추가하세요."
            )
    
    def convert_to_mobile_url(self, pc_url: str) -> str:
        """
        PC 버전 URL을 모바일 버전 URL로 변환합니다.
        
        Args:
            pc_url: PC 버전 URL (예: https://kin.naver.com/qna/detail.naver?...)
            
        Returns:
            모바일 버전 URL (예: https://m.kin.naver.com/qna/dirs/70306/docs/491346875)
        """
        import re
        from urllib.parse import urlparse, parse_qs
        
        # URL 파싱
        parsed = urlparse(pc_url)
        query_params = parse_qs(parsed.query)
        
        # dirId와 docId 추출
        dir_id = query_params.get('dirId', [''])[0]
        doc_id = query_params.get('docId', [''])[0]
        
        if dir_id and doc_id:
            # 모바일 URL 형식으로 변환
            return f"https://m.kin.naver.com/qna/dirs/{dir_id}/docs/{doc_id}"
        else:
            # 변환 실패 시 원본 반환
            return pc_url
    
    def search_kin(
        self,
        query: str,
        display: int = 100,
        start: int = 1
    ) -> Dict:
        """
        네이버 지식인 검색 API 호출
        
        Args:
            query: 검색어 (UTF-8)
            display: 한 번에 가져올 결과 개수 (최대 100)
            start: 시작 위치 (1~1000)
        
        Returns:
            API 응답 JSON (dict)
        
        Raises:
            requests.HTTPError: API 호출 실패 시
        """
        headers = {
            "X-Naver-Client-Id": self.client_id,
            "X-Naver-Client-Secret": self.client_secret
        }
        
        params = {
            "query": query,
            "display": min(display, 100),  # 최대 100개
            "start": start,
            "sort": self.sort_mode
        }
        
        try:
            response = requests.get(
                self.BASE_URL,
                headers=headers,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"❌ API 요청 실패: {e}")
            raise
    
    def fetch_single_question(self, url: str) -> Optional[Dict]:
        """
        단일 지식인 질문 URL에서 질문 본문과 답변을 크롤링합니다.
        
        Args:
            url: 지식인 질문 URL (PC 또는 모바일)
        
        Returns:
            Dict: {"title": "...", "question": "...", "answer": "...", "link": "..."}
            None: 크롤링 실패 시
        """
        try:
            # PC URL을 모바일 URL로 변환
            mobile_url = self.convert_to_mobile_url(url)
            
            print(f"📡 URL 크롤링 중: {mobile_url}")
            
            # URL 접속
            response = requests.get(mobile_url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # __NEXT_DATA__ 스크립트 태그 찾기
            next_data_script = soup.find('script', id='__NEXT_DATA__', type='application/json')
            
            if not next_data_script:
                print(f"  ⚠️  __NEXT_DATA__ 스크립트를 찾을 수 없습니다.")
                return None
            
            # JSON 파싱
            import json as json_lib
            next_data = json_lib.loads(next_data_script.string)
            
            # 질문 본문 추출
            queries = next_data['props']['pageProps']['dehydratedState']['queries']
            detail_query = queries[0]['state']['data']['detail']
            
            # 제목 추출 (여러 경로 시도)
            title = ""
            question_obj = detail_query.get('question', {})
            
            # subject 필드 확인
            if 'subject' in question_obj:
                title = question_obj['subject']
            # 또는 제목이 다른 경로에 있을 수 있음
            elif 'title' in question_obj:
                title = question_obj['title']
            
            # title이 여전히 없으면 질문의 첫 줄 사용
            if not title:
                question_html = question_obj.get('contents', '')
                if question_html:
                    question_soup = BeautifulSoup(question_html, 'html.parser')
                    question_text = question_soup.get_text(strip=True)
                    # 첫 줄을 title로 사용 (최대 100자)
                    title = question_text.split('\n')[0][:100] if question_text else ""
            
            # 질문 본문 (HTML 태그 제거)
            question_html = question_obj.get('contents', '')
            question_soup = BeautifulSoup(question_html, 'html.parser')
            question = question_soup.get_text(strip=True)
            
            # 답변 추출 (우선순위: expertiseAnswers > bestAnswers > normalAnswers)
            answer_html = None
            answer_type = ""
            
            if detail_query.get('expertiseAnswers') and len(detail_query['expertiseAnswers']) > 0:
                answer_html = detail_query['expertiseAnswers'][0]['contents']
                answer_type = "전문가"
            elif detail_query.get('bestAnswers') and len(detail_query['bestAnswers']) > 0:
                answer_html = detail_query['bestAnswers'][0]['contents']
                answer_type = "채택"
            elif detail_query.get('normalAnswers') and len(detail_query['normalAnswers']) > 0:
                answer_html = detail_query['normalAnswers'][0]['contents']
                answer_type = "일반"
            
            if answer_html:
                answer_soup = BeautifulSoup(answer_html, 'html.parser')
                answer = answer_soup.get_text(strip=True)
                
                result = {
                    "title": title,
                    "question": question,
                    "answer": answer,
                    "link": url
                }
                
                print(f"  ✅ 추출 완료: 질문({len(question)}자) + 답변({len(answer)}자, {answer_type})")
                return result
            else:
                print(f"  ⚠️  답변이 없습니다.")
                return None
                
        except Exception as e:
            print(f"  ❌ 크롤링 실패: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def fetch_kin_content(self, url: str) -> Dict[str, str]:
        """
        네이버 지식인 페이지에서 질문 본문과 채택 답변을 크롤링
        
        ⚠️ Deprecated: fetch_single_question()을 사용하세요.
        
        Args:
            url: 지식인 질문 URL
        
        Returns:
            {"question": "...", "answer": "..."}
        """
        result = self.fetch_single_question(url)
        if result:
            return {
                "question": result.get("question", ""),
                "answer": result.get("answer", "")
            }
        return {"question": "", "answer": ""}
    
    def collect(
        self,
        query: str,
        max_items: Optional[int] = None
    ) -> List[Dict]:
        """
        네이버 지식인 데이터 수집 (API + 크롤링)
        
        Args:
            query: 검색어
            max_items: 수집할 최대 개수 (기본값: self.max_results)
        
        Returns:
            [{
                "title": "질문 제목",
                "question": "질문 본문",
                "answer": "채택 답변",
                "link": "URL"
            }, ...]
        """
        max_items = max_items or self.max_results
        
        print("\n" + "=" * 70)
        print("🔍 네이버 지식인 데이터 수집 시작")
        print("=" * 70)
        print(f"📌 검색어: '{query}'")
        print(f"🎯 목표: {max_items}개")
        print(f"📊 정렬: {self.sort_mode}")
        print("=" * 70 + "\n")
        
        collected_items = []
        start = 1
        display = 100  # 한 번에 100개씩
        
        # Step 1: API로 질문 목록 수집
        print("📡 Step 1: API로 질문 목록 수집 중...")
        
        while len(collected_items) < max_items:
            try:
                print(f"  ⏳ API 요청 중... (start={start}, display={display})")
                
                result = self.search_kin(query, display=display, start=start)
                
                total = result.get('total', 0)
                items = result.get('items', [])
                
                if not items:
                    print(f"  ℹ️  더 이상 결과가 없습니다. (총 {total}개 존재)")
                    break
                
                # 중복 제거하며 추가
                for item in items:
                    if len(collected_items) >= max_items:
                        break
                    
                    # HTML 태그 제거 (title에 <b> 태그가 있을 수 있음)
                    title = BeautifulSoup(item['title'], 'html.parser').get_text()
                    link = item['link']
                    description = item.get('description', '')  # description 추가
                    
                    # 중복 체크
                    if any(x['link'] == link for x in collected_items):
                        continue
                    
                    collected_items.append({
                        "title": title,
                        "link": link,
                        "description": description,  # description 저장
                        "question": "",
                        "answer": ""
                    })
                
                print(f"  ✅ 수집: {len(items)}개 (누적: {len(collected_items)}개)")
                
                # 다음 페이지로
                start += display
                
                # API 호출 제한 대응 (딜레이)
                time.sleep(self.request_delay)
                
                # 최대 시작 위치 제한 (1000)
                if start > 1000:
                    print(f"  ℹ️  API 최대 범위 도달 (start=1000)")
                    break
                    
            except Exception as e:
                print(f"  ❌ API 호출 중 오류: {e}")
                break
        
        print(f"\n✅ API 수집 완료: 총 {len(collected_items)}개\n")
        
        # Step 2: 각 질문의 본문과 답변 크롤링 (__NEXT_DATA__ JSON 파싱)
        print("🕷️  Step 2: __NEXT_DATA__ JSON에서 질문/답변 추출 중...\n")
        
        final_results = []
        
        for idx, item in enumerate(collected_items, 1):
            print(f"  [{idx}/{len(collected_items)}] {item['title'][:50]}...")
            
            try:
                # PC URL을 모바일 URL로 변환
                mobile_url = self.convert_to_mobile_url(item['link'])
                
                # URL 접속
                response = requests.get(mobile_url, headers=self.headers, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # __NEXT_DATA__ 스크립트 태그 찾기
                next_data_script = soup.find('script', id='__NEXT_DATA__', type='application/json')
                
                if not next_data_script:
                    print(f"    ⚠️  __NEXT_DATA__ 스크립트를 찾을 수 없습니다.")
                    continue
                
                # JSON 파싱
                import json as json_lib
                next_data = json_lib.loads(next_data_script.string)
                
                # 질문 본문 추출
                queries = next_data['props']['pageProps']['dehydratedState']['queries']
                detail_query = queries[0]['state']['data']['detail']
                
                # 질문 본문 (HTML 태그 제거)
                question_html = detail_query['question']['contents']
                question_soup = BeautifulSoup(question_html, 'html.parser')
                question = question_soup.get_text(strip=True)
                
                # 답변 추출 (우선순위: expertiseAnswers > bestAnswers > normalAnswers)
                answer_html = None
                answer_type = ""
                
                if detail_query.get('expertiseAnswers') and len(detail_query['expertiseAnswers']) > 0:
                    answer_html = detail_query['expertiseAnswers'][0]['contents']
                    answer_type = "전문가"
                elif detail_query.get('bestAnswers') and len(detail_query['bestAnswers']) > 0:
                    answer_html = detail_query['bestAnswers'][0]['contents']
                    answer_type = "채택"
                elif detail_query.get('normalAnswers') and len(detail_query['normalAnswers']) > 0:
                    answer_html = detail_query['normalAnswers'][0]['contents']
                    answer_type = "일반"
                
                if answer_html:
                    answer_soup = BeautifulSoup(answer_html, 'html.parser')
                    answer = answer_soup.get_text(strip=True)
                    
                    item['question'] = question
                    item['answer'] = answer
                    final_results.append(item)
                    
                    print(f"    ✅ 추출 완료: 질문({len(question)}자) + 답변({len(answer)}자, {answer_type})")
                else:
                    print(f"    ⚠️  답변이 없습니다.")
                
            except Exception as e:
                print(f"    ❌ 크롤링 실패: {e}")
            
            # 서버 부하 방지 딜레이
            time.sleep(self.request_delay)
        
        # 유효한 결과만 필터링 (질문과 답변이 모두 있는 것)
        valid_items = [
            item for item in final_results
            if item.get('question') and item.get('answer')
        ]
        
        print("\n" + "=" * 70)
        print(f"🎉 수집 완료!")
        print(f"  - API 수집: {len(collected_items)}개")
        print(f"  - 크롤링 성공: {len(final_results)}개")
        print(f"  - 유효 데이터: {len(valid_items)}개 (질문+답변 모두 있음)")
        print("=" * 70 + "\n")
        
        return valid_items


def collect_kin_data(
    query: str,
    max_results: int = config.config.KIN_MAX_RESULTS,
    output_path: Optional[Path] = None
) -> List[Dict]:
    """
    네이버 지식인 데이터를 수집하고 JSON 파일로 저장
    
    Args:
        query: 검색어 또는 URL
        max_results: 수집할 최대 개수 (URL인 경우 무시)
        output_path: 저장 경로 (기본값: assets/temp/kin_raw.json)
    
    Returns:
        수집된 데이터 리스트
    
    Example:
        >>> results = collect_kin_data("무릎 통증", max_results=100)
        >>> print(f"수집 완료: {len(results)}개")
        
        >>> # URL 직접 처리
        >>> results = collect_kin_data("https://kin.naver.com/qna/detail.naver?...")
    """
    # URL인지 검색어인지 확인
    is_url = query.startswith('http://') or query.startswith('https://')
    
    # URL인 경우 API 키 불필요, 검색어인 경우 API 키 필요
    collector = KinCollector(max_results=max_results, require_api_key=not is_url)
    
    if is_url:
        # 단일 URL 처리
        result = collector.fetch_single_question(query)
        results = [result] if result else []
    else:
        # 검색어로 수집
        results = collector.collect(query)
    
    # 저장
    if output_path is None:
        output_path = Path("assets/temp/kin_raw.json")
    else:
        # 문자열인 경우 Path 객체로 변환
        output_path = Path(output_path) if isinstance(output_path, str) else output_path
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"💾 저장 완료: {output_path}")
    print(f"📊 파일 크기: {output_path.stat().st_size / 1024:.1f} KB\n")
    
    return results


if __name__ == "__main__":
    # Windows 콘솔 UTF-8 출력 설정
    if sys.platform == 'win32' and hasattr(sys.stdout, 'buffer'):
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    
    # 테스트 실행
    print("🧪 네이버 지식인 수집기 테스트\n")
    
    # 설정 검증
    if not config.config.NAVER_CLIENT_ID or not config.config.NAVER_CLIENT_SECRET:
        print("❌ 네이버 API 키가 설정되지 않았습니다.")
        print("💡 .env 파일에 다음을 추가하세요:")
        print("   NAVER_CLIENT_ID=your_client_id")
        print("   NAVER_CLIENT_SECRET=your_client_secret")
        sys.exit(1)
    
    # 소규모 테스트 (10개만 수집)
    test_query = input("검색어를 입력하세요 (예: 무릎 통증): ").strip()
    if not test_query:
        test_query = "무릎 통증"
    
    results = collect_kin_data(
        query=test_query,
        max_results=10,  # 테스트용 소량
        output_path=Path("assets/temp/kin_test.json")
    )
    
    print(f"\n✅ 테스트 완료: {len(results)}개 수집")
    
    if results:
        print("\n📋 첫 번째 결과 샘플:")
        print(f"  제목: {results[0]['title']}")
        print(f"  질문: {results[0]['question'][:100]}...")
        print(f"  답변: {results[0]['answer'][:100]}...")
