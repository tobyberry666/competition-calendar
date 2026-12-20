"""竞观 Compass 公开竞赛卡片，优先静态列表。"""
import re
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from .rendered import public_link, record, render_cards
from .retry import retry_get

URL = "https://www.jingrace.com/"
HEADERS = {"Accept-Language": "zh-CN,zh;q=0.9"}
DATE = r"\d{4}(?:年\d{1,2}月\d{1,2}日|[./-]\d{1,2}[./-]\d{1,2}(?!\d))"


def parse_date(date_str):
    for fmt in ["%Y.%m.%d", "%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日"]:
        try:
            return datetime.strptime((date_str or "").strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return None


def schedule(card, timeline):
    for item in card.select(".schedule-item"):
        label = item.select_one(".schedule-label")
        value = item.select_one(".schedule-value")
        if not label or not value:
            continue
        text = value.get_text(strip=True)
        if re.search(r"预计|待定|暂定|各校不同|以通知为准", text):
            continue
        if label.get_text(strip=True) == "报名":
            match = re.match(r"(?:全国)?(?:报名)?截止(?:时间)?[：:\s]*(" + DATE + ")", text)
            if match:
                timeline["registrationDeadline"] = parse_date(match[1])
        elif label.get_text(strip=True) == "比赛":
            match = re.match(r"(?:(?:比赛|初赛|开赛)[：:\s]+)?(" + DATE + ")", text)
            if match:
                timeline["competitionDate"] = parse_date(match[1])


def parse_cards(html):
    soup = BeautifulSoup(html, "html.parser")
    items = soup.select(".competition-card, .race-item, .contest-item, .card-item")
    if not items:
        items = soup.select("[class*=card]")
    rows = {}
    for item in items:
        heading = item.select_one(".card-title") or item.select_one("h2, h3, .title, a")
        title = heading.get_text(strip=True) if heading else ""
        if not 4 <= len(title) <= 150 or title in rows:
            continue
        anchor = item.select_one("a.btn-primary[href]") or item.select_one("a[href]")
        link = public_link(URL, anchor.get("href") if anchor else "")
        desc = item.select_one(".card-desc") or item
        row = record(title, link, "竞观Compass", desc.get_text(" ", strip=True))
        schedule(item, row["timeline"])
        rows[title] = row
    return list(rows.values())


def crawl_jingrace():
    try:
        response = retry_get(URL, headers=HEADERS, timeout=10)
        response.encoding = "utf-8"
        rows = parse_cards(response.text)
        if not rows:
            rows = parse_cards(render_cards(URL, ".competition-card .card-title"))
        print(f"[竞观Compass] 爬取到 {len(rows)} 条")
        return rows
    except requests.RequestException as exc:
        print(f"[竞观Compass] 爬取失败: {exc}")
        return []


if __name__ == "__main__":
    for item in crawl_jingrace()[:5]:
        print(item["name"])
