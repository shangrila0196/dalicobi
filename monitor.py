# monitor.py (최종 안정화 버전)

import time
import socket
import threading
import csv
import os
from slack_bolt import App
import config
from logger_config import logger 
import datetime
from logger_config import logger
from utils import check_admin_access


# Global state for maintenance mode
MAINTENANCE_MODE = False
MAINTENANCE_END_TIME = None



# 💡 app.py에서 전달될 app 객체를 위한 자리 마련
app = None 

# 파일 수정 시간 추적 변수 
LAST_MODIFIED_TIME = 0 
#MONITOR_FILE_CHECK_INTERVAL = 10 # 파일 변경 감지 주기: 10초
#RE_ALERT_INTERVAL_SECONDS = 10 # 다운 지속 재알림 주기: 10초
REPORT_INTERVAL_SECONDS = 3600 # 전체 정상 보고 주기: 1시간 


# ====================================================
# 데이터 로드 및 초기화
# ====================================================

def load_monitor_targets():
    """CSV 파일에서 모니터링 대상을 로드합니다."""
    # ... (기존 load_monitor_targets 로직 유지) ...
    global LAST_MODIFIED_TIME
    targets = []
    file_path = config.SERVER_LIST_FILE
    
    if not os.path.exists(file_path):
        logger.error(f"🚨 서버 목록 파일이 없습니다: {file_path}")
        return []
    
    try:
        LAST_MODIFIED_TIME = os.path.getmtime(file_path)
        with open(file_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter='\t')
            #reader = csv.DictReader(f) 
            for row in reader:
                try:
                    #host = row['host'].strip()
                    #port = int(row['port'].strip())
                    #name = row['name'].strip()
                    host = row['host'].strip() 
                    port = int(row['port'].strip())
                    name = row['name'].strip()
                    targets.append((host, port, name))
                except (ValueError, KeyError) as e:
                    logger.error(f"CSV 데이터 파싱 오류 (행: {row}): {e}")
                    continue
    except Exception as e:
        logger.error(f"CSV 파일 읽기 오류: {e}")
        return []
        
    logger.info(f"✅ 총 {len(targets)}개의 서버 모니터링 대상을 로드했습니다.")
    return targets


MONITOR_TARGETS = load_monitor_targets()

SERVER_STATUS = {}
for host, port, name in MONITOR_TARGETS:
    SERVER_STATUS[(host, port)] = True
LAST_DOWN_ALERT_TIME = {}


# ====================================================
# 1. 헬스 체크 코어 함수 (가장 먼저 정의되어야 함)
# ====================================================

def check_port(host, port, timeout=5):
    """
    TCP 연결 시도 및 레이턴시를 측정합니다.
    """
    try:
        start = time.time()
        with socket.create_connection((host, int(port)), timeout):
            end = time.time()
            latency = (end - start) * 1000
            return True, f"{round(latency, 2)} ms"
            
    except socket.timeout:
        return False, f"연결 타임아웃 ({timeout}초 초과)"
    except ConnectionRefusedError:
        return False, "연결 거부 (Connection Refused)"
    except socket.gaierror:
        return False, "호스트 이름 확인 실패 (DNS 오류)"
    except Exception as e:
        return False, f"연결 오류 ({e})"


# ====================================================
# 2. check_target 함수 (주기적 체크 로직)
# ====================================================

