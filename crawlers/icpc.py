"""
ICPC 亚洲区域赛爬虫
数据源：ICPC北京总部官网
"""
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup
import re
from datetime import datetime

from .retry import retry_get
from .seed_data import make_id

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def crawl_icpc_regional():
    """爬取ICPC亚洲区域赛信息"""
    url = "https://icpc.pku.edu.cn/ssxx/index.htm"
    competitions = []

    try:
        resp = retry_get(url, headers=HEADERS, timeout=10)
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")

        # 目录日期是公告发布日期。仅从最新年度汇总表提取实际比赛起始日。
        summaries = []
        for anchor in soup.select(".item-list a[href]"):
            match = re.search(r"(\d{4})\s*ICPC.*区域赛情况汇总", anchor.get_text(strip=True), re.I)
            target = urljoin(url, anchor["href"])
            if match and urlsplit(target).netloc == "icpc.pku.edu.cn" and target.startswith("https://"):
                summaries.append((int(match[1]), target))
        year = None
        if summaries:
            year, url = max(summaries)
            resp = retry_get(url, headers=HEADERS, timeout=10)
            soup = BeautifulSoup(resp.content, "html.parser", from_encoding="utf-8")

        # 提取赛事列表
        rows = soup.select("table tr")
        for row in rows[1:]:  # 跳过表头
            cols = row.select("td")
            if len(cols) >= 3:
                location = cols[0].get_text(strip=True)
                date_text = cols[1].get_text(strip=True)
                if year:
                    match = re.match(r"(?:(\d{4})年)?(\d{1,2})月(\d{1,2})", re.sub(r"\s+", "", date_text))
                    if not match:
                        continue
                    try:
                        date_text = datetime(int(match[1] or year), int(match[2]), int(match[3])).date().isoformat()
                    except ValueError:
                        continue
                link_elem = cols[0].select_one("a")
                link = link_elem.get("href", "") if link_elem else ""

                if location and date_text:
                    comp_name = f"ICPC国际大学生程序设计竞赛亚洲区域赛（{location}站）"
                    comp_id = make_id(comp_name)
                    full_link = urljoin(url, link)

                    competitions.append({
                        "id": comp_id,
                        "name": comp_name,
                        "category": "计算机类",
                        "subcategory": ["ICPC", "XCPC"],
                        "organizer": "ICPC北京总部",
                        "location": {"province": "", "city": "", "display": location},
                        "timeline": {
                            "registrationStart": None,
                            "registrationDeadline": None,
                            "submissionDeadline": None,
                            "competitionDate": date_text,
                            "resultDate": None
                        },
                        "description": "ICPC亚洲区域赛，国际顶级大学生算法竞赛",
                        "officialUrl": full_link,
                        "source": "ICPC北京总部",
                        "sourceVerified": False,
                        "lastUpdated": datetime.now().strftime("%Y-%m-%d"),
                        "difficulty": "高级",
                        "prize": "",
                        "region": "regional",
                        "status": "以分站公告为准"
                    })

        print(f"[ICPC] 爬取到 {len(competitions)} 条区域赛信息")

    except Exception as e:
        print(f"[ICPC] 爬取失败: {e}")

    return competitions


if __name__ == "__main__":
    data = crawl_icpc_regional()
    for item in data:
        print(item["name"], "-", item["timeline"]["competitionDate"])
