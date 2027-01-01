"""黑客松列表共用字段，详情不可用时保留可回查的官方列表。"""
import re
from datetime import date, datetime, timezone
from urllib.parse import quote, urlsplit

from .saikr import guess_difficulty
from .seed_data import make_id


def event_record(source, name, url, calendar, start, end, today, location=""):
    if not isinstance(name, str) or not name.strip() or not isinstance(url, str):
        return None
    name = name.strip()
    try:
        target = urlsplit(url)
        if (target.scheme != "https" or not target.hostname
                or not re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", target.hostname)
                or target.hostname.endswith((".localhost", ".local", ".internal"))
                or target.username is not None or target.port not in (None, 443)
                or any(c.isspace() or c == "\\" for c in url)):
            return None
        if not isinstance(start, date) or not isinstance(end, date) or end < start or end < today:
            return None
    except ValueError:
        return None
    return {
        "id": make_id(name), "name": name, "category": "计算机类", "subcategory": ["黑客松"],
        "organizer": "ETHGlobal" if source == "ETHGlobal" else "",
        "location": {"province": "", "city": "", "display": location if isinstance(location, str) else ""},
        "timeline": {
            "registrationStart": None, "registrationDeadline": None,
            "submissionDeadline": None, "competitionDate": start.isoformat(), "resultDate": None,
        },
        "description": "", "officialUrl": url, "source": source,
        "fallbackUrl": calendar + "#:~:text=" + quote(name, safe=""),
        "sourceVerified": False, "lastUpdated": today.isoformat(),
        "difficulty": guess_difficulty(name), "prize": "", "region": "",
        "status": "未开始" if start > today else "进行中",
    }


def utc_today():
    return datetime.now(timezone.utc).date()
