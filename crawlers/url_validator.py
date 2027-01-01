"""逐条核验入口。只切换到同一赛事的已核实参考资料或官方活动列表。"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from ipaddress import ip_address
import re
import socket
import time
from urllib.parse import urldefrag, urljoin, urlsplit

import requests

from .link_catalog import LINKS, DEVPOST_REFERENCES

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; CompetitionCalendar/1.0)",
           "Accept-Language": "zh-CN,zh;q=0.9"}


def _valid(url):
    target = urlsplit(url)
    return (target.scheme in ("http", "https") and bool(target.hostname)
            and target.username is None and target.port in (None, 80, 443)
            and "\\" not in url and not any(ch.isspace() for ch in url))


def _public(url):
    target = urlsplit(url)
    addresses = socket.getaddrinfo(target.hostname, None, type=socket.SOCK_STREAM)
    return bool(addresses) and all(ip_address(a[4][0]).is_global for a in addresses)


def probe(url, timeout=8):
    """检查有限长度的响应，每次重定向均重新检查地址。"""
    try:
        for _ in range(5):
            if not _valid(url):
                return "invalid"
            if not _public(url):
                return "restricted"
            with requests.get(url, headers=HEADERS, timeout=timeout, stream=True,
                              allow_redirects=False) as response:
                code = response.status_code
                if response.is_redirect:
                    dest = urljoin(url, response.headers["Location"])
                    if url.startswith("https:") and dest.startswith("http:"):
                        return "downgrade"
                    url = dest
                    continue
                if not 200 <= code < 300:
                    return f"http-{code}"
                data = next(response.iter_content(16384), b"")
                if not data.strip():
                    return "empty"
                title = re.search(r"<title[^>]*>(.*?)</title>", data.decode("utf-8", "ignore"),
                                  flags=re.I | re.S)
                if title and re.search(r"404 Not Found|页面不存在|域名出售|人机验证|Just a moment"
                                       r"|Access Denied|Service Unavailable|安全验证|统一身份认证|可疑请求拦截", title[1], re.I):
                    return "interstitial"
                return "ok"
        return "redirect-limit"
    except requests.exceptions.SSLError:
        return "tls"
    except requests.Timeout:
        return "timeout"
    except socket.gaierror:
        return "dns"
    except (requests.RequestException, OSError):
        return "network"
    except (ValueError, UnicodeError):
        return "invalid"


def check_url(url, timeout=8):
    """兼容原有调用方的 (ok, code) 格式。"""
    status = probe(url, timeout) if url else "missing"
    code = int(status[5:]) if status.startswith("http-") else 0
    return status == "ok", 200 if status == "ok" else code


def search_official_url(competition_name):
    """只用核实过的同名官网。取消把通用搜索首条结果当成官网的行为。"""
    entry = LINKS.get(competition_name)
    return entry.official if entry else None


def _key(url):
    try:
        return urldefrag(url).url if isinstance(url, str) and _valid(url) else ""
    except ValueError:
        return ""


def _check_group(urls):
    results = {}
    for url in urls:
        if results:
            time.sleep(0.25)
        status = probe(url)
        if status in {"timeout", "network", "http-502", "http-503", "http-504"}:
            time.sleep(0.6)
            status = probe(url)
        results[url] = status
    return results


def _check_all(urls):
    # 同域串行，跨域有限并发。不同文本锚点只访问一次原页。
    groups = defaultdict(list)
    for url in dict.fromkeys(map(_key, urls)):
        if url:
            groups[urlsplit(url).hostname].append(url)
    results = {"": "missing"}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for group in pool.map(_check_group, groups.values()):
            results.update(group)
    return results


def _options(row):
    entry = LINKS.get(row["name"])
    if entry:
        return entry.official, [u for u in (entry.reference, entry.alternate) if u], "reference"
    primary = row.get("officialUrl") or ""
    if row.get("source") == "Devpost":
        deadline = (row.get("timeline") or {}).get("submissionDeadline")
        ref = DEVPOST_REFERENCES.get((primary, deadline)) if isinstance(deadline, str) else None
        return primary, [ref] if ref else [], "reference"
    calendar = row.get("fallbackUrl")
    return primary, [calendar] if calendar else [], "calendar"


def validate_and_discover_urls(competitions):
    stats = {"total": len(competitions), "ok": 0, "fixed": 0, "failed": 0}
    options = [_options(row) for row in competitions]
    preferred = {entry.official for entry in LINKS.values() if entry.prefer_reference}
    checks = _check_all(u for u, _, _ in options)
    # 按优先级逐轮探测。前面的入口可用时不访问后续备用站。
    for index in range(max((len(refs) for _, refs, _ in options), default=0)):
        pending = [refs[index] for primary, refs, _ in options
                   if len(refs) > index and _key(refs[index]) not in checks
                   and (checks[_key(primary)] != "ok" or primary in preferred)
                   and not any(checks.get(_key(u)) == "ok" for u in refs[:index])]
        checks.update(_check_all(pending))

    for row, (primary, refs, kind) in zip(competitions, options):
        first = checks[_key(primary)]
        target = primary
        row["linkKind"] = "source"
        if first != "ok" or primary in preferred:
            target = next((u for u in refs if checks.get(_key(u)) == "ok"),
                          primary or (refs[0] if refs else ""))
            if target != primary:
                row["linkKind"] = kind
            states = [checks.get(_key(u), "skipped") for u in refs]
            print(f"[外链] {row['id']} 主入口={first} 备用={states}")
        status = checks[_key(target)]
        if target != primary and primary and first in {"ok", "http-403", "http-429", "interstitial", "timeout", "network"}:
            row["originalUrl"] = primary
        if status in {"invalid", "missing"}:
            target = ""
        if row.get("timelineSource") == primary and status == "ok" and target != primary:
            row.pop("timelineSource", None)
        row["officialUrl"] = target
        row["linkStatus"] = status
        row["primaryStatus"] = first
        if status != "ok":
            stats["failed"] += 1
        elif target != primary:
            stats["fixed"] += 1
        else:
            stats["ok"] += 1
    return competitions, stats