def check_target(app: App, target):
    """단일 타겟을 체크하고 상태를 업데이트하며 알림을 보냅니다. (10초 주기 재알림 적용)"""
    # ... (check_target 로직은 이전 답변의 최종 코드로 유지) ...
    host, port, name = target
    
    is_up, result = check_port(host, port) 
    
    ip = host
    try:
        ip = socket.gethostbyname(host)
    except:
        pass

    key = (host, port)
    current_status = SERVER_STATUS.get(key, True)
    current_time = time.time()
    
    if is_up:
        if not current_status:
            # 복구 상태
            message = f":check-passed:  *서버 복구 알림* :check-passed:  \n\n*서버:* {name}\n*주소:* {ip}:{port}\n*상태:* 복구됨\n*레이턴시:* {result}"
            try:
                app.client.chat_postMessage(channel=config.MONITOR_CHANNEL, text=message)
                logger.info(f"[Recovery] {name} ({host}:{port}) 복구되었습니다. 레이턴시: {result}")
            except Exception as e:
                logger.error(f"슬랙 복구 알림 전송 실패: {e}")
            
            if key in LAST_DOWN_ALERT_TIME:
                del LAST_DOWN_ALERT_TIME[key]
                
            SERVER_STATUS[key] = True
    
    else:
        # 비정상 상태
        if current_status:
            # 🚨 새로운 다운 상태 (최초 알림)
            message = f"🚨 *경고: 서버 다운 알림* 🚨 \n\n*서버:* {name}\n*주소:* {ip}:{port}\n*상태:* 연결 실패\n*사유:* {result}"
            try:
                app.client.chat_postMessage(channel=config.MONITOR_CHANNEL, text=message)
                logger.error(f"[ALERT SENT] {name} ({host}:{port}) 다운됨: {result}")

                LAST_DOWN_ALERT_TIME[key] = current_time
                time.sleep(0.5)
            except Exception as e:
                logger.error(f"슬랙 알림 전송 실패: {e}")
            SERVER_STATUS[key] = False

        else:
            # 🔴 지속적인 다운 상태 (재알림 로직)
            last_alert = LAST_DOWN_ALERT_TIME.get(key, 0)

            if (current_time - last_alert) >= config.RE_ALERT_INTERVAL_SECONDS:
                
                re_alert_seconds = config.RE_ALERT_INTERVAL_SECONDS
                
                message = f":경광등: 경고: 다운 지속 재알림* :경광등: \n\n*서버:* {name}\n*주소:* {ip}:{port}\n*상태:* 연결 실패\n*사유:* {result}\n\n⚠️ * {re_alert_seconds}초마다 알림이 반복됩니다.*"
                
                try:
                    app.client.chat_postMessage(channel=config.MONITOR_CHANNEL, text=message)
                    logger.error(f"[RE-ALERT SENT] {name} ({host}:{port}) 다운 지속 재알림.")

                    LAST_DOWN_ALERT_TIME[key] = current_time
                    time.sleep(0.5)
                except Exception as e:
                    logger.error(f"슬랙 재알림 전송 실패: {e}")

            else:
                logger.warning(f"[STILL DOWN] {name} ({host}:{port}) 지속적으로 다운 상태: {result} (재알림 대기 중)")

    return is_up


# ====================================================
# 3. 백그라운드 모니터링 루프
# ====================================================

