"""
官网直采截止日期爬虫
- 输入：白名单竞赛列表（含 officialUrl，只从已有官网提取日期）
- 对每个官网用 requests 抓取，结构化提取报名截止 / 比赛日期
- 日期合法性校验：仅接受 本年起三年内且格式合法的日期
- 失败 / 无日期：保留白名单基础信息并标 status="待更新"，绝不丢弃条目
- 同一 URL 每轮仅抓取一次，不使用参考资料推断日期
"""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date

from .retry import retry_get
from .saikr import parse_date, parse_date_from_text
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

# 仅接受该范围内的年份，过滤掉过期/畸形日期
VALID_YEARS = range(date.today().year, date.today().year + 3)


def _year_ok(d):
    if not d:
        return False
    m = re.match(r"(\d{4})-", d or "")
    if not m:
        return False
    return int(m.group(1)) in VALID_YEARS


def _derive_status(timeline):
    dates = [timeline.get(k) for k in ("registrationDeadline", "competitionDate") if timeline.get(k)]
    if not dates:
        return "待更新"
    earliest = min(dates)
    today = date.today()
    try:
        ed = datetime.strptime(earliest, "%Y-%m-%d").date()
    except ValueError:
        return "待更新"
    if ed < today:
        return "已截止"
    if (ed - today).days > 14:
        return "即将开始"
    return "报名中"


def extract_timeline(text):
    """从官网正文提取 (报名截止, 比赛日期)。优先标签邻近，其次正则。"""
    if not text:
        return None, None

    reg_deadline = None
    comp_date = None

    # 报名截止：标签邻近
    for label in ["报名截止", "报名截止日期", "截止报名", "投稿截止", "提交截止", "征稿截止"]:
        node = re.search(re.escape(label) + r"[:：\s]{0,6}([^\n;；]{0,40})", text)
        if node:
            d = parse_date(node.group(1).strip())
            if _year_ok(d):
                reg_deadline = d
                break

    # 报名截止：正则兜底
    if not reg_deadline:
        m = re.search(r"报名.{0,12}?截止.{0,4}?(\d{4}[.\-/年]\d{1,2}[.\-/月]\d{1,2}|(\d{1,2})月(\d{1,2})[日号]?)", text)
        if m:
            d = parse_date_from_text(m.group(0))
            if _year_ok(d):
                reg_deadline = d

    # 比赛 / 决赛日期
    for label in ["比赛时间", "竞赛时间", "决赛时间", "总决赛", "作品提交", "决赛日期"]:
        node = re.search(re.escape(label) + r"[:：\s]{0,6}([^\n;；]{0,40})", text)
        if node:
            d = parse_date(node.group(1).strip())
            if _year_ok(d):
                comp_date = d
                break

    if not comp_date:
        for kw in ["总决赛", "决赛", "竞赛时间", "比赛时间"]:
            m = re.search(kw + r".{0,30}?(\d{4}[.\-/年]\d{1,2}[.\-/月]\d{1,2}|(\d{1,2})月(\d{1,2})[日号]?)", text)
            if m:
                d = parse_date_from_text(m.group(0))
                if _year_ok(d):
                    comp_date = d
                    break

    if reg_deadline or comp_date:
        return reg_deadline, comp_date
    return None, None


def _fetch_dates(url):
    try:
        response = retry_get(url, headers=HEADERS, timeout=10, max_retries=2)
        response.encoding = response.apparent_encoding or "utf-8"
        soup = BeautifulSoup(response.text, "html.parser")
        return extract_timeline(soup.get_text(" ", strip=True))
    except Exception as exc:
        print(f"[官网直采] {url} 日期未更新 {type(exc).__name__}")
        return None, None


def crawl_official_deadlines(competitions, max_items=None):
    """对白名单官网限并发采集，按原顺序填回，不抓取校赛参考资料。"""
    items = competitions if max_items is None else competitions[:max_items]
    urls = list(dict.fromkeys(row["officialUrl"] for row in items if row.get("officialUrl")))
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = dict(zip(urls, pool.map(_fetch_dates, urls)))

    filled = 0
    for comp in items:
        reg_deadline, comp_date = results.get(comp.get("officialUrl"), (None, None))
        timeline = comp.setdefault("timeline", {})
        if reg_deadline:
            timeline["registrationDeadline"] = reg_deadline
        if comp_date:
            timeline["competitionDate"] = comp_date

        # 状态推导（有真实日期才覆盖默认的"待更新"）
        if reg_deadline or comp_date:
            comp["status"] = _derive_status(timeline)
            filled += 1
        else:
            comp["status"] = "待更新"

    print(f"[官网直采] 访问 {len(urls)} 个官网，成功提取日期 {filled} 条 / 共 {len(items)} 条")
    return items


if __name__ == "__main__":
    from .whitelist_84 import get_whitelist_competitions
    data = get_whitelist_competitions()
    out = crawl_official_deadlines(data, max_items=5)
    for c in out:
        print(c["name"][:22], "->", c["status"], c["timeline"])
