"""原 DoraHacks 接口不可用，改读 ETHGlobal 官网的公开黑客松日历。"""
import re
from datetime import date

from bs4 import BeautifulSoup

from .hackathon_event import event_record, utc_today
from .retry import retry_get

ETHGLOBAL_URL = "https://ethglobal.com/events"
MONTHS = "January February March April May June July August September October November December".split()
MONTH_NUMBERS = {token: i for i, name in enumerate(MONTHS, 1) for token in (name, name[:3])}


def parse_ethglobal(html, today):
    # 当前活动卡片有 h2 和月日，历史卡片没有同样的标题结构。
    # 只读取明确标注 Hackathon 且带年份的活动，排除 Conference 和 Meetup。
    soup = BeautifulSoup(html, "html.parser")
    rows = {}
    for card in soup.select('a[href^="/events/"]'):
        path = card["href"]
        heading = card.find("h2")
        if not heading or not re.fullmatch(r"/events/[a-zA-Z0-9-]+/?", path):
            continue
        name = heading.get_text(" ", strip=True)
        year = re.search(r"\b(20\d{2})$", name)
        text = card.get_text(" ", strip=True)
        dates = re.match(r"^([A-Za-z]+) (\d{1,2}) (?:[–—-] )?(\d{1,2})\b", text)
        kind = card.find("span", string=re.compile(r"\bHackathon\b"))
        if not year or not dates or not kind:
            continue
        try:
            month = MONTH_NUMBERS[dates[1]]
            start = date(int(year[1]), month, int(dates[2]))
            end = date(start.year, month, int(dates[3]))
        except (ValueError, KeyError):
            continue
        row = event_record("ETHGlobal", name, "https://ethglobal.com" + path,
                           ETHGLOBAL_URL, start, end, today)
        if row:
            rows.setdefault(row["id"], row)
    return list(rows.values())


def crawl_ethglobal():
    response = retry_get(ETHGLOBAL_URL, timeout=15)
    if response.url.rstrip("/") != ETHGLOBAL_URL:
        raise ValueError("ETHGlobal 未返回官方活动页面")
    rows = parse_ethglobal(response.content, utc_today())
    print(f"[ETHGlobal] 有效黑客松 {len(rows)} 条")
    return rows


crawl_dorahacks = crawl_ethglobal
