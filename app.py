# app.py (수정 버전 - MySQL datetime 오류 방지)

import os
import threading
import time
import datetime # 💡 datetime 모듈 임포트 추가
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk.errors import SlackApiError # API 오류 처리를 위해 추가

# 사용자 정의 모듈 임포트
import config
from monitor import monitor_servers_loop, handle_healthcheck_command, get_all_server_status_summary, handle_server_list_command, handle_maintenance_command, handle_resume_command, handle_help_slash_command
from logger_config import logger # 로거 임포트


# 💡 수정: 'crawl' 모듈에서 run_bug_crawler와 get_latest_posts 함수 임포트
from crawl import run_bug_crawler, get_latest_posts 
import monitor
from config_checker import config_checker_loop, handle_config_check_command, update_all_latest_urls 
# ...
import config_checker
from link import handle_links_command
import link
from utils import check_admin_access
from monitor import handle_kill_bot_command, handle_server_list_command
import investigation

#@app.event({"type": "app_mention"})
#def _(event, say):
#    print("MENTION:", event)


#from app import handle_recent_posts_command

# app.py 상단 임포트


# ====================================================
# 1. 앱 초기화 및 환경 변수 로드
# ====================================================
load_dotenv()
SLACK_BOT_TOKEN = os.environ.get("SLACK_BOT_TOKEN")
SLACK_APP_TOKEN = os.environ.get("SLACK_APP_TOKEN")

# 💡 이 부분이 누락되거나 잘못된 위치에 있으면 NameError가 발생합니다.
app = App(token=SLACK_BOT_TOKEN, logger=logger)
monitor.app = app
link.app = app
config_checker.app = app
investigation.app = app

# ====================================================
# 2. 슬랙 이벤트 핸들러 등록
# ====================================================

# 💡 /최근글 커맨드 핸들러

# app.py (handle_recent_posts_command 함수, 최종 안정화)

def handle_recent_posts_command(ack, body, respond):
    """
    /최근글 명령어를 처리하여 DB에서 최신 글을 조회하고 응답합니다.
    (인수를 받아 조회 갯수를 지정할 수 있으며, 최대 50개로 제한됩니다.)
    """
    ack()
    
    input_text = body.get("text", "").strip()
    
    # --- 1. 인자 파싱 및 갯수 제한 ---
    limit = 10
    max_limit = 50

    if input_text:
        try:
            # 첫 번째 인수를 숫자로 파싱
            requested_limit = int(input_text.split()[0])
            
            if requested_limit > max_limit:
                limit = max_limit
                respond(f"⚠️ 최대 조회 가능 갯수는 {max_limit}개입니다. {max_limit}개의 최근 글을 보여줍니다.", response_type='ephemeral')
            elif requested_limit > 0:
                limit = requested_limit
            
        except ValueError:
            # 숫자가 아닌 다른 텍스트가 들어온 경우 무시
            pass

    logger.info(f"/최근글 명령어 실행: user={body['user_name']}, limit={limit}")

    # --- 2. DB 조회 및 응답 구성 ---
    try:
        posts = get_latest_posts(limit=limit) # DB에서 최신 글 조회 (limit 사용)

        if not posts:
            respond("데이터베이스에 저장된 최근 글이 없거나, DB 연결에 문제가 있습니다.")
            return


        # 💡 수정: posts 목록을 뒤집어(reverse) 가장 오래된 글이 위로, 슬랙 전송시 순차적 시간으로 보내기 위함
        posts.reverse()

        # Slack 메시지 구성 시작
        blocks = [
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*📰 최신 포럼 글 {len(posts)}개 목록 📰*"}},
            {"type": "divider"}
        ]
        
        for i, post in enumerate(posts):
            # posts가 딕셔너리 형태라고 가정 (crawl.py의 DictCursor)
            title = post.get('title', '제목 없음')
            url = post.get('url', '#')
            published_at = post.get('published_at', time.time())
            author = post.get('author', '작성자 불명')
            
            # 시간 포맷팅 로직
            dt_string = str(published_at)
            if isinstance(published_at, datetime.datetime):
                dt_string = published_at.strftime('%Y-%m-%d %H:%M')
            elif isinstance(published_at, (int, float)):
                dt_string = time.strftime('%Y-%m-%d %H:%M', time.localtime(published_at))
            
            post_block = {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{i + 1}.* <{url}|{title}>\n> *작성자:* {author} | *작성 시간:* {dt_string}"
                }
            }
            blocks.append(post_block)
            
        # 최종 응답 전송
        respond(blocks=blocks)
        
    except Exception as e:
        logger.error(f"/최근글 명령어 처리 중 치명적인 오류 발생: {e}", exc_info=True)
        respond("죄송합니다. 최근 글 조회 중 내부 서버 오류가 발생했습니다. 로그를 확인해주세요.")