def monitor_servers_loop(app: App):
    """주기적으로 모든 서버를 체크하고 30분마다 전체 정상 보고를 수행하는 루프."""

    global MONITOR_TARGETS
    global SERVER_STATUS
    global LAST_MODIFIED_TIME
    global MAINTENANCE_MODE       # 💡 추가
    global MAINTENANCE_END_TIME   # 💡 추가

    last_report_time = time.time()
    last_file_check_time = 0

    while True:

        current_time = time.time()

        # 💡 [추가된 부분] 점검 모드 확인 및 종료
        if MAINTENANCE_MODE:
            now = datetime.datetime.now()
            if now >= MAINTENANCE_END_TIME:
                # 점검 모드 종료
                MAINTENANCE_MODE = False
                logger.info("✅ Maintenance mode ended. Resuming health checks.")
                try:
                    # config.MONITOR_CHANNEL 대신, config.MONITOR_CHANNEL을 사용합니다.
                    app.client.chat_postMessage(
                        channel=config.MONITOR_CHANNEL, 
                        text="*📢 서버 점검 종료:* 설정된 시간이 되어 헬스 체크를 재개합니다."
                    )
                except Exception as e:
                    logger.error(f"점검 종료 알림 실패: {e}")
            else:
                # 점검 모드 활성 중 (체크 건너뛰기)
                remaining = MAINTENANCE_END_TIME - now
                logger.info(f"🚧 Maintenance mode active. Checks paused. Resumes in {remaining}.")
                time.sleep(config.MONITOR_INTERVAL_SECONDS)
                continue # 모니터링 로직 건너뛰기
        
        # 파일 변경 여부 체크 로직
        if (current_time - last_file_check_time) >= config.MONITOR_FILE_CHECK_INTERVAL:
            # ... (기존 파일 변경 체크 로직 유지) ...
            file_path = config.SERVER_LIST_FILE

            try:
                current_modified_time = os.path.getmtime(file_path)

                if current_modified_time > LAST_MODIFIED_TIME:
                    logger.warning("🚨 servers.csv 파일이 수정되었습니다. 모니터링 대상을 재로드합니다.")
                    new_targets = load_monitor_targets()
                    MONITOR_TARGETS = new_targets
                    temp_status = {}
                    for host, port, name in MONITOR_TARGETS:
                        key = (host, port)
                        temp_status[key] = SERVER_STATUS.get(key, True)
                    SERVER_STATUS = temp_status
                    logger.info(f"✅ 서버 목록 재로드 완료. 총 {len(MONITOR_TARGETS)}개 서버 모니터링 중.")

                last_file_check_time = current_time

            except Exception as e:
                logger.error(f"파일 변경 체크 및 재로드 중 오류 발생: {e}")


        try:
            is_all_up = True

            # 모든 서버 헬스 체크 실행
            for target in MONITOR_TARGETS:
                if not check_target(app, target):
                    is_all_up = False

            # 1시간 주기 정상 보고 로직
            current_time = time.time()
            if is_all_up and (current_time - last_report_time) >= config.REPORT_INTERVAL_SECONDS:
               # report_message = "✅ *모든 서버 정상*"
               # try:
               #     app.client.chat_postMessage(channel=config.MONITOR_CHANNEL, text=report_message)
               #     logger.info("정상 상태 보고 완료.")
                last_report_time = current_time
                logger.info("정상 상태 감지. 주기적 정상 보고는 비활성화되어 슬랙으로 전송하지 않습니다.")
               # except Exception as e:
               #     logger.error(f"주기적 정상 보고 슬랙 전송 실패: {e}")

        except Exception as e:
            logger.critical(f"모니터링 루프에서 치명적인 오류 발생: {e}")

        time.sleep(config.MONITOR_INTERVAL_SECONDS)

# ====================================================
# 4. 슬랙 커맨드 핸들러
# ====================================================

def get_all_server_status_summary():
    # ... (get_all_server_status_summary 로직 유지) ...
    global SERVER_STATUS
    total = len(SERVER_STATUS)
    down_count = sum(1 for status in SERVER_STATUS.values() if status is False)
    up_count = total - down_count
    
    if total == 0:
        return "*⚠️ 모니터링 대상 서버 목록이 비어 있습니다.*"

    summary_text = f"*[AT] 전체 서버 상태 요약*\n"
    summary_text += f"> *총 서버 수:* {total}개\n"
    
    if down_count > 0:
        summary_text += f"> :긴급_얼랏:  다운 서버:* {down_count}개\n"
        
        down_list = [name for (host, port), status in SERVER_STATUS.items() if status is False]
        down_list_str = ", ".join(down_list[:5])
        
        if len(down_list) > 5:
            down_list_str += f", 외 {len(down_list) - 5}개"
            
        summary_text += f"> *다운 목록:* `{down_list_str}`"
        
    else:
        summary_text += f"> :check-passed:  정상 서버:* {up_count}개 (모두 정상)"
        
    return summary_text


