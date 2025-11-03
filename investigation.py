import requests
import csv
import io
import json
import time

# Firebase 및 Slack Bolt 임포트
from firebase_admin import credentials, initialize_app
from firebase_admin import firestore
from slack_bolt import App

# 로컬 모듈 임포트
import config
from logger_config import logger

# app.py에서 주입받을 전역 변수
app: App = None
db = None


# Firebase 설정 로드 및 초기화 함수 (app.py에서 호출될 예정)
def init_firestore():
    """Firestore 데이터베이스 및 인증 정보를 초기화합니다."""
    global db
    try:
        # 전역 변수 __firebase_config에서 설정 로드
        firebase_config = json.loads(
            config.firebase_config.replace("'", "\"")
        )

        # 서비스 계정 자격 증명 설정
        cred = credentials.Certificate(firebase_config)

        # 이미 초기화되었는지 확인 (앱 재시작 시 오류 방지)
        if not firestore._app.get_app('default'):
            initialize_app(cred)
            logger.info("🔥 Firebase App initialized successfully.")

        db = firestore.client()
    except Exception as e:
        logger.error(f"❌ Failed to initialize Firebase: {e}")
        db = None


# ====================================================
# 1. 데이터 가져오기 및 저장 로직 (DB)
# ====================================================

def fetch_google_sheet_data(gid, header_row_index):
    """
    Google Sheet의 특정 GID에서 CSV 데이터를 가져와 파싱합니다.
    Args:
        gid (str): Google Sheet의 GID (탭 ID).
        header_row_index (int): 헤더(컬럼명)가 위치한 행 번호 (1부터 시작).
    Returns:
        list: 딕셔너리 형태의 데이터 리스트. (헤더 기반)
    """
    url = config.GOOGLE_SHEET_BASE_URL + gid
    logger.info(f"🌐 Fetching data from GID {gid}...")

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()  # HTTP 오류 시 예외 발생
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Failed to fetch Google Sheet data from GID {gid}: {e}")
        return None

    # CSV 데이터 파싱
    csv_data = response.content.decode('utf-8')
    csv_file = io.StringIO(csv_data)

    # 헤더 행까지 데이터 건너뛰기
    reader = csv.reader(csv_file)
    header = []

    # 1부터 시작하는 header_row_index를 0부터 시작하는 인덱스로 변환
    skip_count = header_row_index - 1

    for i in range(skip_count):
        try:
            next(reader)
        except StopIteration:
            logger.warning(f"⚠️ GID {gid}: Data ended before reaching header row {header_row_index}.")
            return []

    # 실제 헤더(컬럼명)를 추출
    try:
        header = [h.strip() for h in next(reader) if h.strip()]  # 빈 헤더 제거
    except StopIteration:
        logger.error(f"❌ GID {gid}: Could not read header row at index {header_row_index}.")
        return []

    # 이후 데이터 행을 딕셔너리로 읽어들임
    data = []
    for row in reader:
        if any(cell.strip() for cell in row):  # 빈 행 무시
            # 데이터 길이를 헤더 길이에 맞춤
            row_dict = {header[i]:row[i].strip() for i in range(len(header)) if i < len(row)}
            data.append(row_dict)

    logger.info(f"✅ GID {gid}: Successfully fetched {len(data)} rows.")
    return data


def save_data_to_db(collection_name, data):
    """
    Firestore에 데이터를 저장합니다. 이전 데이터는 삭제하고 덮어씁니다.
    """
    if db is None:
        logger.error("DB connection not initialized. Cannot save data.")
        return

    # 공용 데이터 컬렉션 경로: /artifacts/{appId}/public/data/{collection_name}
    collection_path = f"artifacts/{config.app_id}/public/data/{collection_name}"

    try:
        batch = db.batch()

        # 기존 문서 삭제 (컬렉션 내 모든 문서 가져오기)
        docs = db.collection(collection_path).stream()
        for doc in docs:
            batch.delete(doc.reference)

        logger.info(f"🗑️ Deleted all existing documents in {collection_path}.")

        # 새 데이터 추가
        for i, row_data in enumerate(data):
            # 문서 ID는 순번으로 지정
            doc_ref = db.collection(collection_path).document(f"row_{i + 1}")
            batch.set(doc_ref, row_data)

        batch.commit()
        logger.info(f"💾 Saved {len(data)} documents to {collection_path}.")

    except Exception as e:
        logger.error(f"❌ Failed to save data to Firestore ({collection_path}): {e}")


