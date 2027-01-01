"""
竞赛信息聚合 - 主入口
调度所有爬虫，合并数据，输出统一 JSON
"""
import glob
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from crawlers import (
    crawl_saikr,
    crawl_icpc_regional,
    crawl_mlh,
    crawl_52jingsai,
    crawl_jingrace,
    crawl_ethglobal,
    crawl_devpost,
    crawl_business_liberal,
    get_seed_competitions,
    get_whitelist_competitions,
    crawl_official_deadlines,
    merge_and_dedupe,
)
from crawlers.url_validator import validate_and_discover_urls
from crawlers.rendered import ListTimeout


def sort_by_deadline(competitions):
    """按比赛时间或报名截止时间排序（有时间的排前面）"""
    def sort_key(item):
        timeline = item.get("timeline", {})
        comp_date = timeline.get("competitionDate") or "9999-12-31"
        reg_deadline = timeline.get("registrationDeadline") or "9999-12-31"
        return min(comp_date, reg_deadline)

    return sorted(competitions, key=sort_key)


def count_categories(competitions):
    """统计分类数量"""
    categories = {}
    for comp in competitions:
        cat = comp.get("category", "其他")
        categories[cat] = categories.get(cat, 0) + 1
    return categories


def cleanup_old_backups(data_dir, keep_days=30):
    """清理超过 keep_days 天的旧备份文件"""
    pattern = os.path.join(data_dir, "competitions-????-??-??.json")
    files = glob.glob(pattern)
    cutoff = datetime.now().timestamp() - keep_days * 86400
    deleted = 0

    for fpath in files:
        fname = os.path.basename(fpath)
        try:
            date_str = fname.replace("competitions-", "").replace(".json", "")
            file_date = datetime.strptime(date_str, "%Y-%m-%d")
            if file_date.timestamp() < cutoff:
                os.remove(fpath)
                deleted += 1
        except (ValueError, OSError):
            continue

    return deleted


def collect_live():
    """静态白名单、保底清单、重复抓取不计为成功。"""
    sources = [
        ("赛氪", lambda: crawl_saikr(max_pages=3)),
        ("我爱竞赛网", lambda: crawl_52jingsai(max_pages=3)),
        ("竞观", crawl_jingrace), ("ICPC", crawl_icpc_regional),
        ("MLH", crawl_mlh), ("ETHGlobal", crawl_ethglobal),
        ("Devpost", crawl_devpost),
    ]
    groups, counts = [], {}
    for name, crawler in sources:
        rows = {}
        try:
            for row in crawler():
                if not isinstance(row, dict):
                    continue
                try:
                    link = urlsplit(row.get("officialUrl") or "")
                    if (link.scheme in ("http", "https") and link.hostname and not link.username
                            and row.get("id") and str(row.get("name") or "").strip()):
                        rows.setdefault(row["id"], row)
                except (TypeError, ValueError):
                    continue
        except ListTimeout:
            # 浏览器超时不代表整个榜单已清空。不要用缺少整榜的快照覆盖线上数据。
            raise
        except Exception as exc:
            print(f"[{name}] 采集异常 {type(exc).__name__}")
        counts[name] = len(rows)
        groups.append(list(rows.values()))
        if not rows:
            print(f"[{name}] 无有效记录，请检查源站及解析规则")
    print("独立来源有效记录数", json.dumps(counts, ensure_ascii=False))
    if not any(counts.values()):
        raise RuntimeError("全部动态列表为空，停止发布并保留上次快照")
    return groups, counts


def write_snapshot(path, output):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        tmp = Path(temp.name)
    try:
        tmp.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    print("=" * 60)
    print("🎯 大学生竞赛信息聚合爬虫启动")
    print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    groups, counts = collect_live()
    all_data = []

    # 0. 种子数据（教育部白名单手写补充，确保基础数据）
    print("\n[0/10] 加载教育部白名单种子数据...")
    try:
        seed_data = get_seed_competitions()
        all_data.append(seed_data)
    except Exception as e:
        print(f"种子数据加载异常: {e}")
        all_data.append([])

    # 1. 教育部 84 项白名单（权威锚点）+ 官网直采截止日期
    print("\n[1/10] 加载教育部 84 项白名单并直采官网截止日期...")
    try:
        whitelist = get_whitelist_competitions()
        whitelist = crawl_official_deadlines(whitelist)
        all_data.append(whitelist)
    except Exception as e:
        print(f"白名单加载异常: {e}")
        all_data.append([])

    all_data.extend(groups)

    # 9. 商科 / 文科竞赛专项爬虫（保证工行杯、正大杯等稳定进库）
    print("\n[9/10] 正在爬取商科/文科竞赛...")
    try:
        business_liberal_data = crawl_business_liberal(max_pages=2)
        all_data.append(business_liberal_data)
    except Exception as e:
        print(f"商科/文科爬虫异常: {e}")
        all_data.append([])

    # 合并去重（模糊归一化 + 别名合并 + 置信度优先）
    merged = merge_and_dedupe(all_data)

    # URL 验证与自动发现
    print("\n[URL] 正在验证官网链接...")
    try:
        merged, url_stats = validate_and_discover_urls(merged)
        print(f"[URL] 验证完成: {url_stats['ok']} 正常, {url_stats['fixed']} 修复, {url_stats['failed']} 失败")
    except Exception as e:
        raise RuntimeError("外链校验异常，保留上次快照") from e

    sorted_list = sort_by_deadline(merged)
    categories = count_categories(sorted_list)

    # 数据质量校验
    valid_count = sum(1 for c in sorted_list if c.get("officialUrl"))
    print(f"\n📊 数据质量校验：有链接的记录 {valid_count}/{len(sorted_list)}")

    if len(sorted_list) < 10:
        print("⚠️  警告：爬取数据量过少，可能爬虫失效！")
        sys.exit(1)

    # 输出结果
    output = {
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(sorted_list),
        "source_counts": counts,
        "link_counts": url_stats,
        "categories": categories,
        "competitions": sorted_list
    }

    # 写入 data 目录
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(data_dir, exist_ok=True)

    output_path = os.path.join(data_dir, "competitions.json")
    write_snapshot(output_path, output)

    # 写入带时间戳的备份
    backup_date = datetime.now().strftime("%Y-%m-%d")
    backup_path = os.path.join(data_dir, f"competitions-{backup_date}.json")
    write_snapshot(backup_path, output)

    # 清理旧备份
    deleted = cleanup_old_backups(data_dir)

    # 同时复制一份到 frontend 目录，供前端直接读取
    frontend_data = os.path.join(os.path.dirname(__file__), "frontend", "data.json")
    os.makedirs(os.path.dirname(frontend_data), exist_ok=True)
    write_snapshot(frontend_data, output)

    print("\n" + "=" * 60)
    print(f"✅ 爬取完成！共收集 {len(sorted_list)} 条竞赛信息")
    print("📂 分类统计:")
    for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
        print(f"   - {cat}: {count} 条")
    print(f"\n💾 数据已保存到: {output_path}")
    print(f"📦 每日备份: {backup_path}")
    if deleted:
        print(f"🗑️  已清理 {deleted} 个超过 30 天的旧备份")
    print("=" * 60)


if __name__ == "__main__":
    if sys.argv[1:] == ["--check-sources"]:
        collect_live()
    elif sys.argv[1:]:
        sys.exit("用法 python main.py [--check-sources]")
    else:
        main()
