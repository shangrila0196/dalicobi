# dxy.py
# 달러인덱스(DXY) 조회 및 슬랙 알림

import time
import datetime
import requests

import config
from logger_config import logger

app = None

DXY_API_URL = "https://query1.finance.yahoo.com/v8/finance/chart/DX-Y.NYB"
HEADERS = {"User-Agent": "Mozilla/5.0"}
KST = datetime.timezone(datetime.timedelta(hours=9))

# 알림 상태 (하루에 같은 알림이 반복되지 않도록 관리)
_state = {
    "last_report_date": None,   # 일일 리포트를 보낸 날짜 (KST)
    "alerted": {},              # {"date": 날짜, "keys": set(알림 종류)}
}


# ----------------------------------------------------
# 1. 데이터 조회
# ----------------------------------------------------

def parse_dxy_response(data):
    """Yahoo Finance chart API 응답에서 현재가/전일 종가를 추출합니다."""
    result = data["chart"]["result"][0]
    meta = result["meta"]

    price = meta.get("regularMarketPrice")
    prev_close = meta.get("chartPreviousClose") or meta.get("previousClose")

    # 일봉 종가 목록이 있으면 마지막 두 개로 전일 종가를 더 정확히 계산
    closes = [c for c in result.get("indicators", {}).get("quote", [{}])[0].get("close", []) if c is not None]
    if len(closes) >= 2:
        prev_close = closes[-2]
        if price is None:
            price = closes[-1]

    if price is None or prev_close is None:
        raise ValueError("DXY 응답에서 가격 정보를 찾을 수 없습니다.")

    change = price - prev_close
    pct = change / prev_close * 100

    market_time = meta.get("regularMarketTime")
    updated = (
        datetime.datetime.fromtimestamp(market_time, tz=KST) if market_time else datetime.datetime.now(KST)
    )

    return {
        "price": price,
        "prev_close": prev_close,
        "change": change,
        "pct": pct,
        "high_52w": meta.get("fiftyTwoWeekHigh"),
        "low_52w": meta.get("fiftyTwoWeekLow"),
        "updated": updated,
    }


def fetch_dxy():
    """달러인덱스 시세를 조회합니다. 실패 시 None을 반환합니다."""
    try:
        resp = requests.get(
            DXY_API_URL,
            params={"interval": "1d", "range": "5d"},
            headers=HEADERS,
            timeout=10,
        )
        resp.raise_for_status()
        return parse_dxy_response(resp.json())
    except Exception as e:
        logger.error(f"❌ 달러인덱스 조회 실패: {e}")
        return None


# ----------------------------------------------------
# 2. 메시지 포맷
# ----------------------------------------------------

def format_dxy_message(info, title="💵 달러인덱스(DXY)"):
    arrow = "🔺" if info["change"] > 0 else ("🔻" if info["change"] < 0 else "➖")
    lines = [
        f"*{title}*",
        f">현재: *{info['price']:.2f}*  {arrow} {info['change']:+.2f} ({info['pct']:+.2f}%)",
        f">전일 종가: {info['prev_close']:.2f}",
    ]
    if info.get("high_52w") and info.get("low_52w"):
        lines.append(f">52주 범위: {info['low_52w']:.2f} ~ {info['high_52w']:.2f}")
    lines.append(f">기준 시각: {info['updated'].strftime('%Y-%m-%d %H:%M')} (KST)")
    return "\n".join(lines)


def _post(text):
    if app is None:
        logger.error("❌ dxy.app 이 설정되지 않아 메시지를 보낼 수 없습니다.")
        return
    try:
        app.client.chat_postMessage(channel=config.DXY_CHANNEL, text=text)
    except Exception as e:
        logger.error(f"❌ 달러인덱스 슬랙 전송 실패: {e}")


# ----------------------------------------------------
# 3. 알림 판단
# ----------------------------------------------------

def check_alerts(info, today):
    """조건에 맞는 알림 메시지 목록을 반환합니다. (하루 1회씩만)"""
    if _state["alerted"].get("date") != today:
        _state["alerted"] = {"date": today, "keys": set()}
    sent = _state["alerted"]["keys"]

    alerts = []
    threshold = config.DXY_ALERT_CHANGE_PERCENT
    if threshold and abs(info["pct"]) >= threshold:
        key = "up" if info["pct"] > 0 else "down"
        if key not in sent:
            sent.add(key)
            word = "급등" if key == "up" else "급락"
            alerts.append(f"🚨 달러인덱스 {word} (전일 대비 {info['pct']:+.2f}%, 기준 ±{threshold}%)")

    upper = config.DXY_UPPER_LEVEL
    if upper is not None and info["price"] >= upper and "upper" not in sent:
        sent.add("upper")
        alerts.append(f"📈 달러인덱스가 상단 기준선 {upper:.2f} 이상입니다.")

    lower = config.DXY_LOWER_LEVEL
    if lower is not None and info["price"] <= lower and "lower" not in sent:
        sent.add("lower")
        alerts.append(f"📉 달러인덱스가 하단 기준선 {lower:.2f} 이하입니다.")

    return alerts


# ----------------------------------------------------
# 4. 백그라운드 루프
# ----------------------------------------------------

def dxy_alert_loop():
    """일일 리포트 + 급등락/기준선 알림을 보내는 루프 (스레드에서 실행)"""
    logger.info("💵 달러인덱스 알림 루프 시작")
    while True:
        try:
            now = datetime.datetime.now(KST)
            today = now.date()

            info = fetch_dxy()
            if info:
                # 일일 리포트
                report_hour, report_minute = map(int, config.DXY_DAILY_REPORT_TIME.split(":"))
                report_due = (now.hour, now.minute) >= (report_hour, report_minute)
                if report_due and _state["last_report_date"] != today:
                    _post(format_dxy_message(info, title="💵 오늘의 달러인덱스(DXY)"))
                    _state["last_report_date"] = today

                # 급등락 / 기준선 알림
                for alert in check_alerts(info, today):
                    _post(format_dxy_message(info, title=alert))
        except Exception as e:
            logger.error(f"❌ 달러인덱스 루프 오류: {e}")

        time.sleep(config.DXY_CHECK_INTERVAL_SECONDS)


# ----------------------------------------------------
# 5. 슬래시 커맨드
# ----------------------------------------------------

def handle_dxy_command(ack, body, respond):
    """/달러인덱스 : 현재 달러인덱스를 즉시 조회합니다."""
    ack()
    info = fetch_dxy()
    if info is None:
        respond(text="❌ 달러인덱스를 가져오지 못했습니다. 잠시 후 다시 시도해주세요.", response_type="ephemeral")
        return
    respond(text=format_dxy_message(info), response_type="in_channel")