# ====================================================
# 💡 2.5 앱 홈 이벤트 핸들러 추가 (app_home_opened)
# ====================================================
@app.event("app_home_opened")
def handle_app_home_opened(client, event, logger):
    """
    사용자가 앱 홈 탭을 열 때마다 실행되어 메뉴 뷰를 게시합니다.
    """
    user_id = event["user"]
    logger.info(f"App Home Opened by user: {user_id}")
    
    # 1. Block Kit을 사용한 메뉴 뷰 구성
    try:
        view_payload = {
            "type": "home",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "🤖 Architect 알랴줌 봇 메뉴 대시보드"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*환영합니다!* 원하시는 기능을 선택하거나, 도움말을 확인해주세요."
                    }
                },
                {
                    "type": "divider"
                },
                # ====================================================
                # 💡 1. 핵심 기능 메뉴 (ACTIONS 블록)
                # ====================================================
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": "*📊 실시간 모니터링 및 조회*"},
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {
                                "type": "plain_text",
                                "text": "🖥️ 전체 서버 모니터링 현황"
                            },
                            "style": "primary",
                            "action_id": "monitor_summary_button"
                        },
                        {
                            "type": "button",
                            "text": {
                                "type": "plain_text",
                                "text": "📰 최근 포럼 글 조회 (Top 10)"
                            },
                            "action_id": "recent_posts_button"
                        }
                    ]
                },
                {
                    "type": "divider"
                },
                # ====================================================
                # 💡 2. 도움말 및 안내 메뉴 (ACTIONS 블록)
                # ====================================================
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": "*봇 사용 안내 및 도움말*"},
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {
                                "type": "plain_text",
                                "text": " 명령어 도움말"
                            },
                            "action_id": "help_command_button"
                        },
                        {
                            "type": "button",
                            "text": {
                                "type": "plain_text",
                                "text": "⚙️ 봇 설정 및 정보"
                            },
                            "action_id": "bot_info_button"
                        }
                    ]
                }
            ]
        }

        # 2. views.publish API를 사용하여 뷰 게시
        client.views_publish(
            user_id=user_id,
            view=view_payload
        )

        logger.info(f"✅ App Home View 게시 성공: {user_id}")

    except SlackApiError as e:
        logger.error(f"❌ App Home View 게시 오류 (views.publish): {e}")
    except Exception as e:
        logger.error(f"❌ App Home 처리 중 예상치 못한 오류: {e}")



# 일반 메시지 리스너: '안녕하세요' 텍스트에 반응
@app.message("안녕 달이코비")
def message_hello(message, say, logger):
    # 💡 수정: message.get('user')를 사용하여 user 필드가 없을 경우 None을 반환하도록 방어
    user_id = message.get("user") 
    
    # 만약 user_id가 없으면 (다른 봇이나 시스템 메시지), 해당 이벤트를 무시하고 종료합니다.
    if user_id is None:
        logger.info("Ignoring message from bot/system (no 'user' field).")
        return
        
    logger.info(f"Received message matching '안녕 달이코비' from user: {user_id}")
    say(f"안녕! <@{user_id}>님. 우리는 달이 코비라고 해요!!.") 

# 멘션 이벤트 리스너: 봇이 채널에서 멘션(@봇이름)되었을 때 반응
@app.event("message")
def handle_general_message_events(body, logger):
    """
    message 타입의 처리되지 않은 모든 이벤트를 무시하여 404 오류를 방지합니다.
    """
    subtype = body['event'].get('subtype')
    logger.info(f"Ignoring unhandled message subtype: {subtype}")
    pass


