#!/bin/bash
# ───────────────────────────────
# 가상환경 활성화 + 프로젝트 이동 + 크롤러 실행
# ───────────────────────────────

# 로그 파일 경로
LOG_FILE="/root/app/venv_slackbot/dalicobi/crawling.log"

# 가상환경 경로
VENV_PATH="/root/app/venv_slackbot"

# 프로젝트 내 Python 스크립트
CRAWL_APP="$VENV_PATH/dalicobi/crawl.py"

# 1. 가상환경 활성화
source "$VENV_PATH/bin/activate"

# 2. 프로젝트 경로 이동
cd "$VENV_PATH/dalicobi" || exit 1

# 3. 스크립트 시작 시간 기록
echo "--- START $(date) ---" >> "$LOG_FILE"

# 4. Python 스크립트 실행 (STDOUT, STDERR 로그)
python3 "$CRAWL_APP" >> "$LOG_FILE" 2>&1

# 5. 스크립트 종료 시간 기록
echo "--- END $(date) ---" >> "$LOG_FILE"

