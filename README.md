# 🎯 竞赛日历 · 大学生竞赛信息收集

全网大学生竞赛信息一站聚合，**按最近截止日期排序**，每天早上 7 点计划更新。
**不管是计算机、算法竞赛，还是商科、外语、数学、设计类比赛，想打竞赛的同学都不用再到处找！**

> 受众面向所有专业：计算机 / 算法（ICPC、蓝桥杯）、创新创业（互联网+、挑战杯）、
> 商科金融（工行杯、正大杯·市场调查大赛）、外语（全国大学生英语竞赛）、
> 数学建模、广告设计（大广赛）、电子设计……通通能在这里找到。

## 来源健康检查

使用 Python 3.11+。在独立虚拟环境中运行以下命令。只需静态数据源时可只安装 requirements.txt，赛氪热门榜和竞观动态列表需要浏览器。Windows 已有 Edge 时也会尝试使用。

```bash
python -m pip install -r requirements-browser.txt
python -m playwright install chromium
python main.py --check-sources
python tests/test_dedup.py
python -m unittest discover -s tests
python main.py
python -m http.server 8080 --bind 127.0.0.1 --directory frontend
```

访问 http://127.0.0.1:8080/ 。健康检查只读，统计各动态列表中有标题、标识和链接的记录，跨来源去重在后续步骤执行。任意来源返回零条会提示，全部为空则停止发布，保留上次数据。页面显示采集时间和有效来源数。种子数据、官网补充和商科保底不计入动态来源。单文件写入采用同目录替换，多个输出文件不构成事务。