# 💡 App Home 버튼 클릭 이벤트를 처리하는 핸들러 등록 (views.publish 이벤트를 받지 않음)
@app.action("monitor_summary_button")
def handle_monitor_button_click(ack, body, respond, logger): # respond를 추가
    ack()
    user_id = body['user']['id']
    logger.info(f"Monitor Button Clicked by {user_id}")
    
    # body와 respond 객체를 직접 구성하여 /모니터링 핸들러를 호출할 수도 있지만,

    # 1. 'monitor.py'의 get_all_server_status_summary() 로직을 직접 호출하여 요약을 가져옴
    #from monitor import get_all_server_status_summary # monitor.py에서 함수 임포트
    
    summary = get_all_server_status_summary()
    
    response_blocks = [
        #{"type": "header", "text": {"type": "plain_text", "text": "[AT] 서버 모니터링 현황 요약"}},
        {"type": "section", "text": {"type": "mrkdwn", "text": summary}}
    ]
    
    # 2. 사용자에게 다이렉트 메시지(DM)로 응답 (App Home에서 응답은 DM이 일반적)
    try:
        app.client.chat_postMessage(
            channel=user_id, # DM 채널로 지정 (user_id는 DM 채널 ID로도 사용됨)
            blocks=response_blocks,
            text=f"서버 모니터링 현황 요약입니다."
        )
    except Exception as e:
        logger.error(f"App Home 응답 실패: {e}")

@app.action("recent_posts_button")
def handle_posts_button_click(ack, body, logger): 
    ack()
    user_id = body['user']['id']
    client = app.client
    logger.info(f"Posts Button Clicked by {user_id}")
    
    try:
        from crawl import get_latest_posts
        
        posts = get_latest_posts(limit=10) 

        if not posts:
            client.chat_postMessage(
                channel=user_id,
                text="데이터베이스에 저장된 최근 글이 없거나, DB 연결에 문제가 있습니다."
            )
            return

        blocks = [
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*📰 최신 포럼 글 {len(posts)}개 목록 📰*"}},
            {"type": "divider"}
        ]
        
        for i, post in enumerate(posts):
            title = post.get('title', '제목 없음')
            url = post.get('url', '#')
            # 💡 수정: 값이 없으면 time.time() 대신 None으로 받아 안전하게 처리
            published_at = post.get('published_at', None) 
            author = post.get('author', '작성자 불명')
            
            # 시간 포맷팅 로직
            dt_string = "시간 정보 없음"
            
            if published_at is None:
                dt_string = "저장 시간 불명"
            elif isinstance(published_at, datetime.datetime):
                dt_string = published_at.strftime('%Y-%m-%d %H:%M')
            elif isinstance(published_at, (int, float)):
                dt_string = time.strftime('%Y-%m-%d %H:%M', time.localtime(published_at))
            else:
                dt_string = str(published_at) # 문자열로 변환하여 최후의 경우 처리
            
            post_block = {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{i + 1}.* <{url}|{title}>\n> *작성자:* {author} | *작성 시간:* {dt_string}"
                }
            }
            blocks.append(post_block)
            
        # 최종 응답 전송: 사용자 DM 채널로 전송
        client.chat_postMessage(
            channel=user_id,
            blocks=blocks,
            text=f"최근 포럼 글 {len(posts)}개 목록입니다."
        )
        
    except Exception as e:
        logger.error(f"App Home 최근 글 응답 실패: {e}", exc_info=True)
        # 사용자에게 오류 발생 알림 (DM)
        client.chat_postMessage(
            channel=user_id,
            text="죄송합니다. 최근 글 조회 중 내부 오류가 발생했습니다. 로그를 확인해주세요."
        )


@app.action("help_command_button")
def handle_help_command(ack, body, logger):
    ack()
    user_id = body['user']['id']
    client = app.client
    logger.info(f"Help Button Clicked by {user_id}")

    # 💡 수정: config.py에서 텍스트를 가져옵니다.
    help_text = config.HELP_TEXT_CONTENT 
    
    try:
        # DM으로 도움말 전송
        client.chat_postMessage(
            channel=user_id, 
            text=help_text,
            mrkdwn=True
        )
    except Exception as e:
        logger.error(f"도움말 응답 실패: {e}")

    try:
        # DM으로 도움말 전송
        client.chat_postMessage(
            channel=user_id, 
            text=help_text,
            mrkdwn=True
        )
    except Exception as e:
        logger.error(f"도움말 응답 실패: {e}")


@app.action("bot_info_button")
def handle_bot_info(ack, body, logger):
    ack()
    user_id = body['user']['id']
    client = app.client
    logger.info(f"Bot Info Button Clicked by {user_id}")
    
    # 💡 봇 정보 메시지 내용 구성
    info_text = (
        "*봇 시스템 정보:*\n"
        "• *개발 언어:* 달이코비 츄르츄르\n"
        "• *주요 기능:* 서버 헬스체크, 게시판 크롤링 등\n"
        "• *모니터링 주기:* 5초마다 전체 체크\n"
        "• *도움의 손길:* 하나은행 581-910256-81507 작은 금액도 소중하게 생각하며...달이코비 츄르값에 보태겠습니다.\n\n"
        "문제가 지속되면 로그를 확인하거나 관리자에게 문의해주세요."
    )
    
    try:
        # DM으로 정보 전송
        client.chat_postMessage(
            channel=user_id, 
            text=info_text,
            mrkdwn=True
        )
    except Exception as e:
        logger.error(f"봇 정보 응답 실패: {e}")