def handle_healthcheck_command(ack, body, respond):
    """
    입력된 인수에 따라 (전체 서버 요약 또는 단일 호스트 체크) 결과를 응답합니다.
    """
    ack()
    
    input_text = body.get("text", "").strip()

    # 1. 인수가 없을 경우: 전체 서버 상태 요약
    if not input_text:
        summary = get_all_server_status_summary()
        
        response_blocks = [
            #{"type": "header", "text": {"type": "plain_text", "text": "[AT] 서버 모니터링 현황 요약"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": summary}}
        ]
        #respond(blocks=response_blocks) #나에게만 표시
        respond(blocks=response_blocks, response_type='in_channel'  #  이 인수가 응답을 공개로 전환합니다 
                )
        return
        
    # 2. 인수가 있을 경우: 단일 호스트 체크
    try:
        # 입력 파싱: 호스트:포트 형식
        if ':' not in input_text:
            respond("입력 형식이 잘못되었습니다. 호스트와 포트를 콜론(:)으로 구분하거나, `/헬스체크`만 입력해주세요. (예: `/헬스체크naver.com:443`)")
            return
            
        host, port_str = input_text.rsplit(':', 1)
        port = int(port_str)
        host = host.strip()

        # 임시 응답 전송 및 ts 획득 (app.client.chat_postMessage 사용)
        respond_temp = app.client.chat_postMessage( 
            channel=body['channel_id'],
            text=f"🔎 `{host}:{port}` 에 대해 3회 연속 헬스 체크를 시작합니다..."
        )
        ts = respond_temp['ts']
        channel_id = body['channel_id']
        
    except ValueError:
        respond("포트 번호가 유효하지 않거나 입력 형식이 잘못되었습니다.")
        return
    except Exception as e:
        logger.error(f"/헬스체크 명령 파싱 또는 초기 응답 실패: {e}")
        respond("명령 처리 중 오류가 발생했습니다. 로그를 확인해주세요.")
        return

    # 3. 3회 체크 로직 시작
    results_text = []
    success_count = 0
    
    for i in range(1, 4):
        is_up, result = check_port(host, port, timeout=3)
        
        status_emoji = ":check-passed: " if is_up else ":긴급_얼랏: "
        status_detail = f"{result}" if is_up else f"연결 실패: {result}"
        
        results_text.append(f"*{i}차 체크:* {status_emoji} `{status_detail}`")
        if is_up:
            success_count += 1
        time.sleep(0.5)

    # 최종 상태 결정 및 업데이트
    if success_count == 3:
        final_status = ":check-passed:  3회 모두 정상"
    elif success_count > 0:
        final_status = f"⚠️ {3 - success_count}회 실패 ({success_count}회 성공). 불안정함."
    else:
        final_status = ":긴급_얼랏:  3회 모두 실패. 서비스 다운 상태."
    
    # Block Kit 메시지 구성
    response_blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": "단일 호스트 체크 결과"}},
        {"type": "section", "fields": [
            {"type": "mrkdwn", "text": f"*대상 주소:* `{host}:{port}`"},
            {"type": "mrkdwn", "text": f"*최종 결과:* {final_status}"}
        ]},
        {"type": "divider"},
        {"type": "section", "text": {"type": "mrkdwn", "text": "*상세 체크 내역*:\n" + "\n".join(results_text)}},
    ]
    
    app.client.chat_update(
        channel=channel_id, 
        ts=ts, 
        blocks=response_blocks,
        text=f"[업데이트 완료] 대상 주소 {host}:{port} 체크 결과: {final_status}"
    )



