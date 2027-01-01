"""Optional browser fallback. Only read public list pages and visible card fields."""
from datetime import date
import time
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from .categories import guess_category
from .seed_data import make_id

SAIKR = "https://www.saikr.com/index/hot/contest"


class ListTimeout(RuntimeError):
    """持续超时不能视为源站已下架全部赛事。"""


def _read_list(browser, url, selector, timeout_error):
    for attempt in range(2):
        page = browser.new_page()
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=30000)
            if not response or not response.ok:
                print(f"[浏览器] {url} HTTP {response.status if response else '无响应'}")
                return ""
            page.locator(selector).first.wait_for(state="visible", timeout=25000)
            return page.content()
        except timeout_error as exc:
            if attempt:
                raise ListTimeout(f"{url} 连续两次加载超时，保留已发布快照") from exc
            print(f"[浏览器] {url} 首次加载超时，重新打开列表")
        finally:
            page.close()
        time.sleep(2)


def render_cards(url, selector):
    try:
        from playwright.sync_api import Error, sync_playwright
        from playwright.sync_api import TimeoutError as BrowserTimeout
    except ImportError:
        print("[浏览器] 未安装可选依赖 requirements-browser.txt")
        return ""
    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(headless=True, timeout=10000)
            except Error:
                browser = pw.chromium.launch(channel="msedge", headless=True, timeout=10000)
            try:
                return _read_list(browser, url, selector, BrowserTimeout)
            finally:
                browser.close()
    except (Error, OSError) as exc:
        print(f"[浏览器] {url} 渲染失败 ({type(exc).__name__})，请检查 Chromium 和列表结构")
        return ""


def public_link(base, href):
    href = (href or "").strip()
    if not href or href.startswith("#") or "\\" in href:
        return ""
    try:
        link = urljoin(base, href)
        parts = urlsplit(link)
        if parts.scheme in ("http", "https") and parts.hostname and parts.username is None:
            return link
    except ValueError:
        pass
    return ""


def record(title, link, source, description):
    from .saikr import guess_difficulty, guess_subcategory

    return {
        "id": make_id(title), "name": title, "category": guess_category(title),
        "subcategory": guess_subcategory(title), "organizer": "",
        "location": {"province": "", "city": "", "display": ""},
        "timeline": dict.fromkeys(("registrationStart", "registrationDeadline",
                                   "submissionDeadline", "competitionDate", "resultDate")),
        "description": description[:500], "officialUrl": link, "source": source,
        "sourceVerified": False, "lastUpdated": date.today().isoformat(),
        "difficulty": guess_difficulty(title), "prize": "", "region": "", "status": "敬请关注",
    }


def crawl_saikr_rendered(max_pages=3):
    """The current hot ranking is one complete page, with no pagination."""
    if max_pages < 1:
        return []
    soup = BeautifulSoup(render_cards(SAIKR, ".item .title-text"), "html.parser")
    rows = {}
    for card in soup.select(".item"):
        anchor = card.select_one("a.item-hit[href]")
        heading = card.select_one(".title-text")
        if not anchor or not heading:
            continue
        title = heading.get_text(strip=True)
        link = public_link(SAIKR, anchor["href"])
        if not title or not link or title in rows:
            continue
        desc = card.select_one(".desc")
        rows[title] = record(title, link, "赛氪", desc.get_text(strip=True) if desc else "")
    print(f"[赛氪] 热门榜单 {len(rows)} 条")
    return list(rows.values())
