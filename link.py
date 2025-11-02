# link.py

import gspread
from oauth2client.service_account import ServiceAccountCredentials
import os
#from logger_config import logger # app.py에서 사용하는 logger를 여기서도 사용
import time
from logger_config import logger
import config

app = None

'''
# --- Google Sheet 설정 ---
SCOPE = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
# 🚨 service_account.json 파일 경로를 정확히 지정하세요.
GSPREAD_CREDENTIALS_FILE = 'service_account.json' 
SHEET_ID = "1JSTEpt_00wTL2bB4JYhI16sqXr2wryL9-Mlueu3EhLg"

# 💡 전역 변수 초기화
gspread_client = None

SHEET_ID = config.KEYWORD_SHEET_ID 

try:
    creds = ServiceAccountCredentials.from_json_keyfile_name(GSPREAD_CREDENTIALS_FILE, SCOPE)
    gspread_client = gspread.authorize(creds)
    logger.info("✅ Gspread 클라이언트 초기화 성공 (Link.py).")
except Exception as e:
    logger.error(f"❌ Gspread 클라이언트 초기화 실패 (Link.py): {e}")
    gspread_client = None
'''

# ----------------------------------------------------
# 1. GSPREAD 설정 및 변수 정의
# ----------------------------------------------------
SCOPE = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
# 🚨 [경로 해결] 현재 파일의 절대 경로를 기준으로 인증 파일 경로를 강제 지정
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GSPREAD_CREDENTIALS_FILE = os.path.join(BASE_DIR, 'service_account.json')

# 💡 [핵심] config.py에서 ID를 가져와 사용합니다.
SHEET_ID = config.KEYWORD_SHEET_ID 

# 💡 전역 변수 초기화
gspread_client = None

# ----------------------------------------------------
# 2. 클라이언트 초기화 실행
# ----------------------------------------------------

try:
    creds = ServiceAccountCredentials.from_json_keyfile_name(GSPREAD_CREDENTIALS_FILE, SCOPE)
    gspread_client = gspread.authorize(creds)
    logger.info("✅ Gspread 클라이언트 초기화 성공 (Link.py).")
except FileNotFoundError:
    logger.critical(f"❌ Gspread 초기화 실패: 인증 파일을 찾을 수 없습니다. 경로: {GSPREAD_CREDENTIALS_FILE}")
except Exception as e:
    logger.error(f"❌ Gspread 클라이언트 초기화 실패 (Link.py): {e}")
    gspread_client = None





def get_google_sheet_links():
    """Google Sheet에서 링크 목록을 읽어와 리스트로 반환합니다."""
    try:
        # 1. 인증 및 클라이언트 연결
        creds = ServiceAccountCredentials.from_json_keyfile_name(GSPREAD_CREDENTIALS_FILE, SCOPE)
        client = gspread.authorize(creds)
        
        # 2. 스프레드시트 열기 (gid=0이므로 sheet1 사용)
        sheet = client.open_by_key(SHEET_ID).sheet1 
        
        # 3. 모든 데이터 가져오기 (헤더 포함)
        data = sheet.get_all_values()
        
        if not data or len(data) < 2:
            return []
            
        # 4. 데이터 파싱 (헤더 제외하고 두 번째 행부터)
        links = []
        for row in data[1:]:
            if len(row) >= 2 and row[0].strip() and row[1].strip():
                links.append({
                    "name": row[0].strip(), # 1열: 링크 제목
                    "url": row[1].strip()  # 2열: URL
                })
        return links
        
    except FileNotFoundError:
        logger.error("❌ Google API 인증 파일 (service_account.json)을 찾을 수 없습니다.")
        return None
    except Exception as e:
        # logger는 app.py 등 다른 곳에서 정의되어야 합니다.
        logger.error(f"❌ Google Sheet API 호출 오류: {e}")
        return None

def handle_links_command(ack, body, respond, logger):
    """
    /링크 슬래시 커맨드를 처리하고, Google Sheets에서 읽어온 링크 목록을
    메인 메시지와 개별 스레드 응답으로 나누어 표시합니다.
    """
    ack()
    
    # 💡 respond() 대신 app.client.chat_postMessage를 사용해야 ts를 얻을 수 있습니다.
    #    이를 위해 app 객체를 전역으로 가정하거나 (monitor.py와 동일),
    #    여기서 chat_postMessage를 직접 사용합니다.
    
    # 1. Google Sheet에서 데이터 로드 (기존 로직 유지)
    links = get_google_sheet_links()
    
    if links is None or not links:
        respond("❌ Google Sheet 연결 또는 인증에 실패했습니다. 관리자에게 문의해주세요.")
        return

    # 2. 메인 메시지 전송 및 ts 획득
    
    # 🚨 app 객체가 전역으로 monitor.py처럼 설정되었다고 가정합니다.
    global app 
    if app is None:
        logger.error("❌ App object is not initialized (NameError protection).")
        respond("봇 초기화 오류: 관리자에게 문의해주세요.")
        return
    
    # 메인 메시지 (스레드의 루트 메시지)
    main_message_text = (
        #f"*({body['user_name']}*, 요청) \n"
        f":달이: [링크 모음 알랴줌] :코비: ({body['user_name']}님의 요청)"
    )
    
    try:
        # 💡 메인 메시지를 채널에 게시하고 타임스탬프(ts)를 획득
        response = app.client.chat_postMessage(
            channel=body['channel_id'],
            text=main_message_text,
            response_type='in_channel'
        )
        thread_ts = response['ts'] #스레드 메시지 전송에 사용할 타임스탬프
        
    except Exception as e:
        logger.error(f"❌ /링크 커맨드 초기 메시지 전송 실패: {e}")
        respond("초기 메시지 전송에 실패했습니다. 잠시 후 다시 시도해주세요.")
        return

    # 3. 각 링크를 스레드에 순차적으로 전송 (Attachment color 적용)
    
    for i, link in enumerate(links):
        
        # Slack Markdown 링크 형식: <URL|이름>

        markdown_link_title = f"<{link['url']}|{link['name']}>"

        attachment = {
            "color": "#36a64f",  # 그린
            #"color": "#FF69B4", # 핑크
            "mrkdwn_in": ["title"],

            #// 💡 이제 순수한 링크만 title에 들어갑니다.
            "title": markdown_link_title,
            "text": "",
            "fields": []
        }



        try:
            # 💡 text 인수를 추가하여 경고를 해결합니다.
            app.client.chat_postMessage(
                channel=body['channel_id'],
                text=f"링크 {i+1} / {len(links)}: {link['name']}", #// 💡 [업데이트] text 추가
                attachments=[attachment],
                thread_ts=thread_ts,
                mrkdwn=True
            )
            time.sleep(0.5)

        except Exception as e:
            logger.error(f"❌ 링크 스레드 전송 실패 ({link['name']}): {e}")
            continue 

            
    logger.info(f"✅ /링크 커맨드 처리 및 {len(links)}개 스레드 메시지 전송 완료.")
