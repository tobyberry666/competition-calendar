"""Hackalist 已停止更新，改读 MLH 官网自动跳转的当前赛季。"""
import json
import re
from datetime import datetime
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from .hackathon_event import event_record, utc_today
from .retry import retry_get

MLH_URL = "https://www.mlh.com/events"


def parse_mlh(html, calendar, today):
    page = BeautifulSoup(html, "html.parser").select_one('script[data-page][type="application/json"]')
    if page is None:
        raise ValueError("MLH 页面缺少赛季数据")
    events = json.loads(page.get_text())["props"]["upcomingEvents"]
    if not isinstance(events, list):
        raise ValueError("MLH 活动列表格式变化")
    rows = {}
    for event in events:
        try:
            if event.get("status") in ("cancelled", "canceled"):
                continue
            start = datetime.fromisoformat(event["startsAt"]).date()
            end = datetime.fromisoformat(event["endsAt"]).date()
            row = event_record("MLH", event["name"], event["websiteUrl"], calendar,
                               start, end, today, event.get("location"))
            if row:
                rows.setdefault(row["id"], row)
        except (KeyError, ValueError, TypeError, AttributeError):
            continue
    return list(rows.values())


def crawl_mlh():
    response = retry_get(MLH_URL, timeout=15)
    target = urlsplit(response.url)
    if (target.scheme != "https" or target.netloc != "www.mlh.com"
            or not re.fullmatch(r"/(?:seasons/\d{4}/)?events/?", target.path)):
        raise ValueError("MLH 未返回官方赛季页面")
    calendar = "https://www.mlh.com" + target.path
    rows = parse_mlh(response.content, calendar, utc_today())
    print(f"[MLH] 有效黑客松 {len(rows)} 条")
    return rows


# 兼容原有导入，数据的 source 明确标注 MLH。
crawl_hackathons = crawl_mlh