Devpost 只提供提交期限。ICPC 使用年度分站汇总表，日期以主办方公告为准。赛氪热门榜和竞观可能需要 JavaScript，缺少可靠日期时保持空值。[Hackalist](https://www.hackalist.org/) 已停止维护，DoraHacks 旧接口无法解析。现读取 [MLH 当前赛季](https://www.mlh.com/events) 和 [ETHGlobal 官方日历](https://ethglobal.com/events)，按真实来源显示，仅纳入尚未结束、日期可确认的黑客松。活动开始日不代表报名截止日。动态页面改版后优先运行健康检查和离线测试。

动态榜单首次渲染超时会自动重开页面再试一次。连续两次超时则停止本次发布，保留线上快照。可从 Actions 查看失败来源，确认恢复后重新运行。

### 如何核对外链

- `crawlers/link_catalog.py` 按赛事全名或确切活动网址维护已核实入口。官网缺失或不可用时可提供高校通知、主办方公告等参考资料。校赛和历史通知只作查阅，不从中提取国赛日期。禁止自动将模糊搜索结果当成官网。
- `python main.py` 会在采集后按域名限速检测链接。详情页不可用时尝试同场资料或已采集的官方日历，文本锚点是否定位取决于浏览器。403、超时及验证页只能说明探测受限，不证明赛事已取消。
- 查看快照的 `link_counts` 和条目的 `primaryStatus`、`linkStatus`、`linkKind`。主入口直达、使用替代入口和仍未通过分开统计。如果官网对普通浏览器有拦截或仅提供 HTTP，优先展示检测通过的 HTTPS 资料，并保留原站供核对。HTTP 成功无法保证内容永远正确或报名仍开放。

## ✨ 功能特性

- 🤖 **全自动采集**：GitHub Actions 每天定时爬取，采集失败时检查工作流日志
- 📊 **权威母表 + 多源补充**：以**教育部 84 项白名单**为权威锚点（名称/主办天然准确），再叠加赛氪网、我爱竞赛网、竞观 Compass、ICPC、MLH、ETHGlobal、Devpost、商科/文科专项等来源
- 🎯 **官网直采截止日期**：对白名单每个官网自动抓取报名截止 / 比赛日期（仅接受 本年起三年内合法日期），失败则保留基础信息并标「待更新」，绝不丢条目
- 🧹 **智能去重 + 置信度**：模糊归一化合并同竞赛不同表述（正大杯↔市场调查等），并为每条标注置信度（官方认证 / 聚合匹配 / 待核实）
- 🏷️ **分类筛选**：计算机类、创新创业类、商科/金融、外语类、数学类、设计类、电子信息类等（与 crawlers 分类对齐）
- 🔍 **关键词搜索**：快速找到感兴趣的竞赛
- ⏰ **按截止日期排序**：首页与全部列表默认按报名截止时间升序，最近截止的排最前，不错过任何一场
- 🔥 **临近提醒**：单独标出「7 天内截止」「30 天内开始」的赛事
- ⭐ **收藏功能**：浏览器本地收藏，打造自己的赛季清单（localStorage，无需登录）
- 🆓 **零成本部署**：全靠 GitHub 免费额度，不需要服务器
- 📱 **响应式设计**：手机电脑都能看

## 📂 项目结构

```
competition-calendar/
├── crawlers/                  # 爬虫模块（9 个数据源 + 分类/重试/URL 校验 helper）
│   ├── __init__.py
│   ├── whitelist_84.py        # 教育部 84 项白名单（权威母表，sourceVerified + confidence=high）
│   ├── official_site_crawler.py  # 官网直采截止日期（requests 抓取 + 日期校验 + 优雅降级）
│   ├── dedup.py               # 模糊归一化去重 + 别名合并 + 置信度优先合并
│   ├── saikr.py              # 赛氪网（支持公开热门榜单）
│   ├── jingsai52.py          # 我爱竞赛网
│   ├── jingrace.py           # 竞观 Compass
│   ├── icpc.py               # ICPC 亚洲区域赛
│   ├── hackalist.py          # 全球黑客松 API
│   ├── dorahacks.py          # ETHGlobal 黑客松
│   ├── devpost.py            # Devpost 黑客松
│   ├── business_liberal_arts.py  # 商科/文科专项爬虫（保底工行杯、正大杯等稳定进库）
│   ├── seed_data.py          # 教育部白名单手写补充种子
│   ├── categories.py         # 统一竞赛分类映射（计算机/商科/外语/数学/设计…）
│   ├── retry.py              # 请求重试
│   └── url_validator.py      # 校验入口，切换到核实过的同场资料
├── data/
│   └── competitions.json     # 爬取的原始数据（每日备份带日期）
├── frontend/                  # 前端页面（原生 HTML/CSS/JS，无框架）
│   ├── index.html            # 主页面
│   ├── style.css             # 暗色主题样式
│   ├── app.js                # 筛选/搜索/排序/收藏/详情逻辑
│   └── data.json             # 前端使用的数据（由 main.py 生成）
├── .github/
│   └── workflows/
│       └── daily-update.yml  # GitHub Actions 每日自动更新 + 部署 Pages
├── main.py                    # 爬虫调度主入口（合并、去重、按截止排序、备份）
├── requirements.txt           # Python 依赖
├── 启动预览.bat               # Windows 一键本地预览
├── LICENSE                    # MIT 许可证
└── README.md
```

## 🚀 快速开始

### 本地预览

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行爬虫（可选，已有示例数据）
python main.py

# 3. 启动本地服务器
cd frontend
python -m http.server 8000

# 4. 浏览器打开 http://localhost:8000
```

Windows 用户直接双击 `启动预览.bat` 即可。

### 部署到 GitHub Pages（公开网站）

1. **创建 GitHub 仓库**，把本项目代码 push 上去
2. **开启 GitHub Pages**：
   - 仓库 Settings → Pages
   - Source 选择 **GitHub Actions**
3. **手动触发一次**：
   - 仓库 Actions → 每日竞赛数据更新 → Run workflow
4. **等待部署完成**，访问地址：`https://你的用户名.github.io/仓库名/`

之后每天北京时间 7 点计划执行，实际开始时间可能延后。请关注动态来源计数和工作流日志。

## 📋 支持的数据源

| 数据源 | 覆盖范围 | 类型 | 优先级 |
|--------|---------|------|--------|
| 教育部白名单 | 84 项官方权威竞赛 | 种子数据 | ⭐⭐⭐⭐⭐ |
| 赛氪网 | 公开热门竞赛榜单 | 网页爬虫 | ⭐⭐⭐⭐⭐ |
| 我爱竞赛网 | 国内第二大竞赛聚合平台 | 网页爬虫 | ⭐⭐⭐⭐ |
| 竞观 Compass | 精选竞赛，有含金量评级 | 网页爬虫 | ⭐⭐⭐ |
| ICPC 北京总部 | ICPC/CCPC 算法竞赛 | 网页爬虫 | ⭐⭐⭐⭐ |
| MLH | 全球校园黑客松 | 官方赛季列表 | ⭐⭐⭐ |
| ETHGlobal | Web3 黑客松 | 官方活动日历 | ⭐⭐⭐ |
| Devpost | 全球黑客松活动 | 公开 API | ⭐⭐⭐ |
| 商科/文科专项 | 工行杯、正大杯·市调、大广赛、外研社杯等（保底清单 + 实时补充） | 保底清单 + 网页爬虫 | ⭐⭐⭐⭐⭐ |

## 🔧 添加新的数据源

在 `crawlers/` 目录下新建一个 Python 文件，实现一个返回列表的函数：

```python
from datetime import datetime

def crawl_xxx():
    competitions = []
    # ... 爬取逻辑 ...
    competitions.append({
        "id": "example-contest",
        "name": "竞赛名称",
        "officialUrl": "https://example.org/contest",
        "category": "分类（计算机类/创新创业类/商科类/外语类/...）",
        "source": "数据源名称",
        "description": "简介",
        "status": "报名状态",
        "timeline": {"registrationDeadline": None, "competitionDate": None},
        "location": {"display": "举办地点"},
        "lastUpdated": datetime.now().date().isoformat()
    })
    return competitions
```

然后在 `main.py` 中导入并加入 `collect_live()` 的 sources 列表。若竞赛分类无法自动识别，可在 `crawlers/categories.py` 的 `MASTER_CATEGORY_MAP` 中补充关键词。

## ⚙️ 自定义更新时间

修改 `.github/workflows/daily-update.yml` 中的 cron 表达式：

```yaml
schedule:
  - cron: "0 23 * * *"  # UTC 时间，北京时间 +8 小时
```

常用时间对照：
- 北京时间 7:00 = UTC 23:00 → `0 23 * * *`
- 北京时间 9:00 = UTC 1:00 → `0 1 * * *`
- 北京时间 8:30 = UTC 0:30 → `30 0 * * *`

## 🛠️ 爬虫维护指南

### 常见问题

**Q: 某个数据源爬不到了怎么办？**
A: 先运行 `python main.py --check-sources`。区分网络错误、拒绝访问、页面改版与零条有效数据。不要关闭证书验证。

**Q: 怎么知道爬虫挂了？**
A: 查看页面的来源数和工作流日志。部分来源为空时任务可以成功，但会记录缺失项。

**Q: 爬虫挂了网站会崩吗？**
A: 不会，网站显示上一次成功的数据，只是不更新而已。

### 数据量少怎么办？

1. **白名单已兜底**：教育部 84 项白名单是权威母表，即使所有聚合站都爬不到，也能保证 84 条核心竞赛稳定在线。
2. 增加爬虫的翻页数量（`max_pages` 参数）
3. 添加更多数据源
4. 检查是不是被反爬了，加个延时或换 headers

## ⚠️ 免责声明

- 本项目仅供学习交流使用
- 竞赛信息以官方发布为准，报名前请务必核实官方信息
- 爬虫请遵守目标网站的 robots.txt，合理控制请求频率
- 请勿用于商业用途

## 📄 License

[MIT](LICENSE) —— 详见仓库根目录 `LICENSE` 文件。
