"""Devpost 黑客松爬虫 - 全球最大黑客松平台"""
import re
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
from datetime import datetime
from .categories import guess_category
from .retry import retry_get
from .saikr import guess_difficulty, guess_subcategory
from .seed_data import make_id

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def submission_end(value):
    match = re.search(r"([A-Za-z]{3})\s+(\d{1,2}),\s*(\d{4})$", value.strip())
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    if match:
        try:
            return datetime(int(match[3]), months.index(match[1])+1, int(match[2])).date().isoformat()
        except ValueError:
            pass
    return None


def crawl_devpost():
    """爬取 Devpost 进行中的黑客松"""
    url = "https://devpost.com/api/hackathons?status%5B%5D=open"
    competitions = []
    try:
        resp = retry_get(url, headers=HEADERS, timeout=15)
        items = resp.json()["hackathons"]
        if not isinstance(items, list):
            raise ValueError("缺少 hackathons 数组")
        for item in items[:20]:
            try:
                title, link = item["title"].strip(), item["url"].strip()
                target = urlsplit(link)
                if (not title or item.get("open_state") != "open" or target.scheme != "https"
                        or not (target.hostname or "").endswith(".devpost.com") or target.username):
                    continue
                prize = BeautifulSoup(item.get("prize_amount") or "", "html.parser").get_text(strip=True)
                deadline = submission_end(item.get("submission_period_dates") or "")
                location = (item.get("displayed_location") or {}).get("location") or ""
                comp_id = make_id(title)
                subcats = guess_subcategory(title)

                competitions.append({
                    "id": comp_id,
                    "name": title,
                    "category": guess_category(title),
                    "subcategory": subcats if subcats else ["黑客松"],
                    "organizer": item.get("organization_name") or "",
                    "location": {"province": "", "city": "", "display": "线上" if location == "Online" else location},
                    "timeline": {
                        "registrationStart": None,
                        "registrationDeadline": None,
                        "submissionDeadline": deadline,
                        "competitionDate": None,
                        "resultDate": None
                    },
                    "description": "",
                    "officialUrl": link,
                    "source": "Devpost",
                    "sourceVerified": False,
                    "lastUpdated": datetime.now().strftime("%Y-%m-%d"),
                    "difficulty": guess_difficulty(title),
                    "prize": prize,
                    "region": "",
                    "status": "报名中"
                })
            except (TypeError, ValueError, KeyError, AttributeError) as exc:
                print(f"[Devpost] 跳过格式异常的记录 {type(exc).__name__}")
        print(f"[Devpost] 获取到 {len(competitions)} 条黑客松")
    except Exception as e:
        print(f"[Devpost] 获取失败: {e}")
    return competitions
