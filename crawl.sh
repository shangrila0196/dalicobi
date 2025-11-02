#!/bin/bash


LOG_FILE="/root/app/venv_slackbot/dalicobi/crawling.log"
PYTHON_SCRIPT="/root/app/venv_slackbot/bin/python3"
CRAWL_APP="/root/app/venv_slackbot/dalicobi/crawl.py"



#!/bin/bash

# 1. 가상환경 활성화
source /root/app/venv_slackbot/bin/activate

# 2. 프로젝트 경로 이동
cd /root/app/venv_slackbot/dalicobi


# 1. 스크립트 시작 시간 기록
echo "--- START $(date) ---" >> "$LOG_FILE"

# 2. 봇 실행 및 출력 리다이렉션 (STDOUT과 STDERR 모두 로그 파일에 추가)
# 🚨 봇 실행 내역을 로그 파일에 추가하는 핵심 구문
"$PYTHON_SCRIPT" "$CRAWL_APP" >> "$LOG_FILE" 2>&1

# 3. 스크립트 종료 시간 기록 (선택 사항)
echo "--- END $(date) ---" >> "$LOG_FILE"

tail -f "$LOG_FILE"
