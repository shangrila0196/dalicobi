#!/bin/bash

MYSQL_CMD="$(which mysql || echo /usr/bin/mysql)"
DB="forum_data"

# 검색 키워드 배열
KEYWORDS=('결제' '김실장' '대기열' '런처' '민규' '버그' '서버' '설치' '실행' '영자' '오류' '운영자' '작업장' '장애' '접속' '정지' '제재' '종료' '크래시' '터짐' '>튕겨' '튕김' '팅겨' '팅김' 'bug' 'gm')

# 1️⃣ 일반 글 마지막 글
QUERY_LATEST="SELECT * FROM posts ORDER BY published_at DESC LIMIT 1\\G"
echo "===== 일반 글 마지막 글 ====="
$MYSQL_CMD -D "$DB" -e "$QUERY_LATEST"
echo ""

# 2️⃣ 키워드가 포함된 글 마지막 글
WHERE_CLAUSE=""
for k in "${KEYWORDS[@]}"; do
    if [ -n "$WHERE_CLAUSE" ]; then
        WHERE_CLAUSE+=" OR "
    fi
    WHERE_CLAUSE+="title LIKE '%$k%' OR content LIKE '%$k%'"
done

QUERY_KEYWORD="SELECT * FROM posts WHERE $WHERE_CLAUSE ORDER BY published_at DESC LIMIT 1\\G"
echo "===== 키워드 포함 글 마지막 글 ====="
$MYSQL_CMD -D "$DB" -e "$QUERY_KEYWORD"

