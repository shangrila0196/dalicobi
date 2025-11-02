# crawler-at.py (최종 안정화 버전: 이중 try-except 구조 및 절대 시간 파싱 복원)

import requests
from bs4 import BeautifulSoup
import os
import json
import datetime
from dotenv import load_dotenv
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import pymysql
import pymysql.cursors
import config
from logger_config import logger



GLOBAL_ALERT_KEYWORDS=config.ALERT_KEYWORDS
print(GLOBAL_ALERT_KEYWORDS)

# 로그에 시간 추가
def log_message(message):
    """현재 시간을 포함하여 메시지를 출력합니다."""
    timestamp = datetime.datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    print(f"{timestamp} {message}")


# .env 파일 로드
load_dotenv()

# --- 설정 변수 ---
SLACK_BOT_TOKEN = os.environ.get("SLACK_BOT_TOKEN")
SLACK_CHANNEL_ID = os.environ.get("SLACK_CHANNEL_ID")
FORUM_URL = "https://architect.drimage.com/forum"

# MySQL 설정
DB_HOST = os.environ.get("DB_HOST")
DB_USER = os.environ.get("DB_USER")
DB_PASSWORD = os.environ.get("DB_PASSWORD")
DB_NAME = os.environ.get("DB_NAME")

if not all([SLACK_BOT_TOKEN, SLACK_CHANNEL_ID, DB_HOST, DB_USER, DB_PASSWORD, DB_NAME]):
    raise ValueError("필요한 환경 변수(Slack 또는 DB)가 설정되지 않았습니다.")

# Slack 클라이언트 초기화
slack_client = WebClient(token=SLACK_BOT_TOKEN)

# 본문 내용의 유력한 CSS 선택자 목록
CONTENT_SELECTORS = [
    'div.detail_editor p',
    'div.detail_editor',
    'div.post_view_area'
]

# --- DB 연결 함수 ---
def get_db_connection():
    """MySQL 데이터베이스 연결을 설정하고 반환합니다."""
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )

# --- DB에 데이터 저장하는 함수 ---
def save_post_to_db(post_data):
    """게시글 데이터를 DB에 저장합니다. URL 중복 시 삽입을 건너뛰며 is_sent=0으로 기록됩니다."""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            sql = """
            INSERT INTO posts (category, title, author, content, url, published_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE title=title;
            """
            cursor.execute(sql, (
                post_data['category'],
                post_data['title'],
                post_data['author'],
                post_data['content'],
                post_data['url'],
                post_data['published_at']
            ))
        conn.commit()
        return cursor.rowcount > 0  # 새로 삽입되었는지 확인
    except pymysql.err.IntegrityError as e:
        if e.args[0] == 1062:
            return False # 중복된 URL
        raise e
    except Exception as e:
        print(f"❌ DB 저장 오류 발생: {e}")
        return False
    finally:
        if conn:
            conn.close()

# --- DB의 is_sent 상태 업데이트 함수 ---
def update_sent_status(url, is_sent_status):
    """특정 게시글의 Slack 전송 상태(is_sent)를 업데이트합니다."""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            sql = "UPDATE posts SET is_sent = %s WHERE url = %s"
            cursor.execute(sql, (is_sent_status, url))
        conn.commit()
    except Exception as e:
        print(f"❌ Slack 전송 상태 업데이트 오류 ({url}): {e}")
    finally:
        if conn:
            conn.close()



def get_alert_posts_from_db():
    """
    is_sent=0인 글 중, 키워드가 포함된 글만 DB에서 필터링하여 가져옵니다.
    """
    # 💡 전역 변수 GLOBAL_ALERT_KEYWORDS를 참조합니다.
    alert_keywords = globals().get('GLOBAL_ALERT_KEYWORDS', [])
    
    if not alert_keywords:
        logger.warning("⚠️ 키워드 목록이 비어있어 Slack 알림 대상을 조회하지 않습니다.")
        return []

    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            like_conditions = []
            sql_params = []
            
            # 각 키워드에 대해 title OR content를 검사하는 LIKE 절을 생성
            for keyword in alert_keywords:
                # 💡 MySQL에서 소문자 변환 후 LIKE 조건 사용
                like_conditions.append("(LOWER(title) LIKE %s OR LOWER(content) LIKE %s)") 
                # 소문자로 변환된 키워드를 SQL 매개변수에 전달
                sql_params.extend([f"%{keyword.lower()}%", f"%{keyword.lower()}%"]) 
                
            # 조건들을 OR로 연결
            where_clause = " OR ".join(like_conditions)
            
            # 💡 is_sent = 0 이면서 키워드 조건에 맞는 글만 선택
            sql = f"""
                SELECT * FROM posts 
                WHERE is_sent = 0 AND ({where_clause})
                ORDER BY published_at ASC
            """
            
            # 💡 sql_params 리스트를 튜플로 변환하여 전달 (cursor.execute 요구사항)
            cursor.execute(sql, tuple(sql_params)) 
            posts = cursor.fetchall()
            
            logger.info(f"🔍 DB에서 키워드 감지 글 {len(posts)}개 조회 완료.")
            return posts

    except Exception as e:
        logger.error(f"❌ 키워드 필터링 DB 조회 오류: {e}", exc_info=True)
        return []
    finally:
        if conn:
            conn.close()




