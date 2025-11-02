# backfill.py (과거 글 백필: ID 2000번부터 214번까지, 원본 제목 유지)

import requests
from bs4 import BeautifulSoup
import time
import os
import datetime
from dotenv import load_dotenv

# 💡 crawl.py에서 필요한 함수들을 임포트합니다.
from crawl import save_post_to_db, log_message

# .env 파일 로드
load_dotenv()
FORUM_URL = os.environ.get("FORUM_URL", "https://architect.drimage.com/forum/free/")

# --- ID 기반 설정 ---
LATEST_POST_ID = 215
BACKFILL_START_ID = 214 
POST_URL_TEMPLATE = "https://architect.drimage.com/forum/free/{post_id}"

# --- 크롤링 설정 ---
CRAWL_DELAY_SECONDS = 0.5
HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; ForumBackfillBot/1.0)'}

# 🚨 제목 추출 선택자: 실제 포럼 상세 페이지의 제목 CSS 선택자로 변경해야 합니다.
#    현재는 일반적인 가정 하에 'div.post_view_header h1'를 사용합니다.
TITLE_SELECTOR = 'div.post_view_header h1' 
CONTENT_SELECTORS = [
    'div.detail_editor', 'div.post_content', 'div.post_body', 'div.post_view_area',
]


def fetch_post_details_and_save(full_url, category):
    """
    단일 게시글을 크롤링하여 원본 제목과 내용으로 DB에 저장합니다.
    is_sent=1로 설정하여 알림을 방지합니다.
    """
    try:
        post_response = requests.get(full_url, headers=HEADERS, timeout=10)
        post_response.raise_for_status()
        post_soup = BeautifulSoup(post_response.text, 'html.parser')
        
        post_content = ""
        author = "익명"
        published_at = None

        # --- 1. 원본 제목 추출 ---
        title_element = post_soup.select_one(TITLE_SELECTOR)
        # 💡 추출 실패 시 임시 제목 대신, URL의 ID를 포함한 실패 메시지를 사용합니다.
        original_title = title_element.get_text(strip=True) if title_element else f"제목 추출 실패 (ID: {full_url.split('/')[-1]})"
        
        # --- 2. 데이터 추출 ---
        content_element = None
        for selector in CONTENT_SELECTORS:
            content_element = post_soup.select_one(selector)
            if content_element:
                break
        if content_element:
            post_content = content_element.get_text('\n', strip=True)
        
        author_span = post_soup.select_one('div.user_info_box span.user_info_text')
        if author_span:
            author = author_span.get_text(strip=True)

        time_span = post_soup.select_one('span.user_info_time')
        if time_span:
            published_at_str = time_span.get_text(strip=True)
            try:
                published_at = datetime.datetime.strptime(published_at_str, '%Y. %m. %d. %H:%M')
            except ValueError:
                log_message(f"⚠️ 날짜 파싱 실패: {published_at_str}")

        # --- 3. DB 저장 ---
        post_data = {
            'category': category,
            'title': original_title,
            'author': author,
            'content': post_content,
            'url': full_url,
            'published_at': published_at if published_at else datetime.datetime.now(),
            'is_send': 1 # 알림 방지를 위해 1로 설정
        }
        
        if save_post_to_db(post_data):
            log_message(f"✔️ DB 저장 성공 (ID: {full_url.split('/')[-1]}): {original_title[:30]}...")
            return True
        else:
            return False # 이미 존재하는 글 (중복)
            
    except Exception as e:
        log_message(f"❌ 상세 크롤링 오류 ({full_url}): {e}")
        return False


def backfill_posts_loop():
    log_message("--- 🏁 ID 기반 과거 게시글 백필(Backfill) 작업 시작 ---")
    
    total_newly_saved = 0
    total_posts_checked = 0
    
    # 2000번부터 214번까지 역순으로 순회
    for post_id in range(LATEST_POST_ID, BACKFILL_START_ID - 1, -1):
        full_url = POST_URL_TEMPLATE.format(post_id=post_id)
        
        time.sleep(CRAWL_DELAY_SECONDS)
        
        try:
            # 원본 제목을 추출하기 위해 initial_title 인수를 제거하고 호출
            if fetch_post_details_and_save(full_url, "자유게시판"):
                total_newly_saved += 1
            
            total_posts_checked += 1
            
        except Exception as e:
            log_message(f"❌ 크롤링 루프 중 치명적 오류 (ID {post_id}): {e}")
            break 

    log_message(f"--- 🏁 백필 작업 완료. 총 {total_posts_checked}개 ID 확인, {total_newly_saved}개 신규 글 저장. ---")

if __name__ == "__main__":
    backfill_posts_loop()