def handle_maintenance_command(ack, body, respond):
    """
    /점검 YYYY.MM.DD HH:MM 명령을 처리하여 헬스 체크를 일시 중단합니다.
    """
    ack()
    
    text = body['text'].strip()
    global MAINTENANCE_MODE
    global MAINTENANCE_END_TIME
    
    # 1. Parse time
    if not text:
        # 무기한 설정을 위해 미래의 아주 먼 시간(예: 100년 후)을 설정
        end_time = datetime.datetime.now() + datetime.timedelta(days=365 * 100)

        # 2. Set state and respond
        MAINTENANCE_MODE = True
        MAINTENANCE_END_TIME = end_time

        response_blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": "🛑 서버 헬스 체크 일시 중단"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": "*✅ 점검 모드 활성화:* 헬스 체크를 *수동 재개*할 때까지 중단합니다."}},
            {"type": "section", "text": {"type": "mrkdwn", "text": "• *점검 종료 예정 시간:* `무기한 (수동 재개 필요)`\n• **`/점검종료`** 명령어로 즉시 모니터링을 재개할 수 있습니다."}}
        ]

        respond(blocks=response_blocks, response_type='in_channel')
        logger.info("Maintenance mode set indefinitely (manual resume required).")
        return # 함수 종료

    try:
        # 입력된 시간을 datetime 객체로 파싱
        # 예시: 2025.10.27 21:00 -> 2025-10-27 21:00:00 (초를 00으로 강제)
        
        # 년.월.일 형식의 점(.)을 하이픈(-)으로 바꾸고 초(:00)를 추가
        time_str = text.replace('.', '-') + ':00' 
        
        # 입력된 형식이 'YYYY-MM-DD HH:MM' 패턴인지 확인
        if len(text.split()) == 2 and text.count('.') == 2 and text.count(':') == 1:
            end_time = datetime.datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S')
        else:
            raise ValueError("Invalid time format.")

    except ValueError:
        respond(f"❌ 잘못된 시간 형식입니다. `{text}`. `/점검 YYYY.MM.DD HH:MM` 형식으로 입력해주세요.")
        return

    now = datetime.datetime.now()
    
    if end_time <= now:
        respond("❌ 점검 종료 시간이 현재 시간보다 과거입니다. 미래 시간을 설정해주세요.")
        return

    # 2. Set state and respond
    MAINTENANCE_MODE = True
    MAINTENANCE_END_TIME = end_time
    
    formatted_end_time = end_time.strftime('%Y년 %m월 %d일 %H시 %M분')

    response_blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": "🛑 서버 헬스 체크 일시 중단"}},
        {"type": "section", "text": {"type": "mrkdwn", "text": f"*✅ 점검 모드 활성화:* 모든 서버 헬스 체크를 중단합니다."}},
        {"type": "section", "text": {"type": "mrkdwn", "text": f"• *점검 종료 예정 시간:* `{formatted_end_time}`\n• 이 시간이 지나면 헬스 체크가 자동으로 재개됩니다."}}
    ]

    respond(blocks=response_blocks, response_type='in_channel')
    logger.info(f"Maintenance mode set until {end_time}")


def handle_resume_command(ack, body, respond):
    """
    /점검종료 명령을 처리하여 헬스 체크를 즉시 재개합니다.
    """
    ack()
    
    global MAINTENANCE_MODE
    global MAINTENANCE_END_TIME
    
    if not MAINTENANCE_MODE:
        respond("✅ 헬스 체크는 이미 활성화 상태이며 모니터링 중입니다.")
        logger.info("Tried to resume, but maintenance mode was already off.")
        return
        
    # 상태를 False로 변경하여 모니터링 루프가 다음 주기부터 체크를 시작하도록 합니다.
    MAINTENANCE_MODE = False
    
    # 종료 시간을 현재 시간으로 설정하면 monitor_servers_loop가 즉시 재개 알림을 보냅니다.
    # 단, monitor_servers_loop 내부에 알림 로직이 있으므로, 여기서는 응답만 합니다.
    
    response_blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": "✅ 서버 헬스 체크 재개 완료"}},
        {"type": "section", "text": {"type": "mrkdwn", "text": "*📢 헬스 체크가 즉시 재개되었습니다.* (다음 주기부터 서버 상태를 확인합니다.)"}}
    ]
    
    respond(blocks=response_blocks, response_type='in_channel')
    logger.info("Manual maintenance mode end. Checks resuming immediately.")



# monitor.py (handle_help_slash_command 함수 추가)

def handle_help_slash_command(ack, body, respond):
    """
    /도움말 또는 /help 명령을 처리하여 봇의 모든 명령어 안내를 출력합니다.
    """
    ack()
    
    # 💡 수정: config.py에서 텍스트를 가져옵니다.
    help_text = config.HELP_TEXT_CONTENT
    
    # 공개 응답 (in_channel)으로 전송
    respond(text=help_text, response_type='in_channel')