# --- 봇을 사용하여 메시지 전송하는 함수 (Slack 인용구) ---
def send_slack_notification(category, title, url, content, author, published_at, matched_keywords=None):
    """키워드 강조 및 색상 표시 버전 Slack 알림"""
    if matched_keywords is None:
        matched_keywords = []

    linked_title = f"<{url}|{title}>"
    published_time_str = published_at.strftime('%Y. %m. %d. %H:%M')
    url_text_for_unfurl = url

    # 키워드 강조
    for kw in matched_keywords:
        content = content.replace(kw, f"`{kw}`")

    color = "#FF5733" if matched_keywords else "#AAAAAA"
    quoted_content ="\n".join([f" {line}" for line in content.split('\n')])
     # 최종 Slack 메시지 구성
    message_text = (
        f":달이: [키워드 게시글 알랴줌] :코비: \n\n"
        f" *게시판 종류:* {category}\n"
        f" *제목:* {linked_title}\n"
        f" *작성자:* {author}\n"
        f" *작성시간:* {published_time_str}\n"
        f" ----------------------------------------\n"
        #f"*내용 :*\n{content[:150]}...\n"  # ✅ 일부만 표시
        f" *내용 :* \n{quoted_content[:150]}\n"
        f" ----------------------------------------\n"
        #f" *URL :* \n{url}\n"

    )

    color = "#FF5733" if matched_keywords else "#AAAAAA"  # 키워드 매칭 시 빨강, 없으면 회색
    try:
        slack_client.chat_postMessage(
            channel=SLACK_CHANNEL_ID,
            text=url,  # ✅ 여기에 링크를 직접 넣으면 unfurl이 동작함
            attachments=[
                {
                    "color": color,
                    # message_text를 attachment의 text 필드로 사용합니다.
                    "text": message_text,
                    "mrkdwn_in": ["text"],

                    # 💡 fallback을 사용하여 경고 메시지를 제거합니다. (optional)
                    "fallback": f"[{category}] {title}"
                }
            ],
            unfurl_links=True,
            unfurl_media=True
        )




        print(f"✅ Slack 알림 성공: {title}")
        update_sent_status(url, 1)
        return True

    except Exception as e:
        print(f"❌ Slack 전송 오류 ({title}): {e}")
        return False





# --- DB에 저장되었지만 아직 전송되지 않은 글을 가져오는 함수 ---
def get_unsent_posts():
    """DB에서 is_sent=0 인 게시글 목록을 가져옵니다. (최신 글 우선)"""
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            # published_at DESC: 가장 최신 글부터 Slack 알림을 보내도록 정렬
            sql = "SELECT category, title, url, content, author, published_at FROM posts WHERE is_sent = 0 ORDER BY published_at DESC" 
            cursor.execute(sql)
            return cursor.fetchall() 
    except Exception as e:
        print(f"❌ 미전송 글 조회 오류 발생: {e}")
        return []
    finally:
        if conn:
            conn.close()


def get_latest_posts(limit=10):
    """
    MySQL DB에서 최신 포스트를 limit 개수만큼 조회합니다.
    """
    
    # (max_limit는 app.py에서 이미 처리되었으므로 여기서는 인수를 그대로 사용)

    try:
        #conn = pymysql.connect(host=db_host, user=db_user, password=db_password, db=db_name, charset='utf8mb4')
        conn = get_db_connection()
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            # 💡 수정: SQL 쿼리 LIMIT에 limit 변수 사용
            sql = f"SELECT title, url, published_at, author FROM posts ORDER BY published_at DESC LIMIT {limit}"
            cursor.execute(sql)
            posts = cursor.fetchall()
            return posts
            
    except Exception as e:
        logger.error(f"DB 연결 또는 쿼리 실행 중 오류 발생: {e}", exc_info=True)
        return None
    finally:
        if conn:
            conn.close()



