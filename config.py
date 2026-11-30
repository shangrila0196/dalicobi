# config.py
import os
from dotenv import load_dotenv

# ----------------------------------------------------
# Data Configuration
# ----------------------------------------------------

load_dotenv()


SERVER_LIST_FILE = "./servers.csv"

# 💡 MySQL 설정 변수 추가 💡
DB_HOST = os.environ.get("DB_HOST")
DB_USER = os.environ.get("DB_USER")
DB_PASSWORD = os.environ.get("DB_PASSWORD")
DB_NAME = os.environ.get("DB_NAME")

# ----------------------------------------------------
# Slack & Monitoring Configuration
# ----------------------------------------------------

# 슬랙 알림을 보낼 채널 이름 (여기에 실제 채널 이름을 입력하세요)
#MONITOR_CHANNEL = "private-space-jaden"
#MONITOR_CHANNEL = "달이코비가알랴줌-at-점검작업상태"
MONITOR_CHANNEL = "1-at-게시판-서버다운-모니터링"

# 서버 체크 주기 (초)
MONITOR_INTERVAL_SECONDS = 10

# "모든 서버 정상" 보고 주기 (초) - 30분
REPORT_INTERVAL_SECONDS = 3600

# ----------------------------------------------------
# Log Rotation Configuration
# ----------------------------------------------------

LOG_FILE = "slackbot.log"
MAX_BYTES = 300 * 1024 * 1024 # 300 MB
BACKUP_COUNT = 5

# ----------------------------------------------------
# Data Configuration
# ----------------------------------------------------

SERVER_LIST_FILE = "./servers.csv"

# 다운 지속 재알림 주기: 10초
RE_ALERT_INTERVAL_SECONDS = 10 

# 파일 변경 감지 주기: 10초 (이전에 논의된 값)
MONITOR_FILE_CHECK_INTERVAL = 10


## 크롤 맥스 페이지
MAX_PAGES_TO_CRAWL = 2

# ----------------------------------------------------
# Config JSON Checker Configuration
# ----------------------------------------------------

# 다중 플랫폼 URL 템플릿 정의
CONFIG_URLS = {
    "PC": "https://assets-incoming.architect.hybegames.io/cdn/win/prod/1_00_{version}/config.json",
    "iOS": "https://assets-incoming.architect.hybegames.io/cdn/ios/prod/1_00_{version}/config.json",
    "AOS": "https://assets-incoming.architect.hybegames.io/cdn/aos/prod/1_00_{version}/config.json"
}

START_VERSION = 32
MAX_VERSION_CHECK = 100
EXPECTED_SERVER_TYPE = "Real"

#  [중요] 최신 URL을 플랫폼별로 저장할 딕셔너리
# 봇 시작 시 이 딕셔너리가 업데이트됩니다.
CURRENT_CONFIG_URLS = {}



# 관리자 명령어 
ADMIN_USERS = [
    "U06FJRVUXTQ"
    #"U0YYYYYYY"  // 다른 관리자 User ID
]

# ----------------------------------------------------
# SLACK NOTIFICATION KEYWORD FILTER
# ----------------------------------------------------

ALERT_KEYWORDS = ['결제', '김실장', '대기열', '런처', '민규', '버그', '서버', '설치', '실행', '영자', '오류', '운영자', '작업장', '장애', '접속', '정지', '제재', '종료', '크래시', '터짐', '튕겨', '튕김', '팅겨', '팅김', 'bug', 'gm']

# ----------------------------------------------------
# GOOGLE SHEET KEYWORD CONFIG
# ----------------------------------------------------

# 💡 키워드가 저장된 Google Sheet의 ID
KEYWORD_SHEET_ID = "1JSTEpt_00wTL2bB4JYhI16sqXr2wryL9-Mlueu3EhLg"

# 💡 키워드가 저장된 워크시트의 GID (URL 끝부분의 #gid= 값)
#KEYWORD_SHEET_GID = "키워드"
KEYWORD_SHEET_GID = "1350476042"

# 💡 키워드가 입력된 열 (A열)
KEYWORD_SHEET_COLUMN = 1 # gspread에서 A열은 인덱스 1입니다.

## 서버리스트
#SERVER_SHEET_GID = "1051993836"

# ----------------------------------------------------
# 달러인덱스(DXY) 알림 설정
# ----------------------------------------------------

# 달러인덱스 알림을 보낼 채널 (필요 시 전용 채널 이름으로 변경하세요)
DXY_CHANNEL = MONITOR_CHANNEL

# 시세 체크 주기 (초) - 10분
DXY_CHECK_INTERVAL_SECONDS = 600

# 매일 리포트를 보낼 시각 (KST, "HH:MM")
DXY_DAILY_REPORT_TIME = "09:00"

# 전일 대비 이 비율(%) 이상 움직이면 급등/급락 알림 (None 이면 사용 안 함)
DXY_ALERT_CHANGE_PERCENT = 0.5

# 이 값 이상/이하가 되면 알림 (None 이면 사용 안 함)
DXY_UPPER_LEVEL = None
DXY_LOWER_LEVEL = None


HELP_TEXT_CONTENT = (
    ">*봇 명령어 안내 (Architect 알랴줌):*\n"
    ">*`/도움말 or /help 를 입력하면 도움말을 알려줘용`*\n"
    ">• `/모니터링 [호스트:포트]`: 서버 상태를 즉시 확인합니다.\n"
    ">    - `/모니터링`: *전체 83개 서버*의 현재 상태 요약을 출력합니다.\n"
    ">    - `/모니터링 naver.com:443`: 해당 호스트를 3회 연속 체크합니다.\n"
    ">• `/최근글 [갯수]`: DB에 저장된 최신 게시글을 조회합니다.\n"
    ">    - `/최근글`: 최신 글 10개 조회 (기본값)\n"
    ">    - `/최근글 20`: 최신 글 20개 조회 (최대 50개 이지만 슬랙 메세지 제한으로 인해 30개까지만)\n"
    ">• `/서버리스트`: 모니터링 대상인 *전체 서버 목록*과 현재 UP/DOWN 상태를 보여줍니다.\n"
    ">• `/점검 [종료 시간]`: 헬스 체크를 일시 중지합니다. (1-at-게시판-서버다운-모니터링 채널으 알림 중지)\n"
    ">    - `/점검 2025.10.31 20:00`: 지정 시간까지 중지 (자동 재개)\n"
    ">    - `/점검`: *수동 재개*할 때까지 무기한 중지\n"
    ">• `/점검종료`: 중지된 헬스 체크를 즉시 재개합니다.\n"
    ">• `/달러인덱스`: 현재 달러인덱스(DXY) 시세를 조회합니다. (매일 09:00 리포트 + 급등락 알림)\n"
    ">• `안녕 달이코비`: 봇의 응답 및 연결 상태를 테스트합니다.\n"
    ">*App Home 메뉴를 이용하면 명령어를 직접 입력할 필요 없이 편리하게 실행 가능합니다.*"
)