@app.event("file_deleted")
def handle_file_deleted_events(body, logger):
    """
    Slack에서 파일이 삭제될 때 발생하는 이벤트를 처리합니다.
    (처리하지 않으면 404 오류가 발생합니다.)
    """
    logger.info(f"File Deleted Event Received: {body.get('event', {}).get('file_id')}")
    # 봇은 이 이벤트에 대해 특별한 동작을 할 필요가 없으므로 pass로 처리합니다.
    pass

@app.event("file_shared")
def handle_file_shared_events(body, logger):
    """
    파일 공유 이벤트를 처리하여 404 오류를 방지하고, 무시합니다.
    (file_deleted 이벤트와 유사하게 처리)
    """
    logger.info(f"File Shared Event Received: {body.get('event', {}).get('file_id')}")
    pass




# 슬래시 커맨드 핸들러 등록
app.command("/헬스체크")(handle_healthcheck_command)
app.command("/최근글")(handle_recent_posts_command)
app.command("/최근 글")(handle_recent_posts_command) # 💡  /최근 글 별칭 처리
app.command("/서버리스트")(handle_server_list_command)
app.command("/점검")(handle_maintenance_command)
app.command("/점검종료")(handle_resume_command)
app.command("/도움말")(handle_help_slash_command)
app.command("/help")(handle_help_slash_command)
app.command("/컨피그체크")(handle_config_check_command)
app.command("/링크")(handle_links_command)
app.command("/봇종료")(handle_kill_bot_command)
app.command("/서버리스트")(handle_server_list_command)

# 💡 [신규] 5가지 조사/제재 관련 커맨드 등록
for key, sheet_config in config.INVESTIGATION_SHEETS.items():
    command_name = sheet_config["command"]
    app.command(command_name)(investigation.handle_investigation_command)
    logger.info(f"➕ Registered command: {command_name}")
# ====================================================
# 3. 앱 실행 (메인 로직)
# ====================================================

if __name__ == "__main__":
    
    # Python 3.x 환경에서는 datetime 모듈을 명시적으로 임포트해야 합니다.
    import datetime 
    if not SLACK_BOT_TOKEN or not SLACK_APP_TOKEN:
        logger.error("🚨 오류: SLACK_BOT_TOKEN 또는 SLACK_APP_TOKEN 환경 변수가 설정되지 않았습니다.")
        logger.error("`.env` 파일을 확인하거나 환경 변수를 올바르게 설정해주세요.")
    else:
        logger.info("🚀 소켓 모드 슬랙봇이 시작되었습니다.")

        # 1. 서버 모니터링 스레드 시작
        monitor_thread = threading.Thread(target=monitor_servers_loop, args=(app,), daemon=True)
        monitor_thread.start()
        logger.info("🔄 서버 모니터링 스레드가 시작되었습니다.")

        # 2. 포럼 크롤러 스레드 시작 
        # 💡 run_bug_crawler 함수를 크롤러 루프 함수로 사용
        crawler_thread = threading.Thread(target=run_bug_crawler, daemon=True)
        crawler_thread.start()
        logger.info("🕸️ 포럼 크롤러 스레드가 시작되었습니다.")

        # 메인 스레드에서 Bolt SocketModeHandler 실행
        SocketModeHandler(app, SLACK_APP_TOKEN).start()

        #3. config.json 체크

        config_thread = threading.Thread(target=config_checker_loop, daemon=True)
        config_thread.start()
        logger.info("📡 Config Checker 스레드가 시작되었습니다. (1시간 주기)")

        latest_url = config_checker_loop() # 💡 함수 호출하여 즉시 업데이트

        # 💡 [신규] 조사/제재 리스트 데이터 동기화
        investigation.sync_all_investigation_data()

        if latest_url:
            config.CONFIG_URL = latest_url
            logger.warning(f"✅ CONFIG URL 최초 업데이트 완료: {config.CONFIG_URL}")
        else:
            logger.critical("❌ 최신 CONFIG URL 최초 탐색 실패. 기존 URL을 사용합니다.")