# --- 주기적인 크롤링 작업 함수 ---
def run_bug_crawler():
    """크롤링 및 알림 전송을 수행합니다."""
    print("--- ⚙️ 스케줄된 전체 포럼 크롤링 시작 (DB & Slack 기반) ---")

    headers = {'User-Agent': 'Mozilla/5.0 (compatible; ForumMonitorBot/1.0)'}
    total_posts_crawled = 0
    newly_crawled_count = 0

    try:
        response = requests.get(FORUM_URL, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        post_links = soup.select('ul.post_list a.link')
        
        # 1. 새로운 게시글 크롤링 및 DB 저장
        for link_tag in post_links:
            total_posts_crawled += 1
            
            title_span = link_tag.select_one('span.text')
            category_li = link_tag.select_one('ul.list_type li.item_type')
            
            if not title_span or not category_li:
                continue
                
            title = title_span.get_text(strip=True)
            category = category_li.get_text(strip=True)
            relative_url = link_tag.get('href')
            full_url = requests.compat.urljoin(FORUM_URL, relative_url)
            
            
            # 1-1. 개별 게시글 페이지에 HTTP 요청 및 post_soup 정의 시도
            post_content = ""
            author = "익명" 
            published_at = None 
            post_soup = None 

            try:
                # 1단계: HTTP 요청 및 post_soup 정의
                post_response = requests.get(full_url, headers=headers, timeout=10)
                post_response.raise_for_status()
                post_soup = BeautifulSoup(post_response.text, 'html.parser')
            except Exception as e:
                # HTTP 요청 실패 시 여기서 로그 출력 후 다음 루프로 이동
                print(f"❌ 게시글 상세 크롤링/저장 오류 (HTTP 요청 실패 - {full_url}): {e}")
                continue 

            
            # 1-2. post_soup가 성공적으로 정의되었을 때만 데이터 추출 및 DB 저장 시도
            try:
                # 본문 추출
                content_element = None
                for selector in CONTENT_SELECTORS:
                    content_element = post_soup.select_one(selector)
                    if content_element:
                        break 
                
                if content_element:
                    post_content = content_element.get_text('\n', strip=True) 
                else:
                    post_content = "본문 영역을 찾을 수 없습니다."
                    
                # 작성자 추출
                author_span = post_soup.select_one('div.user_info_box span.user_info_text')
                if author_span:
                    author = author_span.get_text(strip=True)
                
                # 🚨 날짜 추출: span.user_info_time CSS 선택자 사용 및 절대 시간 파싱 🚨
                time_span = post_soup.select_one('span.user_info_time') 
                
                if time_span:
                    published_at_str = time_span.get_text(strip=True)
                    
                    try:
                        # 절대 시간 형식 'YYYY. MM. DD. HH:MM'으로 파싱 시도
                        published_at = datetime.datetime.strptime(published_at_str, '%Y. %m. %d. %H:%M')
                    except ValueError:
                        # 파싱 실패 시 경고 출력
                        print(f"⚠️ 경고: '{title}' 글의 날짜 파싱 실패. 원본 문자열: '{published_at_str}'. DB 입력 시간이 사용됩니다.")

                
                # 1-3. DB에 저장 시도
                post_data = {
                    'category': category,
                    'title': title,
                    'author': author,
                    'content': post_content,
                    'url': full_url,
                    # 추출된 값이 None이면 현재 시간을 최후의 수단으로 사용
                    'published_at': published_at if published_at else datetime.datetime.now()
                }
                
                if save_post_to_db(post_data):
                    newly_crawled_count += 1
                    print(f"✔️ DB에 신규 게시글 저장 성공: {title}")
                elif not published_at:
                     # 날짜 파싱 실패로 인한 경고는 이미 위에서 출력됨
                     pass 

            except Exception as e:
                # 데이터 추출 또는 DB 저장 중 발생한 오류
                print(f"❌ 게시글 상세 크롤링/저장 오류 (데이터/DB 로직 오류 - {full_url}): {e}")
                
        
        # 2. 미전송된 게시글 (is_sent=0) 알림 시도 (새 글 + 실패한 이전 글 포함)
        unsent_posts = get_unsent_posts()
        unsent_posts = get_alert_posts_from_db()
        sent_count = 0
        
        if unsent_posts:
            print(f"\n--- 📧 미전송 게시글 {len(unsent_posts)}개에 대해 Slack 알림 시도 ---")
            for post in unsent_posts:
                
                # Slack 알림용으로 내용 자르기 (DB에는 전문이 저장되어 있음)
                content_for_slack = post['content']
                if len(content_for_slack) > 200:
                    content_for_slack = content_for_slack[:200] + "..."
                elif not content_for_slack.strip():
                    content_for_slack = "내용 없음"
                    
                # 알림 전송 및 상태 업데이트
                if send_slack_notification(
                    post['category'],
                    post['title'], 
                    post['url'], 
                    content_for_slack, 
                    post['author'], 
                    post['published_at']
                ):
                    sent_count += 1

        print(f"\n✔️ 총 {total_posts_crawled}개 확인. DB에 {newly_crawled_count}개 신규 저장. Slack 알림 {sent_count}개 전송.")


    except Exception as e:
        print(f"❌ 크롤링 작업 중 오류 발생: {e}")
    print("--- 🏁 스케줄된 전체 포럼 크롤링 완료 ---")


if __name__ == "__main__":
    
    try:
        run_bug_crawler()
        print("스크립트 실행 완료. 단일 크롤링 주기 종료.")
    except ValueError as e:
        print(f"❌ 설정 오류로 스크립트 실행 실패: {e}")
    except Exception as e:
        print(f"❌ 스크립트 실행 중 치명적인 오류 발생: {e}")