def get_data_from_db(collection_name):
    """Firestore에서 데이터를 조회합니다."""
    if db is None:
        logger.error("DB connection not initialized. Cannot retrieve data.")
        return None

    collection_path = f"artifacts/{config.app_id}/public/data/{collection_name}"

    try:
        docs = db.collection(collection_path).stream()
        data = [doc.to_dict() for doc in docs]

        # 데이터를 키(컬럼명)를 기준으로 정렬하여 반환 (Slack 출력 시 일관성을 위해)
        if data:
            # 첫 번째 문서의 키를 기준으로 정렬 순서를 만듭니다.
            keys = list(data[0].keys())
            return data, keys

        return data, []

    except Exception as e:
        logger.error(f"❌ Failed to retrieve data from Firestore ({collection_path}): {e}")
        return None, []


def sync_all_investigation_data():
    """봇 시작 시 모든 시트 데이터를 DB와 동기화합니다."""
    logger.info("🔄 Starting investigation data sync...")
    init_firestore()

    for key, sheet_config in config.INVESTIGATION_SHEETS.items():
        data = fetch_google_sheet_data(sheet_config['gid'], sheet_config['header_row'])
        if data:
            save_data_to_db(sheet_config['collection'], data)
        else:
            logger.warning(f"⚠️ Skipping save for {sheet_config['title']} due to failed fetch or empty data.")

    logger.info("✅ Investigation data sync complete.")


# ====================================================
# 2. Slack 커맨드 핸들러
# ====================================================

def handle_investigation_command(ack, body, respond):
    """
    모든 조사/제재 관련 슬래시 커맨드를 처리하는 단일 핸들러입니다.
    """
    ack()
    command_text = body['command']
    channel_id = body['channel_id']
    user_id = body['user_id']

    # 어떤 커맨드가 입력되었는지 확인하여 해당 시트 설정을 찾습니다.
    sheet_config = next((cfg for cfg in config.INVESTIGATION_SHEETS.values() if cfg["command"] == command_text), None)

    if not sheet_config:
        respond(f"❌ 등록되지 않은 커맨드입니다: {command_text}")
        return

    sheet_title = sheet_config['title']
    collection_name = sheet_config['collection']

    logger.info(f"📜 Command received: {command_text} by user {user_id}")

    # 1. 초기 메시지 전송 및 ts 획득
    try:
        initial_response = app.client.chat_postMessage(
            channel=channel_id,
            text=f"*{sheet_title}* 데이터 조회 중..."
        )
        thread_ts = initial_response['ts']
    except Exception as e:
        logger.error(f"❌ Initial response failed for {sheet_title}: {e}")
        respond("초기 응답 전송에 실패했습니다. 관리자에게 문의해주세요.")
        return

    # 2. DB에서 데이터 조회 (지연 발생 가능)
    data, keys = get_data_from_db(collection_name)

    if data is None:
        final_text = f"❌ *{sheet_title}* 데이터 조회 실패: DB 연결 오류"
    elif not data:
        final_text = f"⚠️ *{sheet_title}* 데이터 없음: DB에 저장된 데이터가 없습니다."
    else:
        final_text = f"✅ *{sheet_title}* 조회 완료 (총 {len(data)}건)"

    # 3. 메인 메시지 업데이트
    try:
        app.client.chat_update(
            channel=channel_id,
            ts=thread_ts,
            text=final_text
        )
    except Exception as e:
        logger.error(f"❌ Final message update failed: {e}")

    # 4. 상세 결과 스레드 전송
    if data:
        thread_messages = []

        # 첫 번째 행을 기준으로 키(컬럼명)를 가져옵니다.
        # keys = list(data[0].keys()) # get_data_from_db에서 이미 처리함

        for i, row in enumerate(data):
            # 행 번호
            thread_messages.append(f"\n*{i + 1}. {sheet_title} 항목*")

            # 모든 컬럼을 글머리 기호(•)로 출력
            for key in keys:
                value = row.get(key, 'N/A')
                thread_messages.append(f"• *{key}:* {value}")

        # Slack Block Kit의 텍스트 제한을 고려하여 3000자를 넘지 않도록 분할하거나 제한해야 함.
        # 여기서는 간단히 전체 내용을 담고, Slack이 자동으로 '더보기' 처리하도록 둡니다.
        full_markdown_text = "\n".join(thread_messages)

        thread_blocks = [
            {
                "type":"section",
                "text":{
                    "type":"mrkdwn",
                    "text":full_markdown_text
                }
            },
            {
                "type":"context",
                "elements":[
                    {
                        "type":"mrkdwn",
                        "text":f"*{sheet_title}* 데이터는 구글 시트에서 동기화되었습니다."
                    }
                ]
            }
        ]

        try:
            app.client.chat_postMessage(
                channel=channel_id,
                text=f"{sheet_title} 상세 데이터",
                blocks=thread_blocks,
                thread_ts=thread_ts,
                mrkdwn=True
            )
            logger.info(f"✅ {sheet_title} detailed results sent to thread.")
        except Exception as e:
            logger.error(f"❌ Detailed results failed for {sheet_title}: {e}")
