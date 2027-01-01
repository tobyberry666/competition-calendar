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
                                       r"|Access Denied|Service Unavailable|安全验证", title[1], re.I):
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


def validate_and_discover_urls(competitions):
    stats = {"total": len(competitions), "ok": 0, "fixed": 0, "failed": 0}
    options = []
    for row in competitions:
        entry = LINKS.get(row["name"])
        primary = entry.official if entry else row.get("officialUrl", "")
        backup = entry.reference if entry else row.get("fallbackUrl", "")
        kind = "reference" if entry else "calendar"
        if row.get("source") == "Devpost" and isinstance(primary, str) and primary in DEVPOST_REFERENCES:
            backup, kind = DEVPOST_REFERENCES[primary], "reference"
        options.append((primary or "", backup or "", kind))
    checks = _check_all(u for u, _, _ in options)
    checks.update(_check_all(b for u, b, _ in options if checks[_key(u)] != "ok"
                             and _key(b) not in checks))
    for row, (primary, backup, kind) in zip(competitions, options):
        first = checks[_key(primary)]
        target = primary
        status = first
        row["linkKind"] = "source"
        if first != "ok" and backup:
            if not primary or checks[_key(backup)] == "ok":
                target = backup
                status = checks[_key(backup)]
                row["linkKind"] = kind
        if first != "ok":
            print(f"[外链] {row['id']} 主入口={first} 备用={checks.get(_key(backup), 'none')}")
        if target != primary and primary and first in {"http-403", "http-429", "interstitial"}:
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
        elif first != "ok":
            stats["fixed"] += 1
        else:
            stats["ok"] += 1
    return competitions, stats