# 💡 /서버리스트 메인 핸들러 함수 추가
def handle_server_list_command(ack, body, respond):
    """
    /서버리스트 명령을 처리하여 servers.csv의 전체 목록을 출력합니다.
    """
    ack()
    
    global MONITOR_TARGETS
    
    total = len(MONITOR_TARGETS)
    
    if total == 0:
        respond("*⚠️ 모니터링 대상 서버 목록이 비어 있습니다. servers.csv 파일을 확인해주세요.*")
        return

    # 목록 포맷팅: Block Kit의 MarkDown으로 표를 구성
    # 최대 50개까지만 출력하여 Slack 메시지 길이 제한을 방지
    display_limit = 50
    header = "*| Name | Host:Port | 상태 |\n|:---|:---|:---|\n*"
    
    # 서버 상태 정보를 포함한 목록 생성
    rows = []
    for i, (host, port, name) in enumerate(MONITOR_TARGETS):
        if i >= display_limit:
            rows.append("*...(목록이 너무 길어 {display_limit}개까지만 표시됩니다)*")
            break
            
        key = (host, port)
        # 현재 상태 (UP/DOWN)와 레이턴시/오류 메시지를 포함
        status_bool = SERVER_STATUS.get(key, True)
        status_emoji = ":check-passed: UP" if status_bool else "🔴 DOWN"
        
        row = f"| {name} | `{host}:{port}` | {status_emoji} |"
        rows.append(row)

    # 최종 메시지 구성
    list_content = header + "\n".join(rows)

    response_blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": f"📋 모니터링 대상 서버 목록 ({total}개)"}},
        {"type": "section", "text": {"type": "mrkdwn", "text": list_content}},
    ]
    
    # 공개 응답 (in_channel)으로 전송
    respond(blocks=response_blocks, response_type='in_channel')



#### 서버리스트 출력 ####
def handle_server_list_command(ack, body, client, say):
    ack()

    global MONITOR_TARGETS

    if not MONITOR_TARGETS:
        say("❌  현재 모니터링할 서버 목록이 로드되어 있지 않습니다.")
        return

    header = f"{'Host':<50} {'Port':<8} {'Name'}"
    separator = "=" * len(header)

    list_lines = [header, separator]

    for host, port, name in MONITOR_TARGETS:
        port_str = str(port) if port is not None else "N/A"
        line = f"{host:<50} {port_str:<8} {name}"
        list_lines.append(line)

    list_lines.append("")
    list_lines.append(f":달이: 총 {len(MONITOR_TARGETS)}개 서버(로비서버 LB 포함) :코비:")

    formatted_list = "\n".join(list_lines)

    # 1) 먼저 본문에 제목만 보내고…
    result = say(
        text="[AT 서버리스트]",
        blocks=[
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*:desktop_computer: [AT 서버리스트]* "
                }
            }
        ]
    )

    # 2) thread 로 서버리스트 쏴줌
    client.chat_postMessage(
        channel=result["channel"],
        thread_ts=result["ts"],
        #text=f"```{formatted_list}```"
        text=formatted_list
    )

    logger.info(f"✅  /서버리스트 커맨드 요청됨. thread 로 {len(MONITOR_TARGETS)}개 서버 전송.")




##### 관리자 명령어 ########

def handle_kill_bot_command(ack, body, respond):
    """
    /봇종료 명령을 처리하여 봇 프로세스를 강제 종료합니다. (관리자 전용)
    """
    ack()
    user_id = body['user_id']
    
    # 💡 1. 접근 제어 확인
    if not check_admin_access(user_id, respond):
        return

    # 2. 종료 로직 실행
    respond("⚠️ 봇 프로세스 종료 명령을 수신했습니다. 봇이 곧 종료됩니다. 🫡", response_type='in_channel')
    logger.critical(f"Admin {user_id} issued shutdown command. Exiting process.")
    
    # 프로세스 종료
    import os
    import signal
    # 현재 프로세스를 SIGTERM으로 종료
    os.kill(os.getpid(), signal.SIGTERM)
