"""
我爱竞赛网爬虫 - 第二大聚合平台
官网：https://www.52jingsai.com
"""
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import time
from datetime import datetime

from .categories import guess_category
from .retry import retry_get
from .seed_data import make_id
from .saikr import guess_difficulty, guess_subcategory

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9"
}


def parse_date(date_str):
    """解析日期字符串"""
    if not date_str:
        return None
    date_str = date_str.strip()
    for fmt in ["%Y.%m.%d", "%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日"]:
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return date_str


def deadlines(desc):
    """只认明确标注的完整年月日，不把发布日期、起始日或月份当作截止日。"""
    fields = {}
    for fragment in re.split(r"[；;|。\n]", desc):
        match = re.search(r"(报名(?:及初赛)?|征稿|截稿|征集|投稿|提交)(截止)?(?:时间|日期)?\s*[：:]\s*(.*)", fragment)
        if not match or re.search(r"拟|预计|暂定", fragment):
            continue
        text = match[3]
        final = re.search(r"(\d{4}年\d{1,2}月\d{1,2}日)", re.split(r"至|—|~|～|-", text)[-1])
        if not final:
            continue
        if not (match[2] or match[1] == "截稿" or re.search(r"至|—|~|～|-|截止", text)):
            continue
        try:
            date = datetime.strptime(final[1], "%Y年%m月%d日").date().isoformat()
        except ValueError:
            continue
        fields["registrationDeadline" if match[1].startswith("报名") else "submissionDeadline"] = date
    return fields


def crawl_52jingsai(page=1):
    """爬取我爱竞赛网竞赛列表"""
    url = f"https://www.52jingsai.com/bisai/index.php?page={page}"
    competitions = []

    try:
        resp = retry_get(url, headers=HEADERS, timeout=10)
        resp.encoding = "gb18030" if (resp.encoding or "").lower() in ("gbk", "gb2312") else resp.apparent_encoding or "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")

        items = soup.select(".xld .bbda")
        for item in items:
            try:
                title_elem = item.select_one(".xs2_tit a, .xs3 a")
                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                link = title_elem.get("href", "")
                if link and not link.startswith("http"):
                    link = urljoin("https://www.52jingsai.com/", link)

                # 提取分类
                cat_elem = item.select_one(".list_info a, .xg1 a")
                cat_text = cat_elem.get_text(strip=True) if cat_elem else ""

                # 提取简介
                desc_elem = item.select_one(".summery, dd:not(.xg1)")
                if desc_elem:
                    for meta in desc_elem.select(".list_info"):
                        meta.decompose()
                desc = desc_elem.get_text(strip=True) if desc_elem else ""

                comp_id = make_id(title)
                subcats = guess_subcategory(title)

                competition = {
                    "id": comp_id,
                    "name": title,
                    "category": guess_category(title, [cat_text]),
                    "subcategory": subcats,
                    "organizer": "",
                    "location": {"province": "", "city": "", "display": ""},
                    "timeline": {
                        "registrationStart": None,
                        "registrationDeadline": None,
                        "submissionDeadline": None,
                        "competitionDate": None,
                        "resultDate": None
                    },
                    "description": desc,
                    "officialUrl": link,
                    "source": "我爱竞赛网",
                    "sourceVerified": False,
                    "lastUpdated": datetime.now().strftime("%Y-%m-%d"),
                    "difficulty": guess_difficulty(title),
                    "prize": "",
                    "region": "",
                    "status": "敬请关注"
                }
                competition["timeline"].update(deadlines(desc))
                competitions.append(competition)
            except (AttributeError, ValueError, TypeError) as e:
                print(f"[我爱竞赛网] 跳过异常条目 {type(e).__name__}")

        print(f"[我爱竞赛网] 第{page}页爬取到 {len(competitions)} 条")
        time.sleep(1)

    except Exception as e:
        print(f"[我爱竞赛网] 爬取失败: {e}")

    return competitions


def crawl_all(max_pages=3):
    """爬取多页"""
    all_competitions = []
    for page in range(1, max_pages + 1):
        items = crawl_52jingsai(page)
        all_competitions.extend(items)
        if not items:
            break
    return all_competitions


if __name__ == "__main__":
    data = crawl_all(2)
    print(f"共爬取 {len(data)} 条")
    for item in data[:3]:
        print(item["name"])
